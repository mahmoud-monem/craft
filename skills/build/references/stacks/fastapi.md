# FastAPI

FastAPI application structure, dependencies, Pydantic models, async database access, errors, lifespan and testing. Checked against FastAPI 0.168 documentation, Pydantic 2 documentation (2.13 features), pydantic-settings and SQLAlchemy 2.0 asyncio documentation, 2026-12-18. Python language and pytest rules are in `python.md`; the HTTP contract (status meaning, URLs, pagination) is in `rest-api.md`; transactions, retries and observability are in `backend.md`.

## Rules

### Application layout

- **FAPI-1** Put each resource in its own module with an `APIRouter(prefix="/orders", tags=["orders"])`, and join them in `main.py` with `include_router`. Import the router modules (`from .routers import orders`), not the `router` variables, so names do not collide.
- **FAPI-2** Set a concern that applies to a whole router, such as authentication, once: `APIRouter(dependencies=[Depends(require_user)])` or `include_router(..., dependencies=[...])`. Do not repeat it on every endpoint.

### Dependencies

- **FAPI-3** Declare dependencies as `Annotated[Type, Depends(provider)]` and give a reused one a named alias: `SessionDep = Annotated[AsyncSession, Depends(get_session)]`. The type stays visible to the editor and the type checker.
- **FAPI-4** Provide a resource that needs cleanup (a session, a client) with a dependency that has one `yield`, wrapped in `try`/`finally` or in a `with` or `async with` block. If you catch an exception after `yield`, re-raise it or raise `HTTPException`. Swallowing it gives the client a 500 with nothing logged.
- **FAPI-5** Do the commit in the endpoint or the service, not after `yield`. A `request`-scoped dependency runs its exit code after the response is sent, so a failure there cannot change the response. Transaction design is in `backend.md`.
- **FAPI-6** Resolve the current user in a dependency that raises `HTTPException` for a missing or bad credential, and build role checks as sub-dependencies of it (`require_admin` depends on `get_current_user`). Endpoints then receive a user and contain no auth code.

### Models and settings

- **FAPI-7** Use separate models for input, output and storage: `OrderCreate`, `OrderPublic`, and the database model. Never return the database model or an input model that holds a password or an internal field.
- **FAPI-8** Declare the output with the return annotation when the function returns that type. When it returns something else (an ORM object, a dict), set `response_model=OrderPublic`. It validates the result and drops every field not in the model.
- **FAPI-9** Put validation in the model: `Field(gt=0)`, `Field(max_length=200)`, `EmailStr`, `Literal`. Do not write `if` checks for shape or range in the endpoint.
- **FAPI-10** Build an output model from an ORM object with `model_config = ConfigDict(from_attributes=True)` and `OrderPublic.model_validate(row)`. Do not copy fields by hand.
- **FAPI-11** Read configuration through one `pydantic_settings.BaseSettings` class, returned by a `get_settings` function cached with `@lru_cache` and injected with `Depends`. Hold secrets as `SecretStr`, which masks them in `repr` and `str`. Never read `os.environ` inside an endpoint.

### Sync and async

- **FAPI-12** Declare an endpoint or dependency `async def` only when every library it calls can be awaited. Declare it `def` when it uses a blocking library (a sync database driver): FastAPI runs it in a thread pool. The blocking-call rule itself is in `python.md`.
- **FAPI-13** Keep one style per data path. A `def` endpoint gets a sync `Session`; an `async def` endpoint gets an `AsyncSession`. Do not call a sync session from `async def`.

### Database access

- **FAPI-14** Give each request its own session through a `yield` dependency. Never keep a session in a module-level variable, and never share one `AsyncSession` between concurrent tasks started inside a request.
- **FAPI-15** Create the `AsyncEngine` once with `create_async_engine` and the factory with `async_sessionmaker(engine, expire_on_commit=False)`. Then attributes stay readable after `commit()`, where an expired attribute would trigger I/O that async code cannot do implicitly.
- **FAPI-16** Load the relationships a response needs in the query: `select(Order).options(selectinload(Order.lines))`. Lazy loading fails under asyncio because implicit I/O is not allowed.

### Errors and status codes

- **FAPI-17** `raise HTTPException(status_code=404, detail="Order not found")`; do not return it. Services below the router raise domain exceptions instead, and one `@app.exception_handler(OrderNotFoundError)` per exception maps it to a response. Services then do not import FastAPI.
- **FAPI-18** When you override the `RequestValidationError` handler, build the message from `exc.errors()`. Do not return `str(exc)`: it can leak file and line details.
- **FAPI-19** Set `status_code=status.HTTP_201_CREATED` (constants from `fastapi.status`) in the decorator for every operation whose success code is not 200. Which code fits is decided in `rest-api.md`.

### Startup, shutdown and background work

- **FAPI-20** Create shared resources (engine, HTTP client) in a `lifespan` async context manager passed as `FastAPI(lifespan=lifespan)`, and release them after the `yield`: `await engine.dispose()`. Do not use `@app.on_event`: it is deprecated and ignored when `lifespan` is set.
- **FAPI-21** Use `BackgroundTasks.add_task(func, *args)` for small work that can run in the same process after the response, such as a notification. For heavy work or work that must survive a restart, use a job queue (Celery, for example). Retry design is in `backend.md`.

### Testing

- **FAPI-22** Test through the HTTP client, not by calling endpoint functions. Use `TestClient(app)` in plain `def` tests. Use `httpx.AsyncClient(transport=ASGITransport(app=app), base_url="http://test")` with `@pytest.mark.anyio` only when the test itself must `await`.
- **FAPI-23** Startup and shutdown run only inside `with TestClient(app) as client:`. With `AsyncClient`, wrap the app in `LifespanManager` from `asgi-lifespan`. Without it a test passes against an app whose engine was never created.
- **FAPI-24** Replace a dependency with `app.dependency_overrides[original] = fake`, keyed by the same function object used in `Depends`. Reset it after every test in fixture teardown, because the dict lives as long as the app.

## Examples

### FAPI-1 Router per resource

```python
# Bad: all endpoints in main.py, prefix and tag repeated on each one
@app.get("/orders/{order_id}", tags=["orders"])
async def read_order(order_id: int): ...

# Good: app/routers/orders.py
router = APIRouter(prefix="/orders", tags=["orders"], dependencies=[Depends(require_user)])

@router.get("/{order_id}")
async def read_order(order_id: int, session: SessionDep) -> OrderPublic: ...

# app/main.py
from .routers import orders
app.include_router(orders.router)
```

### FAPI-4 Session dependency

```python
# Bad: swallows the error, the client gets a bare 500 and nothing is logged
async def get_session():
    async with session_factory() as session:
        try:
            yield session
        except Exception:
            pass

# Good: the context manager closes the session; errors keep propagating
async def get_session():
    async with session_factory() as session:
        yield session

SessionDep = Annotated[AsyncSession, Depends(get_session)]
```

### FAPI-7 and FAPI-8 Separate models

```python
# Bad: the password hash leaves the API
@router.post("/")
async def create_user(user: UserRecord) -> UserRecord: ...

# Good
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12)

class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr

@router.post("/", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
async def create_user(data: UserCreate, session: SessionDep) -> Any:
    return await users.register(session, data)
```

### FAPI-12 Pick `def` or `async def`

```python
# Bad: sync driver inside async def, blocks the event loop
@router.get("/reports")
async def reports(db: LegacyDb = Depends(get_legacy_db)):
    return db.query("select * from reports")

# Good: plain def runs in the thread pool
@router.get("/reports")
def reports(db: LegacyDbDep):
    return db.query("select * from reports")
```

### FAPI-15 and FAPI-16 Async session setup and eager loading

```python
engine = create_async_engine(settings.database_url)
session_factory = async_sessionmaker(engine, expire_on_commit=False)

# Bad: order.lines is lazy, raises when the response model reads it
order = await session.get(Order, order_id)

# Good
result = await session.execute(
    select(Order).where(Order.id == order_id).options(selectinload(Order.lines))
)
order = result.scalar_one_or_none()
```

### FAPI-17 Domain error mapped to HTTP

```python
# Bad: the service knows about HTTP
async def get_order(session, order_id):
    ...
    raise HTTPException(status_code=404, detail="Order not found")

# Good: the service raises its own error
async def get_order(session, order_id):
    ...
    raise OrderNotFoundError(order_id)

@app.exception_handler(OrderNotFoundError)
async def order_not_found(request: Request, exc: OrderNotFoundError):
    return JSONResponse(status_code=404, content={"detail": f"Order {exc.order_id} not found"})
```

### FAPI-20 Lifespan

```python
clients: dict[str, httpx.AsyncClient] = {}

@asynccontextmanager
async def lifespan(app: FastAPI):
    clients["carrier"] = httpx.AsyncClient(base_url=settings.carrier_url)
    yield
    await clients["carrier"].aclose()
    await engine.dispose()

app = FastAPI(lifespan=lifespan)
```

### FAPI-22 and FAPI-24 Test with an override

```python
@pytest.fixture
def client(session_for_tests):
    async def override_session():
        yield session_for_tests
    app.dependency_overrides[get_session] = override_session
    with TestClient(app) as client:
        yield client
    app.dependency_overrides = {}

def test_create_user_hides_password(client):
    response = client.post("/users/", json={"email": "a@shop.test", "password": "x" * 12})
    assert response.status_code == 201
    assert "password" not in response.json()
```

## When not to apply

- FAPI-1: a service with three endpoints can live in one module. Split when the file stops being readable.
- FAPI-7: an internal tool whose input and output are the same shape does not need three models. Add the split when the first private field appears.
- FAPI-14: a background job or script outside a request opens its own session in a `with` block. The one-session-per-request rule applies to request handling.
- FAPI-17: a small service with one or two error cases may raise `HTTPException` from the endpoint. Add domain exceptions when a second caller (a job, a CLI) uses the same service.
- FAPI-21: do not use `BackgroundTasks` for work that must not be lost. It dies with the process.
- FAPI-22: a pure function behind the endpoint is tested directly. Use the HTTP client for routing, validation, serialization and dependencies.

## Sources

- [Bigger Applications](https://fastapi.tiangolo.com/tutorial/bigger-applications/), FastAPI documentation. Supports FAPI-1, FAPI-2.
- [Dependencies](https://fastapi.tiangolo.com/tutorial/dependencies/), FastAPI documentation. Supports FAPI-3, FAPI-12.
- [Dependencies with yield](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/), FastAPI documentation. Supports FAPI-4, FAPI-5, FAPI-14.
- [Handling Errors](https://fastapi.tiangolo.com/tutorial/handling-errors/), FastAPI documentation. Supports FAPI-17, FAPI-18.
- [Response Model](https://fastapi.tiangolo.com/tutorial/response-model/), FastAPI documentation. Supports FAPI-7, FAPI-8.
- [Extra Models](https://fastapi.tiangolo.com/tutorial/extra-models/), FastAPI documentation. Supports FAPI-7.
- [SQL (Relational) Databases](https://fastapi.tiangolo.com/tutorial/sql-databases/), FastAPI documentation. Supports FAPI-7, FAPI-13, FAPI-14.
- [Pydantic types: `SecretStr`](https://pydantic.dev/docs/validation/latest/api/pydantic/types/), Pydantic. Supports FAPI-11.
- [Concurrency and async / await](https://fastapi.tiangolo.com/async/), FastAPI documentation. Supports FAPI-12, FAPI-13.
- [Settings and Environment Variables](https://fastapi.tiangolo.com/advanced/settings/), FastAPI documentation. Supports FAPI-11.
- [Response Status Code](https://fastapi.tiangolo.com/tutorial/response-status-code/), FastAPI documentation. Supports FAPI-19.
- [Background Tasks](https://fastapi.tiangolo.com/tutorial/background-tasks/), FastAPI documentation. Supports FAPI-21.
- [Lifespan Events](https://fastapi.tiangolo.com/advanced/lifespan/), FastAPI documentation. Supports FAPI-20.
- [Testing](https://fastapi.tiangolo.com/tutorial/testing/), FastAPI documentation. Supports FAPI-22.
- [Async Tests](https://fastapi.tiangolo.com/advanced/async-tests/), FastAPI documentation. Supports FAPI-22, FAPI-23.
- [Testing Lifespan Events](https://fastapi.tiangolo.com/advanced/testing-lifespan/), FastAPI documentation. Supports FAPI-23.
- [Testing Dependencies with Overrides](https://fastapi.tiangolo.com/advanced/testing-dependencies/), FastAPI documentation. Supports FAPI-24.
- [Fields](https://pydantic.dev/docs/validation/latest/concepts/fields/), Pydantic. Supports FAPI-9.
- [Models](https://pydantic.dev/docs/validation/latest/concepts/models/), Pydantic. Supports FAPI-10.
- [Settings management](https://pydantic.dev/docs/validation/latest/concepts/pydantic_settings/), Pydantic. Supports FAPI-11.
- [Asynchronous I/O (asyncio)](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html), SQLAlchemy. Supports FAPI-13, FAPI-14, FAPI-15, FAPI-16, FAPI-20.
