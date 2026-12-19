# Clean architecture

Rules for the dependency rule, the layers and what belongs in each, ports and adapters, what crosses a boundary, the composition root, and where validation, transactions and mapping sit. Class-level dependency inversion is in `solid-oop.md`, REST and database specifics in `rest-api.md` and `backend.md`, and framework module layout in the stack files.

## Rules

### Dependency rule

- **ARCH-1** Point every source-code dependency inward: frameworks and drivers, then adapters, then use cases, then entities. Test: no import in an entity or use-case module names an adapter module, a framework, an ORM or a vendor SDK.
- **ARCH-2** Treat the framework, database and UI as details: entities and use cases carry no framework decorators, base classes or annotations. Test: a use case runs in a unit test with no server or database.

### Layers

- **ARCH-3** Put the rules that hold for the business as a whole in entities: invariants and calculations, such as "an order total is never negative". Entities import nothing from use cases or adapters.
- **ARCH-4** Write one use case per application operation, named for it: `PlaceOrder`, `CancelSubscription`. Test: the list of use cases reads as a list of what the system does.
- **ARCH-5** Put rules specific to one operation (step order, ports to call, result shape) in its use case; put rules true for every operation in the entity. A use case repeating an entity invariant is a finding.
- **ARCH-6** Keep adapters to converting data: a controller or command-line handler maps input and calls one use case; a presenter only translates; a repository translates and may hold a named query for a domain criterion (`findOverdue`). A business decision in a controller is a finding.

### Ports and adapters

- **ARCH-7** Declare each port in the application core, named and shaped for what the use case needs (`OrderRepository.findOpenByCustomer`), not for a vendor API. An adapter in the outer layer implements it. Injection mechanics: see `solid-oop.md`.
- **ARCH-8** Let every driver, such as an HTTP route, a command-line command, a queue consumer or a test, call the same use case. Test: no business step is copied between two entry points.

### Boundaries

- **ARCH-9** Pass simple data across a boundary: plain records, DTOs or primitives shaped for the inner layer. A use case never accepts or returns an ORM model, a database row, or a framework request or response.
- **ARCH-10** Map external formats in the adapter: request to use-case input in the controller, rows to entities in the repository. A use case builds its own result type but never parses a request or a row.
- **ARCH-11** Validate shape at the edge and rules in the core. The adapter parses types, required fields and formats into a typed input; entities and use cases enforce business rules such as stock or credit limits.
- **ARCH-12** Let the use case begin and commit its transaction, through a unit-of-work port when its tests run without a database; repositories never commit, and controllers never open one. Scope: see `backend.md`.
- **ARCH-13** Raise domain errors from the core (`OutOfStock`, `OrderNotFound`), and translate them into status codes or messages in the adapter. A use case that raises an HTTP exception breaks ARCH-1.

### Composition root

- **ARCH-14** Create and wire the concrete adapters in one composition root at the entry point: `main`, the app factory or the DI module. No other code constructs adapters or asks a container for them.
- **ARCH-15** Pass configuration values to use cases and entities as arguments from the composition root. Loading and validating configuration: see `backend.md`.

### Structure and tests

- **ARCH-16** Once a system has several business capabilities, make each one a top-level folder, layered inside. The tree names what the system does, not the framework's categories.
- **ARCH-17** Unit-test use cases against in-memory fakes of their ports. Which tests use real technology: see `testing.md`.

### Proportion

- **ARCH-18** Add a layer, port or mapping only for a present need: business rules worth testing without IO, a second driver, or a second data source. Forwarding layers: see `pragmatic-engineering.md`.

## Examples

### ARCH-1 Use case that imports infrastructure

```typescript
// Bad: the use case knows the ORM, the mail vendor and the environment
import { OrderRecord } from "../infrastructure/orm/order-record";
import { MailVendorClient } from "../infrastructure/mail/mail-vendor-client";

export class PlaceOrder {
  async execute(input: PlaceOrderInput): Promise<PlaceOrderResult> {
    const record = await OrderRecord.create({ customerId: input.customerId, items: input.items });
    await new MailVendorClient(process.env.MAIL_KEY!).send(record.customerEmail, "Order placed");
    return { orderId: record.id };
  }
}

// Good: the use case depends on the entity and on ports declared beside it
import { Order } from "../domain/order";
import type { OrderRepository, Notifier } from "./ports";

export class PlaceOrder {
  constructor(private readonly orders: OrderRepository, private readonly notifier: Notifier) {}
  async execute(input: PlaceOrderInput): Promise<PlaceOrderResult> {
    const order = Order.place(input.customerId, input.items);
    await this.orders.save(order);
    await this.notifier.orderPlaced(order);
    return { orderId: order.id };
  }
}
```

### ARCH-11 Validation in the wrong layer

```python
# Bad: the handler enforces a business rule; the use case gets a raw dict
def create_order_handler(body: dict) -> dict:
    if inventory.available(body["sku"]) < int(body["quantity"]):
        return {"status": 409, "error": "out of stock"}
    return place_order.execute(body)

# Good: the adapter parses shape into a typed input; the core owns the rule
@dataclass(frozen=True)
class PlaceOrderInput:
    sku: str
    quantity: int

def create_order_handler(body: dict) -> dict:
    command = parse_place_order(body)  # raises InvalidRequest on missing or malformed fields
    result = place_order.execute(command)
    return {"status": 201, "order_id": result.order_id}

class PlaceOrder:
    def execute(self, command: PlaceOrderInput) -> PlaceOrderResult:
        product = self._products.get(command.sku)
        order = Order.place(product, command.quantity)  # raises OutOfStock
        self._orders.add(order)
        return PlaceOrderResult(order.id)
```

### ARCH-12 Transaction owned by the repository

```typescript
// Bad: each save commits on its own; a crash between them loses stock
async execute(input: TransferStockInput): Promise<void> {
  const from = await this.warehouses.get(input.fromId);
  const to = await this.warehouses.get(input.toId);
  from.release(input.sku, input.quantity);
  to.receive(input.sku, input.quantity);
  await this.warehouses.save(from); // commits
  await this.warehouses.save(to); // commits again
}

// Good: the use case wraps the whole operation in one unit of work
async execute(input: TransferStockInput): Promise<void> {
  await this.unitOfWork.run(async ({ warehouses }) => {
    const from = await warehouses.get(input.fromId);
    const to = await warehouses.get(input.toId);
    from.release(input.sku, input.quantity);
    to.receive(input.sku, input.quantity);
    await warehouses.save(from);
    await warehouses.save(to);
  }); // commits once, or rolls back if anything throws
}
```

### ARCH-13 Web exception raised in the core

```python
# Bad: the use case depends on the web framework
from fastapi import HTTPException

class CancelOrder:
    def execute(self, order_id: str) -> None:
        order = self._orders.get(order_id)
        if order is None:
            raise HTTPException(status_code=404, detail="Order not found")
        order.cancel()
        self._orders.save(order)

# Good: the use case raises a domain error ...
class CancelOrder:
    def execute(self, order_id: str) -> None:
        order = self._orders.get(order_id)
        if order is None:
            raise OrderNotFound(order_id)
        order.cancel()
        self._orders.save(order)

# ... and the web adapter maps it to a problem-details response
@app.exception_handler(OrderNotFound)
async def order_not_found(request: Request, exc: OrderNotFound) -> JSONResponse:
    return JSONResponse(status_code=404, media_type="application/problem+json", content={
        "type": "about:blank", "title": "Not Found", "status": 404, "detail": str(exc)})
```

### ARCH-14 Wiring spread across classes

```typescript
// Bad: the controller builds its own object graph and reads the environment
export class OrdersController {
  private readonly placeOrder = new PlaceOrder(
    new SqlOrderRepository(createDbPool(process.env.DATABASE_URL!)),
    new SmtpNotifier(process.env.SMTP_HOST!),
  );
}

// Good: main.ts is the only file that knows the concrete classes
// main.ts
const config = loadConfig(process.env);
const db = createDbPool(config.databaseUrl);
const placeOrder = new PlaceOrder(new SqlOrderRepository(db), new SmtpNotifier(config.smtpHost));
startHttpServer({ orders: new OrdersController(placeOrder) }, config.port);

// orders-controller.ts
export class OrdersController {
  constructor(private readonly placeOrder: PlaceOrder) {}
}
```

### ARCH-18 Four layers for plain CRUD

```python
# Bad: an endpoint with no business rule, built as entity, port, adapter, use case and mapper
class Note: ...                          # entity with no invariant
class NoteRepository(Protocol): ...      # port
class SqlNoteRepository: ...             # adapter
class CreateNote: ...                    # use case: store and return
class NoteMapper: ...                    # row, entity and DTO conversions

# Good: nothing to protect yet; one handler and one data-access module
def create_note(body: NoteCreate) -> NoteOut:
    note_id = notes_table.insert(owner_id=body.owner_id, text=body.text)
    return NoteOut(id=note_id, owner_id=body.owner_id, text=body.text)

# When a rule arrives, such as a note quota per owner, add the use case and its port then.
```

## When not to apply

- ARCH-3: an operation with no business rule needs no entity. A read-only query may go from the adapter to a query function that returns the response DTO.
- ARCH-4: a script, a prototype, a spike or a small CRUD service whose logic is "check the input, store it, return it" does not need four layers; the same holds for ARCH-6 to ARCH-10 and ARCH-12. Input shape is still validated at the edge (see `backend.md`). Use the framework's default structure, with handlers calling a data-access module. Add entities, use cases and ports when a business rule appears that must be tested without IO, or when a second driver or data source appears.
- ARCH-7: do not declare ports for the standard library, for pure helpers, or for a library used inside one adapter only. The number of ports is a judgment call; a few broad ones are fine.
- ARCH-9: inside one adapter, between the ORM and the repository, framework objects are fine. The rule applies at the edge of the core.
- ARCH-12: an operation that spans several services or databases cannot use one transaction; see `backend.md`.
- ARCH-14: in a script, the `main` function is the composition root. A DI container is optional.
- ARCH-16: a small system may keep the framework's default top-level layout.

## Sources

- [The Clean Architecture](https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html), Robert C. Martin. Supports ARCH-1, ARCH-2, ARCH-3, ARCH-4, ARCH-5, ARCH-6, ARCH-9, ARCH-10, ARCH-13, ARCH-17.
- [Screaming Architecture](https://blog.cleancoder.com/uncle-bob/2011/09/30/Screaming-Architecture.html), Robert C. Martin. Supports ARCH-2, ARCH-4, ARCH-16.
- [Hexagonal Architecture](https://alistair.cockburn.us/hexagonal-architecture/), Alistair Cockburn. Supports ARCH-6, ARCH-7, ARCH-8, ARCH-17.
- [The Onion Architecture, part 1](https://jeffreypalermo.com/2008/07/the-onion-architecture-part-1/), Jeffrey Palermo. Supports ARCH-1, ARCH-7, ARCH-18.
- [PresentationDomainDataLayering](https://martinfowler.com/bliki/PresentationDomainDataLayering.html), Martin Fowler. Supports ARCH-11, ARCH-16, ARCH-18.
- [Service Layer](https://martinfowler.com/eaaCatalog/serviceLayer.html), Martin Fowler. Supports ARCH-4, ARCH-8, ARCH-12.
- [Unit of Work](https://martinfowler.com/eaaCatalog/unitOfWork.html), Martin Fowler. Supports ARCH-12.
- [AnemicDomainModel](https://martinfowler.com/bliki/AnemicDomainModel.html), Martin Fowler, quoting Eric Evans on the application layer. Supports ARCH-5.
- [Data Transfer Object](https://martinfowler.com/eaaCatalog/dataTransferObject.html), Martin Fowler. Supports ARCH-9, ARCH-10.
- [Parse, don't validate](https://lexi-lambda.github.io/blog/2019/11/05/parse-don-t-validate/), Alexis King. Supports ARCH-11.
- [Composition Root](https://blog.ploeh.dk/2011/07/28/CompositionRoot/), Mark Seemann. Supports ARCH-14.
- [Inversion of Control Containers and the Dependency Injection pattern](https://martinfowler.com/articles/injection.html), Martin Fowler. The assembler passes the file name to the finder's constructor, and configuration is kept apart from use. Supports ARCH-14, ARCH-15.
- [Handling Errors](https://fastapi.tiangolo.com/tutorial/handling-errors/), FastAPI documentation. Supports the ARCH-13 example.
