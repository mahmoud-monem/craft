# SOLID and object-oriented design

Class-level rules: the five SOLID principles, composition, encapsulation, tell-don't-ask, the Law of Demeter, value objects, polymorphism, cohesion and coupling, and how they carry over to modules. React hooks are in `stacks/react.md`, named design patterns in `design-patterns.md`, and layers and the dependency rule between them in `clean-architecture.md`.

## Rules

### SOLID

- **OOP-1** Give a class one reason to change: one group of people whose requests change it. Test: list who would ask for changes; two unrelated answers, such as tax rules and PDF layout, mean split it.
- **OOP-2** Add a new variant by adding code, not by editing existing functions. Test: when one new case, such as a payment method, forces edits in several places, give that axis one extension point.
- **OOP-3** Make every subtype keep its base type's contract: no override that throws "not supported", demands more of its input, promises less in its output or breaks an invariant. Test: no caller checks the concrete type.
- **OOP-4** Shape an interface by what one kind of client calls. A class that must implement methods it leaves empty, or a client that depends on a wide interface for one method, is a finding.
- **OOP-5** Pass a business class's IO collaborators in through its constructor; never construct them inside it. Type them with an interface when a second implementation or a test fake exists (see `pragmatic-engineering.md`); where it lives: `clean-architecture.md`.

### Composition and inheritance

- **OOP-6** Reuse behavior by holding a collaborator and delegating to it, not by subclassing. Inherit only for a true subtype that passes OOP-3; subclassing to borrow a helper method is a finding.

### Encapsulation

- **OOP-7** Keep fields private and expose operations, not data: `account.withdraw(amount)`, not a public `balance` setter. Test: each invariant is enforced inside one class, not by its callers.
- **OOP-8** Never hand out a mutable internal collection. Return a copy or a read-only type (`readonly LineItem[]`, `tuple`), and offer `addItem` and `removeItem` for changes.
- **OOP-9** Hide each design decision that is likely to change, such as a storage format, a vendor or an algorithm, inside one module whose interface reveals as little of it as possible.
- **OOP-10** Tell, don't ask: when a caller reads an object's fields, decides, and writes the result back to the same object, move that decision into the object.
- **OOP-11** Call methods only on `this` or `self`, parameters, objects it creates and its own fields. For a chain like `order.customer.wallet.debit(total)`, move the work to the object that holds the data, not into a forwarding method (see `pragmatic-engineering.md`).

### Values

- **OOP-12** Model a domain value without identity (money, a date range, an email address) as a value object: immutable, validated on creation, compared by value. Separate amount and currency primitives are a finding.
- **OOP-13** Change a value by building a new instance (`dataclasses.replace`, object spread), never by mutating one that other code holds. For `readonly` and `frozen=True`, see the TypeScript and Python stack files.

### Polymorphism, cohesion and coupling

- **OOP-14** Replace a `switch` or `if` chain on a type code that repeats in more than one function with one class per variant behind a shared interface. Keep one switch where the variant is chosen.
- **OOP-15** Keep a class cohesive: each method uses most of its fields. When the methods fall into groups that touch disjoint fields, extract each group into its own class.
- **OOP-16** Depend only on another module's published interface. Importing its internal files, reading its private fields or relying on undocumented behavior is a finding.

### Without classes

- **OOP-17** Apply these rules to modules too: a module exports operations and keeps its state private. For a union with an exhaustive `switch` in place of a hierarchy, see `design-patterns.md`.

## Examples

### OOP-3 Subtype that refuses its contract

```python
# Bad: callers of DocumentStore cannot trust write()
class DocumentStore:
    def read(self, key: str) -> bytes: ...
    def write(self, key: str, data: bytes) -> None: ...

class ArchiveStore(DocumentStore):
    def write(self, key: str, data: bytes) -> None:
        raise NotImplementedError("archives are read-only")

# Good: split the contract so each type keeps every promise it makes
class DocumentReader(Protocol):
    def read(self, key: str) -> bytes: ...

class DocumentStore(DocumentReader, Protocol):
    def write(self, key: str, data: bytes) -> None: ...

class ArchiveStore:  # satisfies DocumentReader only
    def read(self, key: str) -> bytes:
        return self._archive.fetch(key)

def render_invoice(store: DocumentReader, key: str) -> str: ...
```

### OOP-5 Business class that builds its own client

```typescript
// Bad: the policy creates its IO client, so every test calls the real service
export class RefundPolicy {
  private readonly payments = new PaymentsHttpClient("https://payments.internal");

  async refund(order: Order): Promise<void> {
    if (order.daysSinceDelivery() > REFUND_WINDOW_DAYS) throw new RefundWindowClosed(order.id);
    await this.payments.refund(order.paymentId, order.total);
  }
}

// Good: the client comes in through the constructor; tests pass a fake gateway
export interface PaymentGateway {
  refund(paymentId: string, amount: Money): Promise<void>;
}

export class RefundPolicy {
  constructor(private readonly payments: PaymentGateway) {}

  async refund(order: Order): Promise<void> {
    if (order.daysSinceDelivery() > REFUND_WINDOW_DAYS) throw new RefundWindowClosed(order.id);
    await this.payments.refund(order.paymentId, order.total);
  }
}
```

### OOP-6 Inheriting to reuse one method

```python
# Bad: every SMTP method is now part of InvoiceMailer's public API
class InvoiceMailer(SmtpClient):
    def send_invoice(self, invoice: Invoice) -> None:
        self.send(invoice.customer_email, "Your invoice", render(invoice))

# Good: hold a sender and delegate; tests pass a fake sender
class InvoiceMailer:
    def __init__(self, sender: MailSender) -> None:
        self._sender = sender

    def send_invoice(self, invoice: Invoice) -> None:
        self._sender.send(invoice.customer_email, "Your invoice", render(invoice))
```

### OOP-10 Asking, then deciding for the object

```typescript
// Bad: every caller repeats the rule, and one will forget the status check
if (account.status === "active" && account.balance >= amount) {
  account.balance -= amount;
  account.history.push({ type: "withdrawal", amount });
} else {
  throw new Error("Withdrawal refused");
}

// Good: the account enforces its own rule
account.withdraw(amount);

class Account {
  withdraw(amount: number): void {
    if (this.status !== "active") throw new AccountInactive(this.id);
    if (this.balance < amount) throw new InsufficientFunds(this.id, amount);
    this.balance -= amount;
    this.history.push({ type: "withdrawal", amount });
  }
}
```

### OOP-12 Primitives in place of a value

```python
# Bad: amount and currency travel apart; nothing stops euros minus dollars
def apply_discount(amount: Decimal, currency: str, discount: Decimal) -> Decimal:
    return amount - discount

# Good: an immutable value that validates itself and compares by value
@dataclass(frozen=True)
class Money:
    amount: Decimal
    currency: str

    def __post_init__(self) -> None:
        if self.amount < 0:
            raise ValueError(f"Money cannot be negative: {self.amount} {self.currency}")

    def minus(self, other: "Money") -> "Money":
        if other.currency != self.currency:
            raise CurrencyMismatch(self.currency, other.currency)
        return Money(self.amount - other.amount, self.currency)

# Money(Decimal("5"), "EUR") == Money(Decimal("5"), "EUR")  -> True
```

### OOP-14 Repeated switch on a type code

```typescript
// Bad: every new carrier means editing each of these functions
function shippingCost(parcel: Parcel): Money {
  switch (parcel.carrier) {
    case "ground": return GROUND_RATE_PER_KG.times(parcel.weightKg);
    case "express": return EXPRESS_RATE_PER_KG.times(parcel.weightKg).plus(EXPRESS_SURCHARGE);
  }
}
function deliveryDays(parcel: Parcel): number {
  switch (parcel.carrier) {
    case "ground": return GROUND_DELIVERY_DAYS;
    case "express": return EXPRESS_DELIVERY_DAYS;
  }
}

// Good: one class per carrier; a new carrier is one new class and one factory line
interface Carrier {
  cost(parcel: Parcel): Money;
  deliveryDays(): number;
}
class GroundCarrier implements Carrier {
  cost(parcel: Parcel): Money { return GROUND_RATE_PER_KG.times(parcel.weightKg); }
  deliveryDays(): number { return GROUND_DELIVERY_DAYS; }
}
```

## When not to apply

- OOP-2: give an axis an extension point only after a second variant exists or is scheduled. Until then the plain code is right; see `pragmatic-engineering.md`.
- OOP-4: an interface with one kind of client stays whole. When the wide type is a concrete class with one implementation, depend on it; a one-method role interface would be an interface with one implementation (see `pragmatic-engineering.md`).
- OOP-5: a script, a prototype or a small CRUD service with no layer boundary: pass the concrete client in, and add no interface until a second implementation or a test fake appears. Stable code without side effects (standard library, pure helpers, value objects) is used directly.
- OOP-6: a framework that requires a base class, for models, exceptions or test cases, is subclassed as its documentation says.
- OOP-7: data transfer objects, configuration records and other data crossing a boundary are plain data with public fields.
- OOP-10: a query method that returns information for the caller to display or forward is fine; only a read-decide-write sequence on one object is a finding.
- OOP-11: fluent APIs and builders that return `this`, and navigation through plain data structures, are not violations.
- OOP-12: a value with no rule of its own and no field that must travel with it (a display name, a note) stays a primitive.
- OOP-13: an entity whose state moves through a lifecycle (an order going from placed to shipped) is mutable through its own methods. A hot loop where copying is measurably slow may mutate locally.
- OOP-14: a switch over a closed set that will not grow, such as days of the week, stays a switch even when it repeats.

## Sources

- [The Single Responsibility Principle](https://blog.cleancoder.com/uncle-bob/2014/05/08/SingleReponsibilityPrinciple.html), Robert C. Martin. Supports OOP-1, OOP-15.
- *Clean Code*, Robert C. Martin, chapter 10, "Cohesion" (book, not verified online). Supports OOP-15.
- [Inversion of Control Containers and the Dependency Injection pattern](https://martinfowler.com/articles/injection.html), Martin Fowler. Supports OOP-5.
- [The Open Closed Principle](https://blog.cleancoder.com/uncle-bob/2014/05/12/TheOpenClosedPrinciple.html), Robert C. Martin. Supports OOP-2.
- [Solid Relevance](https://blog.cleancoder.com/uncle-bob/2020/10/18/Solid-Relevance.html), Robert C. Martin. Supports OOP-2, OOP-3, OOP-4, OOP-5, OOP-14, OOP-17.
- [A Behavioral Notion of Subtyping](https://www.cs.cmu.edu/~wing/publications/LiskovWing94.pdf), Barbara Liskov and Jeannette Wing. Supports OOP-3.
- [Clean Code, second edition, sample chapter "First Principles"](https://ptgmedia.pearsoncmg.com/images/9780135398579/samplepages/9780135398579_Sample.pdf), Robert C. Martin, Pearson. Supports OOP-2, OOP-5, OOP-14.
- [Clean Code, first edition, sample pages with the table of contents](https://ptgmedia.pearsoncmg.com/images/9780132350884/samplepages/9780132350884.pdf), Robert C. Martin, Pearson. Table of contents only (headings): "Prefer Polymorphism to If/Else or Switch/Case". Supports OOP-14.
- [Design Principles from Design Patterns](https://www.artima.com/articles/design-principles-from-design-patterns), Erich Gamma interviewed by Bill Venners. Supports OOP-5, OOP-6, OOP-16.
- [On the Criteria To Be Used in Decomposing Systems into Modules](https://wstomv.win.tue.nl/edu/2ip30/references/criteria_for_modularization.pdf), David Parnas. Supports OOP-7, OOP-9, OOP-16, OOP-17.
- [TellDontAsk](https://martinfowler.com/bliki/TellDontAsk.html), Martin Fowler. Supports OOP-7, OOP-10, OOP-11.
- [ValueObject](https://martinfowler.com/bliki/ValueObject.html), Martin Fowler. Supports OOP-12, OOP-13.
- [Law of Demeter: general formulation](https://www2.ccs.neu.edu/research/demeter/demeter-method/LawOfDemeter/general-formulation.html), Karl Lieberherr, Northeastern University. Supports OOP-11.
- Refactoring catalog, Martin Fowler: [Encapsulate Collection](https://refactoring.com/catalog/encapsulateCollection.html) supports OOP-8; [Replace Conditional with Polymorphism](https://refactoring.com/catalog/replaceConditionalWithPolymorphism.html) supports OOP-14.
- [dataclasses](https://docs.python.org/3/library/dataclasses.html), Python documentation. Supports OOP-13.
- [Classes](https://www.typescriptlang.org/docs/handbook/2/classes.html), TypeScript Handbook. Supports OOP-7.
