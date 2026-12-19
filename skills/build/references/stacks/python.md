# Python

Python idioms, typing, errors, `asyncio`, logging, project layout and pytest practice. Checked against the Python documentation (docs.python.org, pages for 3.15; the rules below need Python 3.11 or later), pytest 9 stable documentation and mypy stable documentation, 2026-12-18; PY-11 and PY-29 against the Ruff, Pyright and packaging documentation, 2026-12-20. Language-independent clean-code and testing rules are in the principle files; FastAPI rules are in `fastapi.md`.

## Rules

### Idioms

- **PY-1** Never use a mutable object as a default argument. Use `None` and create the object in the body, or `field(default_factory=list)` in a dataclass. The default is evaluated once and shared by every call.
- **PY-2** Use `@dataclass` for a plain data holder instead of a hand-written `__init__`. Add `frozen=True` for values that must not change and `kw_only=True` when positional order is easy to confuse.
- **PY-3** Open files, locks, connections and sessions with `with`. Write your own with `contextlib.contextmanager` (or `asynccontextmanager`) and put the `yield` in `try`/`finally`. The resource then closes on every path, including errors.
- **PY-4** Use `pathlib.Path` for file paths: the `/` operator, `read_text()`, `write_text()`, `glob()`. Do not build paths with string concatenation or `os.path.join`.
- **PY-5** Use `enumerate(items)` when you need the index, and `zip(a, b, strict=True)` for parallel sequences whose lengths must match: plain `zip` silently drops the extra items. Do not write `range(len(items))` for the index (convention).
- **PY-6** Use a comprehension only for one `for` and at most one `if`. Write a loop when it needs more. Do not use a comprehension for its side effects.

### Typing

- **PY-7** Annotate every parameter and return value of a public function. Use `X | None` and built-in generics (`list[str]`), not `Optional` or `typing.List`. Avoid `Any`: use `object` for "any value".
- **PY-8** Declare a parameter as the abstract type the function needs (`Sequence`, `Mapping`, `Iterable`) and return a concrete type. The caller is then free to pass any compatible collection.
- **PY-9** Describe an interface the caller owns with `typing.Protocol`, so any class with the right methods fits without inheriting. Use it where you would otherwise import a concrete class just for its type.
- **PY-10** Use `TypedDict` for a dict with fixed keys that stays a dict (parsed JSON). Use a dataclass for an object you build and pass around. A `TypedDict` is checked by the type checker only, not at runtime.
- **PY-11** Run a type checker in strict mode in CI, for example `mypy --strict` or Pyright with `typeCheckingMode` set to `strict` (in `pyrightconfig.json` or under `[tool.pyright]`). In its default mode mypy does not check the body of a function without annotations, so errors in it go unseen.

### Errors

- **PY-12** Catch the specific exception you can handle (CC-20). Never write bare `except:`, and use `except Exception` only at a boundary that logs and keeps the process alive.
- **PY-13** When you translate an error, raise the new one `from` the old: `raise OrderError("...") from exc`. To re-raise unchanged, use bare `raise`. The traceback then keeps the cause (CC-23).
- **PY-14** Give the application one base exception class whose name ends in `Error`, and derive specific errors from it. Callers can catch the family or one case.
- **PY-15** Try the operation and catch the specific error (EAFP) instead of checking first. A check such as `if key in mapping` can fail between the check and the use. Keep the `try` body to the statement that raises.

### Async

- **PY-16** Never call a blocking function inside `async def`: `time.sleep`, `requests`, a sync database driver, large file reads. Use an async library or `await asyncio.to_thread(func, ...)`. One blocked call stalls every task on the loop.
- **PY-17** Run concurrent work in `asyncio.TaskGroup`. It keeps a reference to each task and cancels the rest when one fails. `gather` does not cancel the other awaitables. A bare `create_task` result must be stored, or the task can be collected mid-run.
- **PY-18** Bound every call to a remote system with `async with asyncio.timeout(seconds):`. Catch `TimeoutError` outside the block.
- **PY-19** Clean up with `try/finally`. If you catch `asyncio.CancelledError`, re-raise it after cleanup. Swallowing it breaks `TaskGroup` and `timeout`.

### Logging

- **PY-20** Use the `logging` module in library and service code, not `print`: `logger = logging.getLogger(__name__)` at the top of each module. Only the application entry point adds handlers and sets levels.
- **PY-21** Pass log arguments separately: `logger.info("Shipped %s", order_id)`, not an f-string. In an `except` block use `logger.exception(...)` to record the traceback.

### Project layout

- **PY-22** Keep metadata, dependencies and tool settings in `pyproject.toml`, with the package under `src/<name>/` and tests in a top-level `tests/` directory. The tests then run against the installed package, not the checkout.
- **PY-29** Declare the linter, the formatter and the type checker as development dependencies in `pyproject.toml` (a `[dependency-groups]` table), and run them in CI on every push: for example `ruff check`, `ruff format --check` and the type checker of PY-11. Every developer and CI then run the same tools, and a finding fails the build instead of waiting for a reviewer.

### pytest

- **PY-23** Write a fixture with `yield` and put teardown after it. Use the narrowest scope that pays for itself (`function` by default). Put fixtures shared by several test files in `conftest.py`.
- **PY-24** Use `@pytest.mark.parametrize` for one behavior with many inputs, with ids that name the case. Mark a single case with `pytest.param(..., marks=...)`.
- **PY-25** Use `monkeypatch` to change attributes, dict items and environment variables, and `tmp_path` for files. Both undo themselves after the test. Patch the name the code under test imports, not where it is defined.
- **PY-26** Assert errors with `pytest.raises(SomeError, match="pattern")`. `match` is a regex searched in the message, so the test fails when the wrong error of the same type is raised.
- **PY-27** Register every custom marker in the `markers` list of `pyproject.toml` (table `[tool.pytest]`; `[tool.pytest.ini_options]` before pytest 9) and set `strict_markers = true`. A misspelled marker is then an error, not a warning.
- **PY-28** Create test state in fixtures, not in a module-level object or in a previous test, so each test passes alone and in any order. The principle is in `testing.md`.

## Examples

### PY-1 Mutable default

```python
# Bad: every call shares one list
def add_line(order_id: str, lines: list[str] = []) -> list[str]:
    lines.append(order_id)
    return lines

# Good
def add_line(order_id: str, lines: list[str] | None = None) -> list[str]:
    lines = [] if lines is None else lines
    lines.append(order_id)
    return lines
```

### PY-9 Protocol owned by the caller

```python
# Bad: the service imports the SMTP class only for its type
from infra.smtp import SmtpMailer

def notify(mailer: SmtpMailer, to: str) -> None: ...

# Good: any object with send() fits, including a test fake
from typing import Protocol

class Mailer(Protocol):
    def send(self, to: str, body: str) -> None: ...

def notify(mailer: Mailer, to: str) -> None: ...
```

### PY-13 Keep the cause

```python
# Bad: the original error is lost
try:
    row = repo.load(order_id)
except KeyError:
    raise OrderNotFoundError(order_id)

# Good: the traceback shows the KeyError as the cause
try:
    row = repo.load(order_id)
except KeyError as exc:
    raise OrderNotFoundError(order_id) from exc
```

### PY-16 Blocking call in async code

```python
# Bad: stalls the whole event loop for the length of the request
async def fetch_rate(currency: str) -> float:
    response = requests.get(f"{BASE}/rates/{currency}")
    return response.json()["rate"]

# Good: async client
async def fetch_rate(client: httpx.AsyncClient, currency: str) -> float:
    response = await client.get(f"{BASE}/rates/{currency}")
    return response.json()["rate"]
# Blocking library with no async version: await asyncio.to_thread(call, ...)
```

### PY-17 and PY-18 Structured concurrency with a timeout

```python
# Bad: first failure leaves the other call running; no bound on time
inventory, price = await asyncio.gather(load_stock(sku), load_price(sku))

# Good
async with asyncio.timeout(5):
    async with asyncio.TaskGroup() as group:
        stock_task = group.create_task(load_stock(sku))
        price_task = group.create_task(load_price(sku))
inventory, price = stock_task.result(), price_task.result()
```

### PY-21 Log arguments

```python
# Bad: formats the string even when INFO is off; no traceback
logger.info(f"Shipped {order_id} to {address}")
try:
    ship(order)
except CarrierError as exc:
    logger.error(f"Shipping failed: {exc}")

# Good
logger.info("Shipped %s to %s", order_id, address)
try:
    ship(order)
except CarrierError:
    logger.exception("Shipping failed for %s", order_id)
```

### PY-25 Temporary files

```python
# Bad: the file is never removed if the test fails midway
def test_export():
    path = Path("export.csv")
    write_export(path)
    assert path.read_text().startswith("id,")
    path.unlink()

# Good: tmp_path is unique per test; pytest keeps no half-written file in the project
def test_export(tmp_path: Path):
    path = tmp_path / "export.csv"
    write_export(path)
    assert path.read_text().startswith("id,")
```

### PY-24 and PY-26 Parametrize and match the error

```python
@pytest.mark.parametrize(
    ("quantity", "message"),
    [(0, "at least 1"), (-3, "at least 1"), (1001, "at most 1000")],
    ids=["zero", "negative", "too-many"],
)
def test_rejects_bad_quantity(quantity: int, message: str):
    with pytest.raises(ValidationError, match=message):
        OrderLine(sku="A-1", quantity=quantity)
```

### PY-29 Tools declared with the project

```toml
# Bad: each developer installs whatever linter version they have; CI runs only the tests
[project.optional-dependencies]
test = ["pytest"]

# Good: one group holds the tools, and CI runs each of them
[dependency-groups]
dev = ["pytest", "ruff", "mypy"]

[tool.mypy]
strict = true
files = ["src", "tests"]
```

```text
# CI steps, in this order: cheapest first
ruff check
ruff format --check
mypy
pytest
```

## When not to apply

- PY-4: an API that takes `str` paths (a subprocess argument, a legacy library) gets `str(path)` at the boundary. Keep `Path` inside your code.
- PY-9: a single concrete class that will never have a second implementation or a fake needs no protocol. Use the class.
- PY-12: a worker loop or request handler may catch `Exception` once at its top, log with `logger.exception`, and continue. Do not catch it deeper.
- PY-15: when failure is costly or has side effects (charging a card, deleting a file), check the precondition first and then act under a lock or transaction.
- PY-17: for independent fire-and-forget work whose failure must not cancel its siblings, `gather(..., return_exceptions=True)` or tasks kept in a set is correct.
- PY-21: a command-line tool's normal output for the user is `print`. Use logging for diagnostics.
- PY-23: a session-scoped fixture is right for an expensive, read-only resource, such as a compiled schema. Do not give a scope above `function` to a fixture that tests mutate.
- PY-29: a throwaway script or a notebook that belongs to no project with CI. Run the tools once by hand instead of declaring them.

## Sources

- [Errors and Exceptions](https://docs.python.org/3/tutorial/errors.html), Python documentation. Supports PY-12, PY-13, PY-14, PY-15.
- [More on defining functions: default argument values](https://docs.python.org/3/tutorial/controlflow.html), Python documentation. Supports PY-1.
- [dataclasses](https://docs.python.org/3/library/dataclasses.html), Python documentation. Supports PY-1, PY-2.
- [pathlib](https://docs.python.org/3/library/pathlib.html), Python documentation. Supports PY-4.
- [Glossary: EAFP and LBYL](https://docs.python.org/3/glossary.html), Python documentation. Supports PY-15.
- [contextlib](https://docs.python.org/3/library/contextlib.html), Python documentation. Supports PY-3.
- [Built-in functions: `enumerate`, `zip`](https://docs.python.org/3/library/functions.html#zip), Python documentation. Supports PY-5.
- [Coroutines and Tasks](https://docs.python.org/3/library/asyncio-task.html), Python documentation. Supports PY-16, PY-17, PY-18, PY-19.
- [Logging HOWTO](https://docs.python.org/3/howto/logging.html), Python documentation. Supports PY-20, PY-21.
- [typing: TypedDict and Protocol](https://docs.python.org/3/library/typing.html), Python documentation. Supports PY-9, PY-10.
- [PEP 544, Protocols: structural subtyping](https://peps.python.org/pep-0544/), Python Steering Council. Supports PY-9.
- [Type hints best practices](https://typing.python.org/en/latest/reference/best_practices.html), typing.python.org. Supports PY-7, PY-8.
- [mypy command line: `--strict`](https://mypy.readthedocs.io/en/stable/command_line.html), mypy project. Supports PY-11.
- [Pyright configuration: `typeCheckingMode`](https://github.com/microsoft/pyright/blob/main/docs/configuration.md), Microsoft. Supports PY-11.
- [The Ruff Linter](https://docs.astral.sh/ruff/linter/) and [The Ruff Formatter](https://docs.astral.sh/ruff/formatter/), Astral. Support PY-29.
- [Dependency Groups](https://packaging.python.org/en/latest/specifications/dependency-groups/), Python Packaging Authority. Supports PY-29.
- [Writing your pyproject.toml](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/), Python Packaging Authority. Supports PY-22.
- [Good Integration Practices](https://docs.pytest.org/en/stable/explanation/goodpractices.html), pytest. Supports PY-22, PY-27.
- [How to use fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html), pytest. Supports PY-23, PY-28.
- [How to parametrize fixtures and test functions](https://docs.pytest.org/en/stable/how-to/parametrize.html), pytest. Supports PY-24.
- [How to monkeypatch and mock modules](https://docs.pytest.org/en/stable/how-to/monkeypatch.html), pytest. Supports PY-25.
- [How to use temporary directories](https://docs.pytest.org/en/stable/how-to/tmp_path.html), pytest. Supports PY-25.
- [How to write and report assertions](https://docs.pytest.org/en/stable/how-to/assert.html), pytest. Supports PY-26.
- [Configuration](https://docs.pytest.org/en/stable/reference/customize.html), pytest. Supports PY-27.
- [How to mark test functions](https://docs.pytest.org/en/stable/how-to/mark.html), pytest. Supports PY-27.
- [Google Python Style Guide](https://google.github.io/styleguide/pyguide.html), Google. Supports PY-1, PY-3, PY-6, PY-12, PY-14, PY-21.
