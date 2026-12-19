# Pragmatic engineering

How much to build and when: YAGNI, simplicity, duplication of knowledge, design for change, performance, and the scope of a change. Naming, functions and error handling are in `clean-code.md`; patterns are in `design-patterns.md`; tests are in `testing.md`.

## Rules

### Build only what is needed

- **PRAG-1** Build only what a current requirement needs: no feature, hook, flag or parameter "for later". A presumptive feature costs effort now, delays real work and slows every later change.
- **PRAG-2** Choose the simplest design that passes the tests, reveals intention and has no duplication, then remove every element that serves none of these. Beck's rules of simple design apply in that order.
- **PRAG-3** Size the solution to the task: a function before a class, a module before a service, a script for a one-off job. Add a queue, cache or plugin system only when the requirement calls for it.

### Signs of over-engineering

- **PRAG-4** Delete speculative generality: abstract classes, hooks and extension points that no current caller uses. Check: each has a caller in the change or in existing code. Unused parameters and dead code are in `clean-code.md`.
- **PRAG-5** Do not add an interface, abstract class or protocol that has one implementation and no test fake. Depend on the concrete class, and extract the interface when a second implementation or a fake arrives.
- **PRAG-6** Do not make a value configurable when it has one case: write a named constant. Add a setting when a second environment or customer needs a different value today.
- **PRAG-7** Remove a class, function or layer that only forwards calls unchanged, and call the target directly. A layer earns its place by translating, deciding or protecting something.
- **PRAG-8** Do not build a framework, generic engine or rule language for one use: write the specific code. A generic mechanism with one client is harder to read than the code it replaces.

### Duplication

- **PRAG-9** Remove duplicated knowledge, not look-alike code: each business rule, constant, schema and format has one authoritative place. Two blocks that look alike but change for different reasons are not duplicates.
- **PRAG-10** Extract shared code at the third occurrence, not the second: by then the common shape is known. Duplication is a hint, not a command.
- **PRAG-11** When a shared function grows parameters and conditionals to serve callers that differ, inline it back into its callers and extract only what is truly common. Duplication is cheaper than the wrong abstraction.

### Design for change

- **PRAG-12** Check that one requirement change edits one module; a change that ripples into unrelated modules shows that they are coupled (class level: see `solid-oop.md`).
- **PRAG-13** Postpone a decision that is expensive to reverse (data store, vendor, public API, data format) until a requirement forces it, and decide easily reversed ones quickly. To hide a decision inside one module, see `solid-oop.md`.
- **PRAG-14** Get one thin path working end to end first (input, logic, storage, output), then grow it feature by feature. Do not finish one layer in isolation before anything runs.

### Performance

- **PRAG-15** Write the clear version first, and optimize only a bottleneck you have measured, with a profile or benchmark before and after the change. Bottlenecks occur in surprising places, so guesses miss them.
- **PRAG-16** Estimate the order of growth of an algorithm on data that grows, and pick the better one when it costs no clarity: a map lookup instead of a nested scan is not premature optimization.

### Scope

- **PRAG-17** Leave no broken window in the code you change: no disabled test, suppressed warning or known bug without a record. Fix a small one in the lines you touch; record a larger one.
- **PRAG-18** Keep a change inside its task: every hunk in the diff traces to the requirement. Put unrelated refactors, renames, formatting and dependency upgrades in a separate change.

## Examples

### PRAG-6 One case needs no configuration

```ts
// Bad: options for formats and settings that no caller uses
interface ExportOptions {
  format: "csv" | "xlsx" | "json";
  delimiter?: string;
  includeHeader?: boolean;
}
function exportOrders(orders: Order[], options: ExportOptions): string {
  if (options.format !== "csv") throw new Error("Not implemented");
  const delimiter = options.delimiter ?? ",";
  const rows = orders.map((o) => [o.id, o.customerName, o.totalCents].join(delimiter));
  const header = ["id", "customer", "total_cents"].join(delimiter);
  return (options.includeHeader === false ? rows : [header, ...rows]).join("\n");
}

// Good: the one export the requirement asks for
const HEADER = "id,customer,total_cents";
function exportOrdersCsv(orders: Order[]): string {
  const rows = orders.map((o) => [o.id, o.customerName, o.totalCents].join(","));
  return [HEADER, ...rows].join("\n");
}
```

### PRAG-5 One implementation needs no interface

```python
# Bad: an abstract base class with a single subclass
class PricingPolicy(ABC):
    @abstractmethod
    def price(self, product: Product, quantity: int) -> Money: ...

class StandardPricing(PricingPolicy):
    def price(self, product: Product, quantity: int) -> Money:
        discount = BULK_DISCOUNT if quantity >= BULK_QUANTITY else Decimal("0")
        return product.list_price * quantity * (1 - discount)

class QuoteService:
    def __init__(self, pricing: PricingPolicy) -> None:
        self._pricing = pricing

# Good: no IO, so tests need no fake; use the one class directly
class StandardPricing:
    def price(self, product: Product, quantity: int) -> Money:
        discount = BULK_DISCOUNT if quantity >= BULK_QUANTITY else Decimal("0")
        return product.list_price * quantity * (1 - discount)

class QuoteService:
    def __init__(self, pricing: StandardPricing) -> None:
        self._pricing = pricing
```

### PRAG-7 A wrapper that only forwards

```ts
// Bad: every method passes straight through to the library
class AppLogger {
  constructor(private readonly logger: Logger) {}
  info(message: string) { this.logger.info(message); }
  warn(message: string) { this.logger.warn(message); }
  error(message: string) { this.logger.error(message); }
}
const log = new AppLogger(pino());
log.info("order placed");

// Good: use the library directly; wrap it when the wrapper adds a decision
const logger = pino({ level: config.logLevel });
logger.info({ orderId: order.id }, "order placed");
```

### PRAG-9 Knowledge, not look-alike code

```python
# Bad: one business rule written in two places
# cart.py
if cart.subtotal >= Decimal("50.00"):
    cart.shipping = Decimal("0")
# emails.py
body += "Free shipping from 50 EUR."

# Good: the rule has one home, and both places use it
# shipping.py
FREE_SHIPPING_FROM = Money(Decimal("50.00"), "EUR")

def shipping_fee(subtotal: Money) -> Money:
    return Money.zero("EUR") if subtotal >= FREE_SHIPPING_FROM else STANDARD_FEE

# emails.py
body += f"Free shipping from {FREE_SHIPPING_FROM}."

# Not duplication: the same shape today, different reasons to change
def validate_shipping_address(address: Address) -> list[str]: ...
def validate_billing_address(address: Address) -> list[str]: ...
```

### PRAG-11 Undo the wrong abstraction

```python
# Bad: one function bent to serve three callers with flags
def format_customer_name(customer, for_invoice=False, for_email=False, upper=False):
    name = f"{customer.first_name} {customer.last_name}"
    if for_invoice and customer.company:
        name = f"{customer.company} (attn. {name})"
    if for_email:
        name = customer.first_name
    return name.upper() if upper else name

# Good: inlined back; each caller keeps only the code it runs
def invoice_addressee(customer: Customer) -> str:
    full_name = f"{customer.first_name} {customer.last_name}"
    return f"{customer.company} (attn. {full_name})" if customer.company else full_name

def email_greeting_name(customer: Customer) -> str:
    return customer.first_name
```

### PRAG-16 Order of growth at no cost in clarity

```ts
// Bad: a scan inside a loop: orders x customers comparisons
const rows = orders.map((order) => ({
  order,
  customer: customers.find((c) => c.id === order.customerId),
}));

// Good: index once, then look up: orders + customers steps, just as clear
const customersById = new Map(customers.map((c) => [c.id, c]));
const rows = orders.map((order) => ({
  order,
  customer: customersById.get(order.customerId),
}));
```

## When not to apply

- PRAG-1: work that makes code easier to change, such as refactoring and tests, is not a presumptive feature. A need that is scheduled for the current release is a current requirement.
- PRAG-3: the requirement states numbers for scale, availability or compliance: size the solution for those numbers, and name them in the design.
- PRAG-5: the interface belongs to a published library whose users supply implementations: keep it. Ports are in `clean-architecture.md`.
- PRAG-6: the value differs between environments today (URLs, credentials, per-deployment limits): read it from configuration.
- PRAG-7: the wrapper is the adapter that `testing.md` asks for because neither the third-party type nor its vendor's fake can be used in tests, or a port that keeps an infrastructure import out of the core: keep it, and name that reason.
- PRAG-8: you are building a library or framework, and its users are the clients: generality for them is the requirement.
- PRAG-10: the copies state the same business rule (a tax rate, a validation): remove the second copy at once, as PRAG-9 says.
- PRAG-14: the open question is whether an approach works at all (a library's limits, a performance ceiling): write a throwaway prototype, learn from it, and delete it rather than ship it.
- PRAG-15: a stated performance requirement or a hot path known from earlier measurements: design for it from the start, and still measure.
- PRAG-17: a warning suppressed on purpose, with a comment that says why (a known linter false positive): keep it.
- PRAG-18: a small cleanup in lines the change already touches: include it, and name it in the change description.

## Sources

- [The Pragmatic Programmer: tips](https://pragprog.com/tips/), Andy Hunt and Dave Thomas, 20th anniversary edition: tips 5, 15, 17, 18, 20, 21, 63, 64. Supports PRAG-9, PRAG-12, PRAG-13, PRAG-14, PRAG-16, PRAG-17.
- [Orthogonality and the DRY Principle](https://www.artima.com/articles/orthogonality-and-the-dry-principle), interview with Andy Hunt and Dave Thomas, Artima. Supports PRAG-9, PRAG-12.
- [Tracer Bullets and Prototypes](https://www.artima.com/articles/tracer-bullets-and-prototypes), interview with Andy Hunt and Dave Thomas, Artima. Supports PRAG-14.
- [Yagni](https://martinfowler.com/bliki/Yagni.html), Martin Fowler. Supports PRAG-1, PRAG-3, PRAG-6, PRAG-8.
- [BeckDesignRules](https://martinfowler.com/bliki/BeckDesignRules.html), Martin Fowler, on Kent Beck's rules of simple design. Supports PRAG-2.
- [InterfaceImplementationPair](https://martinfowler.com/bliki/InterfaceImplementationPair.html), Martin Fowler. Supports PRAG-5.
- [Is Design Dead?](https://martinfowler.com/articles/designDead.html), Martin Fowler, section on reversibility. Supports PRAG-13.
- [The Wrong Abstraction](https://sandimetz.com/blog/2016/1/20/the-wrong-abstraction), Sandi Metz. Supports PRAG-11.
- [Speculative Generality](https://refactoring.guru/smells/speculative-generality), refactoring.guru, after Fowler's *Refactoring* (secondary). Supports PRAG-4, PRAG-8.
- [Middle Man](https://refactoring.guru/smells/middle-man), refactoring.guru, after Fowler's *Refactoring* (secondary). Supports PRAG-7.
- [When to refactor](https://refactoring.guru/refactoring/when), refactoring.guru, the rule of three from Fowler's *Refactoring* (secondary). Supports PRAG-10.
- [Canon TDD](https://newsletter.kentbeck.com/p/canon-tdd), Kent Beck ("Duplication is a hint, not a command"). Supports PRAG-10.
- [Donald Knuth](https://en.wikiquote.org/wiki/Donald_Knuth), Wikiquote, quoting "Structured Programming with go to Statements", *Computing Surveys* 6:4 (1974): "premature optimization is the root of all evil", "that critical 3%". Supports PRAG-15, PRAG-16.
- [Notes on Programming in C](https://www.lysator.liu.se/c/pikestyle.html), Rob Pike, rules 1 and 2 ("Measure."). Supports PRAG-15.
- [Small CLs](https://google.github.io/eng-practices/review/developer/small-cls.html), Google Engineering Practices. Supports PRAG-17, PRAG-18.
