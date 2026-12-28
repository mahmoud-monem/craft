# JavaScript Testing with Jest and Vitest

Jest and Vitest practice for unit and integration tests, with the differences between the two where they matter. Checked against Jest 30.5 and Vitest 5.1 documentation, 2026-12-18. Framework-independent test principles are in `testing.md`; React Testing Library queries are in `react.md`; Angular `TestBed` is in `angular.md`; the NestJS testing module is in `nestjs.md`.

## Rules

### Module mocks and the network

- **JST-1** Replace your own module (a wrapper around an SDK or HTTP client) with `jest.mock('./mailer')` or `vi.mock('./mailer')` in tests of the code that uses it. Which boundary to double is a design question: see `testing.md`.
- **JST-2** Fake the network at the HTTP level with MSW (`setupServer` from `msw/node`, handlers from `http`) in tests of the wrapper itself, and of code that has no wrapper of your own, when it calls `fetch` or an HTTP client. The real client code then runs. In tests of code that uses a wrapper, mock the wrapper (JST-1).
- **JST-3** Start MSW with `server.listen({ onUnhandledRequest: 'error' })`, call `server.resetHandlers()` in `afterEach` and `server.close()` in `afterAll`. An unmatched request then fails the test and no handler leaks.
- **JST-4** Keep outside variables out of a `jest.mock` or `vi.mock` factory: both calls are hoisted above the imports. Jest skips the check for names that start with `mock`, but the factory must read them lazily (`(...args) => mockSendMail(...args)`) or it throws a `ReferenceError`. In Vitest, create shared values with `vi.hoisted`, and call `vi.mock` at the top level of the file (an error since Vitest 5).
- **JST-5** Make a partial mock by spreading the real module and overriding only what the test needs: `jest.requireActual`, or `importOriginal` in a `vi.mock` factory. A full replacement hides export typos.
- **JST-6** Return explicit exports from a module factory. A Vitest factory must list `default` as a key (`{ default: fn }`). A Jest factory for an ES module with a default export needs `__esModule: true`.
- **JST-7** Stub globals and environment with `vi.stubGlobal` and `vi.stubEnv`, and set `unstubGlobals` and `unstubEnvs` to `true`. In Jest, use `jest.spyOn` on the global and let `restoreMocks` undo it.

### Spies and mock state

- **JST-8** Know the three cleanups. Clear drops call history; reset also drops the implementation; restore also puts back the original of a `spyOn`. In Jest, `mockReset` leaves an empty function returning `undefined`. In Vitest, it returns a `vi.fn(impl)` to `impl`.
- **JST-9** Set the cleanup once in the config, not per file: `restoreMocks: true` in `jest.config` or the Vitest `test` block. Vitest 5 already defaults `clearMocks` to `true`. A hand-written `afterEach` per file gets forgotten.
- **JST-10** Stub async functions with `mockResolvedValue` and `mockRejectedValue`. A bare `mockReturnValue(data)` hands the caller a non-promise and hides a missing `await`.

### Fake timers

- **JST-11** Turn fake timers on in the tests that need them, and call `useRealTimers()` in `afterEach`. In Jest, `restoreAllMocks` does not undo fake timers. A leaked fake clock hangs unrelated tests.
- **JST-12** Use the async variants (`advanceTimersByTimeAsync`, `runAllTimersAsync`) when the code awaits a promise between timers. The sync variants do not let pending promise callbacks run.
- **JST-13** For a polling loop or a recursive timer, advance with `advanceTimersByTime` or `runOnlyPendingTimers`. `runAllTimers` on a timer that schedules itself aborts after the timer limit.
- **JST-14** Fix the date with `jest.setSystemTime` or `vi.setSystemTime` while fake timers are on, or with the `now` option of `useFakeTimers`. Do not stub `Date` by hand. Undo it with `useRealTimers()`. Without fake timers, `vi.setSystemTime` mocks only `Date` and `Temporal.Now`.

### Async tests

- **JST-15** Return or `await` every promise in a test. Await `expect(...).resolves` and `.rejects` too. Without it the test can end before the assertion runs, and Vitest marks it failed.
- **JST-16** Assert errors by their class, with `await expect(call()).rejects.toThrow(NotFoundError)`. When one class covers several errors, or the message has to name a value, match the smallest part of the message that shows it, not the sentence: `rejects.toThrow(/order-7/)`. Use `expect.assertions(n)` only when an assertion sits in a callback or `catch`, where it could be skipped silently.
- **JST-17** Do not use the `done` callback: Vitest does not support it, and Jest fails by timeout when it is missed. Use `async` tests.
- **JST-18** Leave no work running after the test ends. Await or cancel what you start (servers, timers, subscriptions) and close it in `afterEach` or `afterAll`. Vitest also offers `onTestFinished` for cleanup registered inside a test.

### Snapshots

- **JST-19** Use a snapshot only for small, stable output such as a serialized view or an error payload, and prefer `toMatchInlineSnapshot` so the expectation sits in the test. Never snapshot logic results: assert the values.
- **JST-20** Read every snapshot diff in review and find the cause before running `-u`. Replace volatile values (ids, dates) with property matchers or fixed inputs so the snapshot is deterministic.

### Table tests

- **JST-21** Use `test.each` with an array of objects and `$field` placeholders in the title when only the data differs. Do not use it when the body needs a branch per row: write separate tests.

### Hooks, isolation and module state

- **JST-22** Put setup in `beforeEach`, never in the body of `describe`: describe bodies run at collection time, before any test. Use `beforeAll` only for read-only, expensive resources.
- **JST-23** Reset shared state in `beforeEach`, not at module level. A test that passes alone and fails in the full run shares state with another. The principle is in `testing.md`.
- **JST-24** Reset a module that keeps state at import time (a cache, a singleton, a value read from `process.env`) with `resetModules` and a fresh `import()` in the test. In Vitest, `resetModules` does not re-evaluate top-level imports.

### Coverage and environment

- **JST-25** Configure coverage to list source files (`collectCoverageFrom` in Jest, `coverage.include` in Vitest). Vitest counts only files a test imports by default, so an untested file otherwise does not appear in the report.
- **JST-26** Enforce a floor with `coverageThreshold` in Jest or `coverage.thresholds` in Vitest (`lines`, `functions`, `branches`, `statements`; a negative number caps the uncovered count). Set it near the current value.
- **JST-27** Keep the default `node` environment and switch to `jsdom` only for the files that need a DOM, with a docblock (`@jest-environment jsdom` or `@vitest-environment jsdom`). Server code then runs without browser globals, as in production.

## Examples

### JST-3 Fake the network, fail on unknown requests

```ts
// Bad: replaces the HTTP client; the real request code never runs
jest.mock('axios');
(axios.get as jest.Mock).mockResolvedValue({ data: [{ id: 1 }] });

// Good: the real client runs against a fake server
const server = setupServer(
  http.get('https://api.shop.test/orders', () => HttpResponse.json([{ id: 1 }])),
);
beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());
```

### JST-4 Hoisting and outer variables

```ts
// Bad: the factory is hoisted above this line; sendMail is not initialised yet
const sendMail = vi.fn();
vi.mock('./mailer', () => ({ sendMail }));

// Good: vi.hoisted runs before the imports
const { sendMail } = vi.hoisted(() => ({ sendMail: vi.fn() }));
vi.mock('./mailer', () => ({ sendMail }));
// Jest: const mockSendMail = jest.fn();
//       jest.mock('./mailer', () => ({ sendMail: (...args) => mockSendMail(...args) }));
//       (returning mockSendMail itself from the factory throws a ReferenceError)
```

### JST-5 Partial mock

```ts
// Bad: every other export of the module becomes undefined
vi.mock('./pricing', () => ({ roundPrice: vi.fn(() => 10) }));

// Good: keep the real module, replace one export
vi.mock('./pricing', async (importOriginal) => ({
  ...(await importOriginal<typeof import('./pricing')>()),
  fetchTaxRate: vi.fn(() => 0.2),
}));
```

### JST-11 Restore real timers

```ts
// Bad: the fake clock stays on for the tests after this one
test('retries after one second', () => {
  jest.useFakeTimers();
  // ...
});

// Good
beforeEach(() => jest.useFakeTimers());
afterEach(() => jest.useRealTimers());
```

### JST-12 Async timers

```ts
// Bad: the promise callback after the timer has not run yet
jest.advanceTimersByTime(1000);
expect(sendReminder).toHaveBeenCalled();

// Good: lets pending promises settle between timers
await jest.advanceTimersByTimeAsync(1000);
expect(sendReminder).toHaveBeenCalled();
```

### JST-15 Await the assertion

```ts
// Bad: the test ends before the rejection is checked
test('rejects unknown user', () => {
  expect(loadUser('x')).rejects.toThrow(UserNotFoundError);
});

// Good
test('rejects unknown user', async () => {
  await expect(loadUser('x')).rejects.toThrow(UserNotFoundError);
});
```

### JST-21 Table test

```ts
// Good: data differs, body is the same
test.each([
  { plan: 'free', seats: 1, price: 0 },
  { plan: 'team', seats: 5, price: 50 },
  { plan: 'team', seats: 0, price: 0 },
])('prices $plan with $seats seats at $price', ({ plan, seats, price }) => {
  expect(priceFor(plan, seats)).toBe(price);
});
```

## When not to apply

- JST-1: a thin script that calls one SDK method has no boundary of your own. Mock the library call directly instead of adding a wrapper only for the test.
- JST-2: a unit test of a pure mapper needs no server. Pass the response object in. Use MSW when the request code is part of what you test.
- JST-19: snapshot a generated artifact such as a compiler output or a serialized email, where the whole text is the contract. Keep it small and review it.
- JST-24: a stateless module needs no module reset. It only slows the test.
- JST-26: a hard threshold on a legacy area blocks every change. Start from the current value and raise it with the work.

## Sources

- [Mock functions API, Jest 30.5](https://jestjs.io/docs/mock-function-api), Jest. Supports JST-8, JST-10.
- [ES6 class mocks](https://jestjs.io/docs/es6-class-mocks), Jest. Supports JST-4.
- [The Jest object](https://jestjs.io/docs/jest-object), Jest. Supports JST-4, JST-5, JST-6, JST-7, JST-11, JST-12, JST-14, JST-24.
- [Timer mocks](https://jestjs.io/docs/timer-mocks), Jest. Supports JST-11, JST-12, JST-13.
- [Testing asynchronous code](https://jestjs.io/docs/tutorial-async), Jest. Supports JST-15, JST-16, JST-17.
- [Snapshot testing](https://jestjs.io/docs/snapshot-testing), Jest. Supports JST-19, JST-20.
- [Setup and teardown](https://jestjs.io/docs/setup-teardown), Jest. Supports JST-22, JST-23.
- [Configuration](https://jestjs.io/docs/configuration), Jest. Supports JST-9, JST-25, JST-26, JST-27.
- [The Jest API (`test.each`)](https://jestjs.io/docs/api), Jest. Supports JST-21.
- [Mocking guide](https://vitest.dev/guide/mocking), Vitest. Supports JST-4, JST-5, JST-7.
- [Mocking requests](https://vitest.dev/guide/mocking/requests), Vitest. Supports JST-2, JST-3.
- [The `vi` API](https://vitest.dev/api/vi.html), Vitest. Supports JST-4, JST-12, JST-13, JST-14, JST-24.
- [Mock functions API](https://vitest.dev/api/mock.html), Vitest. Supports JST-8, JST-9.
- [Migrating from Jest](https://vitest.dev/guide/migration/jest), Vitest. Supports JST-6, JST-8, JST-17.
- [Migration to Vitest 5](https://vitest.dev/guide/migration), Vitest. Supports JST-4, JST-9.
- [Expect API](https://vitest.dev/api/expect.html), Vitest. Supports JST-15, JST-16.
- [Hooks](https://vitest.dev/api/hooks.html), Vitest. Supports JST-18.
- [Snapshot guide](https://vitest.dev/guide/snapshot.html), Vitest. Supports JST-19, JST-20.
- [Test API](https://vitest.dev/api/test.html), Vitest. Supports JST-21.
- [Coverage config](https://vitest.dev/config/coverage), Vitest. Supports JST-25, JST-26.
- [Environment config](https://vitest.dev/config/environment), Vitest. Supports JST-27.
- [Mock Service Worker documentation](https://mswjs.io/docs/), MSW. Supports JST-2.
- [Stop mocking fetch](https://kentcdodds.com/blog/stop-mocking-fetch), Kent C. Dodds. Supports JST-2.
