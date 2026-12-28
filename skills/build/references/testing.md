# Testing

Framework-independent testing practice: the TDD cycle, choosing cases, the shape of a test, test doubles, determinism and the anti-patterns. The APIs of Jest, Vitest, pytest, React Testing Library and Angular TestBed are in the stack files under `stacks/`.

## Rules

### Test first

- **TEST-1** Write the test before the production code, run it, and see it fail the way you predicted, at its assertion or, for a crash, with the predicted runtime error; a test never seen failing may be unable to fail. When a test passes at once, make the code wrong for a moment to see it fail.
- **TEST-2** Write the least code that makes the new test and all earlier tests pass; refactor only while everything is green, and add no behavior during a refactor. Make it run, then make it right.
- **TEST-3** Start each behavior from a written test list, and turn one item at a time into a test. Add cases to the list as you find them instead of writing all the tests up front.

### Choosing cases

- **TEST-4** Enumerate the cases of each behavior: happy path, boundaries, empty and null input, invalid input, each error path, each state transition (forbidden ones included), and concurrent calls when state is shared.
- **TEST-5** Test both sides of every boundary: the limit and its neighbours (49.99, 50.00 and 50.01 for a threshold of 50). Developers are more likely to make errors at boundary values, and a mid-range value misses a misplaced boundary.
- **TEST-6** For every fixed bug, first write a test that reproduces it and fails, then fix the code, and keep the test. When a broad test found the bug, reproduce it at the lowest level that shows it.
- **TEST-23** Write a test only when a mistake in your code can make it fail. Leave out code that only forwards a call, what the framework or a library does, a constant's value, and exact wording: such a test fails only when somebody changes the code on purpose. Test the behavior that depends on the constant, and an error's type and the values it names, not its sentence.

### Shape of a test

- **TEST-7** Structure each test as arrange, act, assert (given, when, then), with a single act in a unit test. Keep the three parts visibly separate so a reader sees which line is the behavior under test.
- **TEST-8** Test one behavior per test: when a test runs several scenarios in sequence, split it. A failure then names the broken behavior.
- **TEST-9** Name a test for its scenario and expected outcome: `rejects_withdrawal_above_balance`, not `test_withdraw`. The list of test names should read as the unit's specification.
- **TEST-10** Keep logic out of tests: no loops, conditionals or computed expected values; write literal inputs and outputs. For many cases, use a table of literal rows (a parameterized test).
- **TEST-11** Assert the specific outcome: the exact value, the exact error type and the value its message has to name, not only "truthy", "not null" or "did not throw". A failing test should make its cause obvious.

### Scope and test doubles

- **TEST-12** Use unit tests for logic inside one unit (in process, no I/O, fast) and integration tests for the contract with a real database, file system, queue or HTTP service. Most tests should be unit tests.
- **TEST-13** Test through the public interface: call what callers call, and assert on results and visible state. Do not test private methods or pin internal calls; a refactor that keeps behavior must not break a test.
- **TEST-14** Use the real dependency when it is fast, deterministic and simple to build; otherwise a fake; stub or mock only when neither fits. More than one or two mocks in one test signals over-mocking.
- **TEST-15** Pick the double the test needs: dummy fills a parameter, stub returns canned answers, spy records calls, mock checks expected calls, fake is a light working implementation.
- **TEST-16** Do not mock a type you do not own: use the real implementation or the vendor's fake. When neither works, wrap the type in an adapter you own, double the adapter, and test the adapter against the real service.
- **TEST-24** Give a double every field of the real data, not only the ones this test reads: code that starts to read another field then meets a real value, not `undefined`. A helper that fills in the defaults keeps this short.

### Determinism and independence

- **TEST-17** Control time, randomness and the network: pass the time or a clock in, or fake the global clock with the test framework (see the stack files); seed random sources and double remote calls. A unit test that reads the system clock or calls a real network is not deterministic.
- **TEST-18** Wait for a condition, never for a fixed time: await the result, or poll with a timeout. A bare sleep is either too short, which makes the test flaky, or too long, which makes it slow.
- **TEST-19** Keep tests independent: each test creates the data it needs and leaves no shared state behind. The suite must pass in any order and in parallel.

### Test integrity

- **TEST-20** Never weaken a test to make it pass: do not delete assertions, loosen expected values, copy the actual output into the expectation, or skip the test. Fix the code, or change the test openly when the requirement changed.
- **TEST-21** Do not assert what you told a double to do: a test whose assertions only echo a stub's canned value tests the double, not the unit. Verify calls only for a side effect that leaves no state to assert, or when the interaction itself is the requirement (see the TEST-13 exception).
- **TEST-22** Use coverage to find untested code, not as a target: add tests for the behavior that matters there. A test that runs code without a meaningful assertion raises coverage and proves nothing.

## Examples

### TEST-5 Both sides of a boundary

```python
# Bad: one mid-range value; an off-by-one at the threshold still passes
def test_free_shipping():
    assert shipping_fee(subtotal=Decimal("120.00")) == Decimal("0")

# Good: the limit and both neighbours
def test_charges_shipping_just_below_threshold():
    assert shipping_fee(subtotal=Decimal("49.99")) == Decimal("4.95")

def test_ships_free_at_threshold():
    assert shipping_fee(subtotal=Decimal("50.00")) == Decimal("0")

def test_ships_free_just_above_threshold():
    assert shipping_fee(subtotal=Decimal("50.01")) == Decimal("0")
```

### TEST-8 One behavior per test

```python
# Bad: three scenarios in one test, named after the method
def test_withdraw():
    account = Account(balance=Decimal("100"))
    assert account.withdraw(Decimal("30")).ok
    assert not account.withdraw(Decimal("80")).ok
    account.overdraft_limit = Decimal("20")
    assert account.withdraw(Decimal("80")).ok

# Good: one behavior each, arranged, acted and asserted
def test_withdrawal_within_balance_reduces_balance():
    account = Account(balance=Decimal("100"))

    result = account.withdraw(Decimal("30"))

    assert result.ok
    assert account.balance == Decimal("70")

def test_withdrawal_above_balance_is_rejected():
    account = Account(balance=Decimal("100"))

    result = account.withdraw(Decimal("130"))

    assert result.error == "insufficient_funds"
```

### TEST-10 Literal expectations

```ts
// Bad: the test recomputes the answer the way the code does
it("applies the discount", () => {
  const items = [{ priceCents: 2000, qty: 2 }, { priceCents: 1500, qty: 1 }];
  let expected = 0;
  for (const item of items) expected += item.priceCents * item.qty;
  expected = expected * 0.9;
  expect(orderTotalCents(items, "SAVE10")).toBe(expected);
});

// Good: literal input, literal output
it("takes 10% off the total with code SAVE10", () => {
  const items = [{ priceCents: 2000, qty: 2 }, { priceCents: 1500, qty: 1 }];

  expect(orderTotalCents(items, "SAVE10")).toBe(4950);
});
```

### TEST-13 Through the public interface

```ts
// Bad: reaches a private helper and pins how often it runs
it("calculates tax", () => {
  const invoice = new Invoice([{ netCents: 10000, taxRate: 0.2 }]);
  const computeTax = vi.spyOn(invoice as any, "computeTax");
  invoice.totalCents();
  expect(computeTax).toHaveBeenCalledTimes(1);
});

// Good: asserts what a caller of Invoice can see
it("adds 20% tax to the net amount", () => {
  const invoice = new Invoice([{ netCents: 10000, taxRate: 0.2 }]);

  expect(invoice.totalCents()).toBe(12000);
});
```

### TEST-16 Mock only types you own

```python
# Bad: patches the vendor SDK; the mock drifts from the real API
def test_checkout_charges_card():
    with patch("vendor_pay.Client.create_charge", return_value={"charge_id": "ch_1"}):
        receipt = checkout(cart_with_total("25.00"), card_token="tok_test")
    assert receipt.payment_ref == "ch_1"

# Good: no vendor fake exists, so fake the gateway you own; the adapter has its own integration test
class FakePaymentGateway:
    def __init__(self) -> None:
        self.charged: list[Money] = []

    def charge(self, amount: Money, card_token: str) -> PaymentRef:
        self.charged.append(amount)
        return PaymentRef("pay_1")

def test_checkout_charges_the_cart_total():
    payments = FakePaymentGateway()

    checkout(cart_with_total("25.00"), card_token="tok_test", payments=payments)

    assert payments.charged == [Money(Decimal("25.00"), "EUR")]
```

### TEST-17 Time as an input

```ts
// Bad: passes today, fails once the real date passes 31 March 2027
function isExpired(subscription: Subscription): boolean {
  return subscription.endsAt < new Date();
}
it("keeps an active subscription", () => {
  expect(isExpired({ endsAt: new Date("2027-03-31") })).toBe(false);
});

// Good: the caller passes the time; the test fixes it
function isExpired(subscription: Subscription, now: Date): boolean {
  return subscription.endsAt < now;
}
it("keeps a subscription active before its end date", () => {
  const now = new Date("2027-03-30T12:00:00Z");

  expect(isExpired({ endsAt: new Date("2027-03-31") }, now)).toBe(false);
});
```

### TEST-21 Asserting on the double

```ts
// Bad: echoes the stub's canned value and verifies a read with no side effect
it("loads the order", async () => {
  const repo = { findById: vi.fn().mockResolvedValue({ id: "o1", status: "paid" }) };
  const service = new RefundService(repo);

  const order = await service.loadOrder("o1");

  expect(order).toEqual({ id: "o1", status: "paid" });
  expect(repo.findById).toHaveBeenCalledWith("o1");
});

// Good: a fake holds the data, and anOrder fills in the other fields; the test checks the unit's own decision
it("refuses to refund an order that is not paid", async () => {
  const orders = new InMemoryOrderRepository([anOrder({ id: "o1", status: "pending" })]);
  const service = new RefundService(orders);

  await expect(service.refund("o1")).rejects.toThrow(OrderNotPaidError);
});
```

## When not to apply

- TEST-1: a throwaway spike, or a change with no behavior (configuration, wiring): no test first. When spike code becomes real code, rewrite it test first.
- TEST-5: the input has no order or range (an enum, a free-text name): test one value per group of inputs that behave alike instead.
- TEST-7: a test that checks each step of a multistep process, most often an integration or end-to-end test, may alternate act and assert steps.
- TEST-8: several assertions about one outcome, such as the status and the body of the same response, are one behavior: keep them in one test.
- TEST-10: a helper that builds test data keeps tests short: keep it, and give a nontrivial helper its own tests.
- TEST-12: the logic lives mostly in SQL or framework configuration: an integration test against the real database is the useful test, and a unit test with a mocked query proves nothing.
- TEST-13: the requirement is the implementation detail itself, for example "reads from the cache, not the database": assert that interaction, and name the requirement in the test.
- TEST-14: the real dependency is fast and deterministic but cannot produce the error path under test: stub that one failure.
- TEST-14: a module mock of a wrapper you own is fine when the test asserts the unit's result, not the calls.
- TEST-16: a thin script that calls one SDK method: fake the network (see `stacks/js-testing.md`) or mock that one call; do not add a wrapper only for the test.
- TEST-17: the integration test of the clock adapter itself reads the real clock.
- TEST-22: generated code, or glue code that integration tests already exercise: do not add unit tests only to raise the number.
- TEST-22: a CI floor set at the current coverage, to catch untested new code (see `stacks/js-testing.md`), is a guard, not a target: keep it, and never meet it with tests that assert nothing.
- TEST-23: the spec or a contract fixes the wording or the value, such as a legal sentence, an API error code or an exported default: assert it exactly.
- TEST-23: an adapter around an external service keeps its integration test (TEST-16), also when it only forwards calls: swapped arguments show nowhere else.
- TEST-24: the type itself makes the fields optional: leave out what the real source leaves out.

## Sources

- [Canon TDD](https://newsletter.kentbeck.com/p/canon-tdd), Kent Beck: the test list, one test at a time, and the mistakes of deleting assertions and copying actual values into expected ones. Supports TEST-1, TEST-2, TEST-3, TEST-4, TEST-20.
- [Test Desiderata](https://testdesiderata.com/), Kent Beck: isolated, deterministic, behavioral, structure-insensitive, specific. Supports TEST-1, TEST-11, TEST-13, TEST-17, TEST-19.
- [TestDrivenDevelopment](https://martinfowler.com/bliki/TestDrivenDevelopment.html), Martin Fowler. Supports TEST-1, TEST-2.
- [Test-Driven Development](https://www.jamesshore.com/v2/books/aoad2/test-driven_development), James Shore, *The Art of Agile Development*, second edition, excerpt: predict how the new test will fail, and treat a different failure as a loss of control. Supports TEST-1.
- [TestDouble](https://martinfowler.com/bliki/TestDouble.html), Martin Fowler, giving Gerard Meszaros' vocabulary from *xUnit Test Patterns*. Supports TEST-15.
- [Mocks Aren't Stubs](https://martinfowler.com/articles/mocksArentStubs.html), Martin Fowler: state versus behavior verification, and mockist tests coupled to the implementation. Supports TEST-15, TEST-21.
- [TestPyramid](https://martinfowler.com/bliki/TestPyramid.html), Martin Fowler ("replicate the bug with a unit test"). Supports TEST-6.
- [UnitTest](https://martinfowler.com/bliki/UnitTest.html), Martin Fowler: doubles for awkward collaborators. Supports TEST-14.
- [GivenWhenThen](https://martinfowler.com/bliki/GivenWhenThen.html), Martin Fowler, relating it to arrange, act, assert and the four-phase test. Supports TEST-7.
- [Eradicating Non-Determinism in Tests](https://martinfowler.com/articles/nonDeterminism.html), Martin Fowler: isolation, no bare sleeps, wrapped clock, doubles and contract tests for remote services. Supports TEST-16, TEST-17, TEST-18, TEST-19.
- [TestCoverage](https://martinfowler.com/bliki/TestCoverage.html), Martin Fowler. Supports TEST-22.
- [SelfTestingCode](https://martinfowler.com/bliki/SelfTestingCode.html), Martin Fowler ("first write a test that exposes the bug"). Supports TEST-6.
- [How SQLite Is Tested](https://www.sqlite.org/testing.html), SQLite, section on regression testing. Supports TEST-6.
- [Test Behavior, Not Implementation](https://testing.googleblog.com/2013/08/testing-on-toilet-test-behavior-not.html), Andrew Trenk, Google Testing Blog. Supports TEST-13.
- [Don't Put Logic in Tests](https://testing.googleblog.com/2014/07/testing-on-toilet-dont-put-logic-in.html), Erik Kuefler, Google Testing Blog. Supports TEST-10.
- [Writing Descriptive Test Names](https://testing.googleblog.com/2014/10/testing-on-toilet-writing-descriptive.html), Andrew Trenk, Google Testing Blog. Supports TEST-8, TEST-9.
- [Keep Tests Focused](https://testing.googleblog.com/2018/06/testing-on-toilet-keep-tests-focused.html), Ben Yu, Google Testing Blog. Supports TEST-8.
- [Don't Overuse Mocks](https://testing.googleblog.com/2013/05/testing-on-toilet-dont-overuse-mocks.html), Andrew Trenk, Google Testing Blog. Supports TEST-14, TEST-21.
- [Don't Mock Types You Don't Own](https://testing.googleblog.com/2020/07/testing-on-toilet-dont-mock-types-you.html), Stefan Kennedy and Andrew Trenk, Google Testing Blog: the real implementation first, then a fake ideally from the library owner, a wrapper only when neither exists. Supports TEST-16.
- [Change-Detector Tests Considered Harmful](https://testing.googleblog.com/2015/01/testing-on-toilet-change-detector-tests.html), Alex Eagle, Google Testing Blog: a test that only mirrors the code fails on every intended change and finds no bug. Supports TEST-23.
- [Testing Overview](https://abseil.io/resources/swe-book/html/ch11.html), Adam Bender, *Software Engineering at Google*: test scope, order independence, polling instead of sleep, coverage as a signal. Supports TEST-12, TEST-18, TEST-19, TEST-22.
- [Unit Testing](https://abseil.io/resources/swe-book/html/ch12.html), Erik Kuefler, *Software Engineering at Google*: most unit tests need one "when" and one "then"; a multistep process may alternate them. Supports TEST-4, TEST-7, TEST-8, TEST-9, TEST-10, TEST-11, TEST-13.
- [Test Doubles](https://abseil.io/resources/swe-book/html/ch13.html), Andrew Trenk and Dillon Bly, *Software Engineering at Google*: prefer realism, fakes over mocks, interaction tests for state-changing calls only, and the fidelity of a double. Supports TEST-14, TEST-15, TEST-21, TEST-24.
- [Certified Tester Foundation Level Syllabus v4.0.1](https://www.istqb.org/wp-content/uploads/2024/11/ISTQB_CTFL_Syllabus_v4.0.1.pdf), ISTQB, section 4.2.2: 3-value boundary value analysis tests each boundary and both neighbours, developers are more likely to make errors at boundary values, and the technique needs ordered partitions. Supports TEST-5.
