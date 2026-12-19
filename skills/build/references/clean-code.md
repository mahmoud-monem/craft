# Clean code

Code-level rules for names, functions, comments, the order of code in a file, error handling, literal values and dead code. Class design and SOLID are in `solid-oop.md`, layers in `clean-architecture.md`, YAGNI, KISS, DRY and abstraction timing in `pragmatic-engineering.md`, and tests in `testing.md`.

## Rules

### Names

- **CC-1** Name a variable for its role in the domain, not for its type or storage: `overdueInvoices`, not `list2`, `data` or `invoiceArray`. Test: a reader knows what it holds without reading the assignment.
- **CC-2** Name a function with a verb phrase that says what it does, and a boolean as a predicate: `sendReminder`, `isOverdue`, `hasAccess`. A bare `process`, `handle` or `doWork` is a finding.
- **CC-3** Use one word per concept across the code base, and never one word for two concepts. Not `fetchUser`, `getOrder` and `retrieveInvoice` for the same kind of read.
- **CC-4** Write words out: `customerAddress`, not `custAddr`. A one-letter or short name is fine only when its scope is a few lines, such as a loop index or a lambda parameter.
- **CC-5** Put every side effect in the name: a function that creates a record when it finds none is `getOrCreateCart`, not `getCart`. Test: no caller is surprised by a write.

### Functions

- **CC-6** Give a function one purpose at one level of abstraction. Test: describing it needs no "and".
- **CC-7** Handle error and edge cases first with guard clauses that return or raise, so the main path stays at the lowest indent. An `if`/`else` nested three levels deep is a finding.
- **CC-8** Take at most three parameters. Group values that travel together into one object (`DateRange`, `Address`), and pass the rest as keyword or named options.
- **CC-9** Do not pass a boolean that selects what a function does. Write two functions (`shipExpress`, `shipStandard`), or let the function derive the choice from its own data.
- **CC-10** Do not change an argument or shared state that the function's name does not announce. Replace an output parameter with a return value or a method on the changed object: `report.appendFooter()`, not `appendFooter(report)`.
- **CC-11** Separate commands from queries: a function either changes state or returns data, not both. A getter that writes, or a `saveAndGetTotal`, is a finding.

### Comments

- **CC-12** Comment only what the code cannot say: why a decision was made, a warning of consequences, a link to a spec or a ticket. Delete comments that restate the code.
- **CC-13** Before writing a comment that explains what code does, make the code say it: extract a named function or an explaining variable.
- **CC-14** Update or delete a comment in the same change that alters the code it describes. A `TODO` links the ticket that tracks it, not a person.

### Order in a file

- **CC-15** Order a file top-down: the public entry point first, then the helpers it calls, each below its first caller. Test: the file reads in one direction without jumping back up.
- **CC-16** Declare a local variable just before its first use, in the narrowest scope that needs it.

### Errors

- **CC-17** Signal failure with an exception, or with the typed result the project already uses. Never return a sentinel such as `-1`, `false`, `""` or an error code that the caller can ignore.
- **CC-18** Do not return `null` or `None` to signal failure: raise, or return an empty collection or a special-case object. Return a missing value only where absence is normal and the type shows it.
- **CC-19** Never swallow an error. An empty `catch` or `except`, or one that only logs and then continues as if the call succeeded, is a finding unless a comment says why that is safe.
- **CC-20** Catch only the exception types you can handle, around the fewest lines that can raise them. Let the rest propagate to one top-level handler that logs and reports.
- **CC-21** Fail fast: check arguments and configuration where they enter, and raise at once. Do not replace a missing or invalid value with a silent default.
- **CC-22** Write an error message for the person who fixes the fault: what failed, plus the identifying values. `Invoice 812: no tax rate for region "north"`, not `Invalid input`.
- **CC-23** When you catch a low-level error and raise one that fits the caller, keep the original as the cause: `raise ... from err` in Python, `new Error(message, { cause: err })` in TypeScript.

### Literals and dead code

- **CC-24** Replace a magic number or string with a named constant or an enum member: `MAX_LOGIN_ATTEMPTS`, `OrderStatus.Shipped`. A value whose meaning is obvious in place, such as 0, 1 or an empty string, stays inline.
- **CC-25** Delete dead code, unused parameters and commented-out code. Version control keeps the history.

## Examples

### CC-9 Flag argument

```python
# Bad: the call site reads ship(order, True)
def ship(order: Order, express: bool) -> Shipment:
    if express:
        order.add_fee(EXPRESS_FEE)
        return carriers.overnight().book(order)
    return carriers.ground().book(order)

# Good: each call site says which operation it wants
def ship_express(order: Order) -> Shipment:
    order.add_fee(EXPRESS_FEE)
    return carriers.overnight().book(order)

def ship_standard(order: Order) -> Shipment:
    return carriers.ground().book(order)
```

### CC-11 Query that changes state

```typescript
// Bad: reading the balance also charges the late fee
class Account {
  getBalance(): number {
    if (this.isPastDue()) this.balance += LATE_FEE;
    return this.balance;
  }
}

// Good: one command and one query; the caller decides the order
class Account {
  applyLateFeeIfPastDue(): void {
    if (this.isPastDue()) this.balance += LATE_FEE;
  }

  getBalance(): number {
    return this.balance;
  }
}
```

### CC-18 Null for two meanings

```typescript
// Bad: null means both "no such customer" and "the lookup failed"
async function findCustomer(email: string): Promise<Customer | null> {
  try {
    const response = await customerApi.getByEmail(email);
    return parseCustomer(await response.json());
  } catch {
    return null;
  }
}

// Good: "not found" is a typed, normal outcome; a failed lookup throws
async function findCustomer(email: string): Promise<Customer | undefined> {
  const response = await customerApi.getByEmail(email);
  if (response.status === 404) return undefined;
  if (!response.ok) throw new CustomerLookupError(email, response.status);
  return parseCustomer(await response.json());
}
```

### CC-20 Broad catch around too much code

```python
# Bad: hides a typo, a bug in mark_paid and a declined card alike
def charge(order):
    try:
        payment = gateway.charge(order.customer_id, order.total)
        order.mark_paid(payment.id)
        notify_customer(order)
    except Exception:
        logger.error("charge failed")

# Good: catch the one failure you can handle, around the call that raises it
def charge(order: Order) -> None:
    try:
        payment = gateway.charge(order.customer_id, order.total)
    except CardDeclinedError as err:
        order.mark_declined(reason=err.reason)
        return
    order.mark_paid(payment.id)
    notify_customer(order)
```

### CC-21 Invalid argument patched over

```python
# Bad: a slot in the past is quietly moved to "now"; the customer misses the delivery
def schedule_delivery(order: Order, slot: datetime) -> Delivery:
    start = max(slot, datetime.now(timezone.utc))
    return deliveries.book(order.id, start)

# Good: reject the bad argument where it enters, and say what is wrong
def schedule_delivery(order: Order, slot: datetime) -> Delivery:
    if slot <= datetime.now(timezone.utc):
        raise InvalidDeliverySlot(f"Order {order.id}: slot {slot.isoformat()} is in the past")
    return deliveries.book(order.id, slot)
```

### CC-23 Lost cause

```typescript
// Bad: the original error and the invoice id are both lost
try {
  return toInvoice(await invoiceStore.load(id));
} catch (err) {
  throw new Error("Failed to load invoice");
}

// Good: name the invoice, and keep the cause for the stack trace
class InvoiceLoadError extends Error {}

try {
  return toInvoice(await invoiceStore.load(id));
} catch (err) {
  throw new InvoiceLoadError(`Could not load invoice ${id}`, { cause: err });
}
```

## When not to apply

- CC-4: abbreviations that are the domain's own words (`id`, `url`, `vat`, `sku`) and formulas whose source uses single letters stay short.
- CC-8: a constructor of a record or value object may take more named fields; keyword-only parameters in Python keep the call readable.
- CC-9: a boolean that is data, passed straight through from a form or a row (`setNewsletterOptIn(form.optIn)`), is a value, not a mode switch.
- CC-11: `pop`, an iterator's `next()`, an atomic "insert and return the new id" and a get-or-create such as `getOrCreateCart` stay combined, because splitting them adds a race or an extra round trip.
- CC-12: a public library API needs doc comments that state its contract, even where the names are clear.
- CC-15: a language that needs a definition before its use, or a project with another ordering convention, wins.
- CC-17: a validation that collects several field errors for a user returns them as data; an exception would stop at the first one.
- CC-19: the outermost loop of a worker or thread may log a failed job and continue with the next one. Say so in a comment.
- CC-21: an optional setting with a documented default may fall back to it. Fail only when the value is required, or present but invalid.
- CC-24: a literal used once and named by its parameter (`retry(attempts=3)`) and test data stay inline.

## Sources

- [Clean Code, first edition, sample pages with the table of contents](https://ptgmedia.pearsoncmg.com/images/9780132350884/samplepages/9780132350884.pdf), Robert C. Martin, Pearson. Table of contents only (headings); each listed rule restates a heading or a smell that a heading names. Supports CC-1, CC-2, CC-3, CC-5, CC-6, CC-13, CC-17, CC-18, CC-22, CC-24, CC-25.
- [Clean Code, second edition, sample chapter "First Principles"](https://ptgmedia.pearsoncmg.com/images/9780135398579/samplepages/9780135398579_Sample.pdf), Robert C. Martin, Pearson. Supports CC-2, CC-6, CC-15.
- *Clean Code*, Robert C. Martin: chapter 3, "Function Arguments", "Have No Side Effects" and "Output Arguments"; chapter 5, "Vertical Distance" (book, not verified online). Supports CC-8, CC-10, CC-16.
- [FunctionLength](https://martinfowler.com/bliki/FunctionLength.html), Martin Fowler. Supports CC-6, CC-13.
- [CommandQuerySeparation](https://martinfowler.com/bliki/CommandQuerySeparation.html), Martin Fowler. Supports CC-11.
- [FlagArgument](https://martinfowler.com/bliki/FlagArgument.html), Martin Fowler. Supports CC-9.
- Refactoring catalog, Martin Fowler: [Replace Nested Conditional with Guard Clauses](https://refactoring.com/catalog/replaceNestedConditionalWithGuardClauses.html) supports CC-7; [Introduce Parameter Object](https://refactoring.com/catalog/introduceParameterObject.html) supports CC-8; [Separate Query from Modifier](https://refactoring.com/catalog/separateQueryFromModifier.html) supports CC-11; [Replace Error Code with Exception](https://refactoring.com/catalog/replaceErrorCodeWithException.html) supports CC-17; [Introduce Special Case](https://refactoring.com/catalog/introduceSpecialCase.html) supports CC-18; [Replace Magic Literal](https://refactoring.com/catalog/replaceMagicLiteral.html) supports CC-24; [Remove Dead Code](https://refactoring.com/catalog/removeDeadCode.html) supports CC-25.
- [What to look for in a code review](https://google.github.io/eng-practices/review/reviewer/looking-for.html), Google. Supports CC-1, CC-12, CC-13, CC-14.
- [Google Python Style Guide](https://google.github.io/styleguide/pyguide.html), Google. Supports CC-4, CC-12, CC-14, CC-20.
- [Google TypeScript Style Guide](https://google.github.io/styleguide/tsguide.html), Google. Supports CC-1, CC-4, CC-12, CC-19, CC-25.
- [PEP 20, The Zen of Python](https://peps.python.org/pep-0020/), Tim Peters. Supports CC-19.
- [Fail Fast](https://martinfowler.com/ieeeSoftware/failFast.pdf), Jim Shore, IEEE Software. Supports CC-20, CC-21, CC-22.
- [Errors and Exceptions: exception chaining](https://docs.python.org/3/tutorial/errors.html), Python documentation. Supports CC-23.
- [Error: cause](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Error/cause), MDN. Supports CC-23.
