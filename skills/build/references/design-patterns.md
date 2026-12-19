# Design patterns

A selection guide: the present problem, the pattern that solves it, the simpler code to try first, and the sign that a pattern is over-engineering. SOLID and composition over inheritance are in `solid-oop.md`; layers and ports are in `clean-architecture.md`.

## Rules

### Selection discipline

- **PAT-1** Name the present problem before you name a pattern; when no current requirement has one, "none needed" is the answer. A pattern with no present problem behind it is a review finding.
- **PAT-2** Prefer the plain language feature that solves the problem: a function parameter, a map of functions, a union type with an exhaustive `switch` or `match`, keyword arguments. One variant needs no pattern: see `pragmatic-engineering.md` on one-implementation interfaces.

| Problem | Pattern | Simpler alternative to try first |
|---|---|---|
| A conditional picks one of several algorithms | Strategy | Function parameter or map of functions |
| The same status checks repeat in many methods | State | Enum, transition table, and one exhaustive `switch` per behavior |
| A skeleton is fixed, a few steps differ | Template Method | Pass the steps as functions |
| An ordered, changeable list of handlers | Chain of Responsibility | A list of functions run in a loop |
| An operation must be queued, logged or undone | Command | A function plus a data record |
| Unknown or changing receivers react to a change | Observer, publish-subscribe | A list of callbacks that the sender calls in turn |
| The concrete type depends on data | Factory function (simple factory) | A map from key to constructor |
| Related objects must come from one family | Abstract Factory | One factory function per family |
| Assembly in steps across calls, or one process yields different representations | Builder | One factory function with keyword arguments or an options object |
| One shared instance | none: dependency injection | Inject it (see `solid-oop.md`) |
| A foreign API does not fit your code | Adapter | A mapping function, or change your own side |
| Callers repeat a multi-step subsystem sequence | Facade | One module-level function |
| Add logging, metrics or caching without edits | Decorator | A higher-order function |
| Control lazy creation, access or remote calls | Proxy | A lazy getter or a wrapper function |
| A group must act like a single item in a tree | Composite | A recursive function over a union type |
| The same query logic repeats across callers | Repository | Query functions in one data-access module |
| The same null check and default repeat | Null Object | An optional value with one explicit check |

### Behavior that varies

- **PAT-3** When one operation has several interchangeable algorithms and a growing conditional picks among them, use Strategy: each algorithm is passed in as a function or object, and adding one changes no caller.
- **PAT-4** When behavior and allowed transitions depend on a status, and the same status checks repeat across methods, use State: each state owns its behavior and transitions, and a forbidden transition fails in one place.
- **PAT-5** When several variants run one fixed algorithm and differ in a few steps, use Template Method: the skeleton lives once. Pass the steps as functions when no class hierarchy exists yet (see `solid-oop.md`).
- **PAT-6** When a request passes through an ordered, changeable sequence of handlers that may handle, change or reject it, use Chain of Responsibility: handlers are added and reordered independently. Define the result when no handler accepts.
- **PAT-7** When an operation must be queued, scheduled, retried, logged or undone, use Command: the request becomes a value that holds its data, with an execute step and, for undo, a reverse step.
- **PAT-8** When a change must reach receivers that vary at runtime or that the sender must not depend on, use Observer (the sender knows them only through a subscriber interface) or publish-subscribe (it does not know them).

### Creating objects

- **PAT-9** When the type to create depends on data or configuration, choose it in one factory function or a key-to-constructor map. Use Factory Method (subclasses override creation) only in an existing hierarchy; Abstract Factory only when related families must stay consistent.
- **PAT-10** When an object is built step by step across calls, or one construction process yields different representations, use Builder: no half-built object escapes. For many fields validated together, one factory function with keyword arguments or an options object suffices.
- **PAT-11** Do not use Singleton to share one instance: inject it (see `solid-oop.md`; the composition root is in `clean-architecture.md`). A global access point hides the dependency and blocks substitution in tests.

### Wrapping and structure

- **PAT-12** When a third-party or legacy API does not fit the interface your code needs, use Adapter: one class translates calls, types and errors, so the foreign API stays out of business code.
- **PAT-13** When callers repeat the same multi-step sequence against a complex subsystem, use Facade: one simple entry point for that sequence.
- **PAT-14** When cross-cutting behavior (retry, caching, logging, metrics) must be added to an object without changing it or its callers, use Decorator: a wrapper with the same interface that can be stacked.
- **PAT-15** When access to an object needs control the object should not own (lazy creation, permission check, remote call, cache), use Proxy: same interface, and the proxy decides whether and when the real call happens.
- **PAT-16** When a tree must be processed so that a group behaves like a single item (product bundles, folders of files), use Composite: one interface, and each operation recurses through the tree.

### Data and absence

- **PAT-17** When the same query logic repeats across callers, or a complex domain model must stay apart from data mapping, use Repository: a collection-like interface that holds the query logic, so a rule such as "overdue" is written once (`find_overdue`).
- **PAT-18** When many callers repeat the same null check followed by the same default behavior, use Null Object (Special Case): return an object with the expected interface that does the default.

## Examples

### PAT-2 Strategy as a map of functions

```ts
// Bad: an interface, three classes and a context for three formulas
interface ShippingStrategy { cost(order: Order): number }
class StandardShipping implements ShippingStrategy { cost() { return 499; } }
class ExpressShipping implements ShippingStrategy {
  cost(order: Order) { return 999 + order.weightKg * 50; }
}
class PickupShipping implements ShippingStrategy { cost() { return 0; } }
class ShippingCalculator {
  constructor(private readonly strategy: ShippingStrategy) {}
  calculate(order: Order) { return this.strategy.cost(order); }
}

// Good: the same flexibility, no classes; the union keeps the map exhaustive
type ShippingMethod = "standard" | "express" | "pickup";
const shippingCostInCents: Record<ShippingMethod, (order: Order) => number> = {
  standard: () => 499,
  express: (order) => 999 + order.weightKg * 50,
  pickup: () => 0,
};
const cost = shippingCostInCents[order.shippingMethod](order);
```

### PAT-10 Builder only for step-by-step assembly

```ts
// Bad: a builder for an object made in one call; build() hides a missing "to"
class EmailBuilder {
  private email: Partial<Email> = {};
  to(address: string) { this.email.to = address; return this; }
  subject(text: string) { this.email.subject = text; return this; }
  cc(addresses: string[]) { this.email.cc = addresses; return this; }
  build(): Email { return this.email as Email; }
}
const email = new EmailBuilder().subject("Your invoice").build();

// Good: an options object; the compiler rejects a missing required field
interface EmailOptions { to: string; subject: string; cc?: string[] }
function createEmail(options: EmailOptions): Email {
  return { cc: [], ...options };
}
const email = createEmail({ to: customer.email, subject: "Your invoice" });
```

### PAT-11 Inject the one instance

```ts
// Bad: a hidden global; a test cannot swap the database
class OrderService {
  async place(order: Order) {
    await Database.getInstance().insert("orders", order);
  }
}

// Good: the one instance is injected, so a test can pass another
class OrderService {
  constructor(private readonly db: Database) {}
  async place(order: Order) {
    await this.db.insert("orders", order);
  }
}
```

### PAT-12 An adapter keeps the vendor SDK out

```python
# Bad: vendor units, response shapes and errors spread into checkout
def checkout(cart: Cart, card_token: str) -> Receipt:
    try:
        response = vendor_pay.Client().create_charge(amount_cents=int(cart.total * 100), token=card_token)
    except vendor_pay.CardDeclined as err:
        raise CheckoutFailed(str(err))
    return Receipt(order_id=cart.id, payment_ref=response["charge_id"])

# Good: checkout names what it needs; one adapter translates units and errors
class PaymentGateway(Protocol):
    def charge(self, amount: Money, card_token: str) -> PaymentRef: ...

def checkout(cart: Cart, card_token: str, payments: PaymentGateway) -> Receipt:
    return Receipt(order_id=cart.id, payment_ref=payments.charge(cart.total, card_token))

class VendorPayGateway:
    def __init__(self, client: vendor_pay.Client) -> None:
        self._client = client

    def charge(self, amount: Money, card_token: str) -> PaymentRef:
        try:
            response = self._client.create_charge(amount_cents=amount.cents, token=card_token)
        except vendor_pay.CardDeclined as err:
            raise PaymentDeclined(str(err)) from err
        return PaymentRef(response["charge_id"])
```

### PAT-14 Decorator as a higher-order function

```python
# Bad: the same timing code copied into every inventory call
def stock_level(http: HttpClient, sku: str) -> int:
    started = time.perf_counter()
    try:
        return http.get(f"/stock/{sku}").json()["level"]
    finally:
        logger.info("stock_level took %.3fs", time.perf_counter() - started)

# Good: the timing wraps the call; each call stays about inventory
def log_duration(call):
    @functools.wraps(call)
    def wrapper(*args, **kwargs):
        started = time.perf_counter()
        try:
            return call(*args, **kwargs)
        finally:
            logger.info("%s took %.3fs", call.__name__, time.perf_counter() - started)
    return wrapper

@log_duration
def stock_level(http: HttpClient, sku: str) -> int:
    return http.get(f"/stock/{sku}").json()["level"]
```

### PAT-17 The query logic lives once

```python
# Bad: a generic wrapper; every caller rebuilds the "overdue" rule
class Repository(Generic[T]):
    def filter(self, **criteria) -> list[T]:
        return list(self._session.scalars(select(self._model).filter_by(**criteria)))

sent = invoice_repo.filter(status="sent")
overdue = [invoice for invoice in sent if invoice.due_date < date.today()]

# Good: the rule is written once, under the name callers ask for
class InvoiceRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def find_overdue(self, today: date) -> list[Invoice]:
        query = select(Invoice).where(Invoice.status == "sent", Invoice.due_date < today)
        return list(self._session.scalars(query))

    def save(self, invoice: Invoice) -> None:
        self._session.add(invoice)
```

## When not to apply

- PAT-2: each variant holds its own state or several related operations: a class per variant reads better than a set of loose functions.
- PAT-3: two algorithms that rarely change: keep the `if`; Strategy only adds indirection.
- PAT-4: few states, or a state machine that rarely changes: an enum, a table of allowed transitions and one exhaustive `switch` per behavior are enough.
- PAT-5: a subclass must switch off a step of the skeleton: pass functions instead, because suppressing a step breaks substitution.
- PAT-6: the handlers and their order are fixed and known: call them in sequence in one function.
- PAT-7: the operation runs once, now, with no queue, history or undo: call the function.
- PAT-8: there is one known receiver, or the flow must read end to end: call it directly. A chain of events hides the flow, and often only a running system shows it.
- PAT-9: one concrete type, or the type never depends on data: call the constructor. An Abstract Factory for one family is speculative.
- PAT-10: the object is built in one call, even with many optional fields: use keyword arguments in Python or an options object in TypeScript.
- PAT-11: an immutable module-level value with no dependencies, such as a constant lookup table, is not a shared service: keep it a plain constant.
- PAT-12: you own both sides: change your own interface instead of adding a translator.
- PAT-13: the facade forwards each call one to one (see `pragmatic-engineering.md`), or grows to hold every operation of the app: a facade coupled to everything is a god object; split it.
- PAT-14: one method needs the behavior, or the order of stacked wrappers changes the result: write the behavior inline or in one explicit wrapper.
- PAT-15: only one call site needs the cache or the check: do it there. A proxy adds a class and can delay every response.
- PAT-16: the structure is flat or has a fixed depth: a list and a loop.
- PAT-17: a script or a thin endpoint with one query: use the data access library directly.
- PAT-18: callers must tell "absent" from "present" (show "not found", return 404): return an optional value and check it, because a Null Object hides the absence.

## Sources

- [Design Patterns catalog](https://refactoring.guru/design-patterns/catalog) and [history](https://refactoring.guru/design-patterns/history), refactoring.guru: an online catalog of the patterns in Gamma, Helm, Johnson and Vlissides, *Design Patterns* (1994), used because the book has no readable page (secondary). Supports PAT-3 to PAT-16.
- refactoring.guru behavioral pages: [Strategy](https://refactoring.guru/design-patterns/strategy) (functions in place of strategy classes), [State](https://refactoring.guru/design-patterns/state), [Template Method](https://refactoring.guru/design-patterns/template-method), [Chain of Responsibility](https://refactoring.guru/design-patterns/chain-of-responsibility), [Command](https://refactoring.guru/design-patterns/command), [Observer](https://refactoring.guru/design-patterns/observer). Supports PAT-2 to PAT-8.
- refactoring.guru creational pages: [Factory Comparison](https://refactoring.guru/design-patterns/factory-comparison) (simple factory versus Factory Method), [Factory Method](https://refactoring.guru/design-patterns/factory-method), [Abstract Factory](https://refactoring.guru/design-patterns/abstract-factory), [Builder](https://refactoring.guru/design-patterns/builder), [Singleton](https://refactoring.guru/design-patterns/singleton) (hard to test, masks coupling). Supports PAT-9, PAT-10, PAT-11.
- refactoring.guru structural pages: [Adapter](https://refactoring.guru/design-patterns/adapter), [Facade](https://refactoring.guru/design-patterns/facade), [Decorator](https://refactoring.guru/design-patterns/decorator), [Proxy](https://refactoring.guru/design-patterns/proxy), [Composite](https://refactoring.guru/design-patterns/composite). Supports PAT-12 to PAT-16.
- [Introduce Null Object](https://refactoring.guru/introduce-null-object), refactoring.guru, after Fowler's *Refactoring*. Supports PAT-18.
- [Repository](https://martinfowler.com/eaaCatalog/repository.html), Martin Fowler, *Patterns of Enterprise Application Architecture* catalog: a collection-like interface that concentrates query code, worthwhile with a complex domain model or heavy querying. Supports PAT-17.
- [Special Case](https://martinfowler.com/eaaCatalog/specialCase.html), Martin Fowler, *Patterns of Enterprise Application Architecture* catalog. Supports PAT-18.
- [Inversion of Control Containers and the Dependency Injection pattern](https://martinfowler.com/articles/injection.html), Martin Fowler. Supports PAT-11.
- [What do you mean by "Event-Driven"?](https://martinfowler.com/articles/201701-event-driven.html), Martin Fowler. Supports PAT-8.
- [Yagni](https://martinfowler.com/bliki/Yagni.html), Martin Fowler ("any abstraction that makes it harder to understand the code for current requirements is presumed guilty"). Supports PAT-1.
