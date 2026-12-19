# TypeScript

Language rules shared by all TypeScript work, backend and frontend. Checked against the TypeScript 7.1 TSConfig reference and Handbook, 2026-12-18. Clean-code and SOLID rules live in the principle files. Framework rules live in `nestjs.md`, `react.md`, `nextjs.md` and `angular.md`. Test tooling lives in `js-testing.md`.

## Rules

### Compiler

- **TS-1** Set `"strict": true` explicitly in `tsconfig.json`. It defaults to true since TypeScript 6.0, but an explicit value survives config inheritance and old toolchains. Never switch off one of its members to silence an error.
- **TS-2** Set `noUncheckedIndexedAccess`. Reading `items[i]` or `record[key]` then yields `T | undefined`, so a missing key is handled instead of crashing later.
- **TS-3** Set `exactOptionalPropertyTypes`, `noImplicitOverride` and `noFallthroughCasesInSwitch`. Each one turns a silent mistake (explicit `undefined`, a renamed base method, a missing `break`) into a compile error.

### Types

- **TS-4** Do not write `any`, explicit or implied. Use `unknown` for a value of unknown shape. Check: no `any` in signatures, no `as any`.
- **TS-5** Narrow `unknown` with `typeof`, `instanceof`, `in` or a user-defined guard (`value is User`) before use. Do not cast it.
- **TS-6** Model a value that is one of several shapes as a discriminated union: every member has the same literal-typed property (`kind`, `status`). Do not use one object with many optional fields.
- **TS-7** End every `switch` over a union with a `default` that assigns the value to `never`. Adding a union member then fails to compile at each unhandled `switch`.
- **TS-8** Mark properties that never change `readonly`, and type collections that a function only reads as `readonly T[]` or `ReadonlyArray<T>`. Return a new value instead of mutating a parameter.
- **TS-9** Use `interface` for an object shape, and `type` for unions, tuples and mapped or utility results. The Handbook advises `interface` until a `type` feature is needed. Do not mix both for the same kind of shape in one file.
- **TS-10** Replace `enum` with an `as const` object and a derived union type. It emits no enum helper code, is plain JavaScript, and works with `erasableSyntaxOnly` and Node type stripping.
- **TS-11** Use `satisfies` to check a literal against a type while keeping its narrow inferred type. A type annotation widens the value and loses its literal keys and members.
- **TS-12** Do not write `value as T` or `value!` to make an error go away. Both are removed at compile time and check nothing. Narrow with a guard or a runtime check. If one is truly needed, put the reason in a comment.
- **TS-13** Constrain type parameters with `extends` (`T extends { id: string }`) when the body uses members of `T`. Do not cast inside a generic body. Do not add a type parameter that appears once in the signature.
- **TS-14** Derive a related shape with `Pick`, `Omit`, `Partial`, `Required`, `Readonly`, `Record`, `ReturnType` or `Awaited`. Do not retype fields by hand: a copy drifts when the source changes.

### Errors

- **TS-15** Throw only `Error` or a subclass, and pass the original error as `cause` (CC-23): `new PaymentError("charge failed", { cause: error })`. `cause` needs `target` or `lib` ES2022 or later. A thrown string or object has no stack trace.
- **TS-16** Treat the `catch` variable as `unknown` (`useUnknownInCatchVariables` is part of `strict`). Narrow with `instanceof` before reading `.message`. Rethrow what you cannot handle.
- **TS-17** Return a typed result for an expected failure (not found, validation failed, insufficient funds), as a discriminated union. Reserve `throw` for bugs and for failures the caller cannot act on.

### Async

- **TS-18** Never leave a promise floating. `await` it, return it, or pass it to a handler that catches. An unawaited rejection becomes an unhandled rejection and can end the process. Check: no call to an `async` function as a bare statement.
- **TS-19** Put `await` inside the `try` whose `catch` must handle the failure. An `await` outside it lets the rejection skip that `catch`.
- **TS-20** Run independent calls with `Promise.all`, not sequential `await`s. Use `Promise.allSettled` when every outcome matters and one failure must not discard the others. `all` rejects on the first failure.
- **TS-26** Inside `try`, `catch` or `finally`, write `return await promise`. A bare `return promise` leaves the block before the rejection, so its `catch` and `finally` miss it (convention for the catch effect; MDN calls `return await` almost always preferable).
- **TS-21** Let a long or cancellable operation accept an `AbortSignal` and pass it to `fetch` or the next call. Build limits with `AbortSignal.timeout(ms)` and combine signals with `AbortSignal.any([...])`.

### Modules

- **TS-22** Use ES modules with named exports only. No `export default`, no `export let`. Named exports keep one import form and make a rename visible to every importer.
- **TS-23** Import types with `import type { User }` and enable `verbatimModuleSyntax`. With the flag on, an import without `type` is kept in the output, so the compiler requires `import type` for types.
- **TS-24** Break an import cycle by moving the shared piece into a third module. A cycle can read an export that is not initialised yet: a ReferenceError for `let`, `const` and `class` exports in ES modules, and `undefined` in CommonJS (convention). Do not hide it with a barrel file or a dynamic `import()`.

### Boundaries

- **TS-25** Parse every value that enters from outside (HTTP body, query, environment, file, queue message, `JSON.parse`, `localStorage`) as `unknown` and validate it at runtime at the boundary. Types are erased, so a cast proves nothing. Check the shape in one guard or schema, then trust the parsed type inside the boundary.

## Examples

### TS-7 Exhaustive switch

```ts
type PaymentStatus =
  | { kind: "pending" }
  | { kind: "paid"; paidAt: Date }
  | { kind: "refunded"; reason: string };

// Bad: a new status falls through silently
function label(status: PaymentStatus): string {
  switch (status.kind) {
    case "pending": return "Waiting";
    case "paid": return `Paid ${status.paidAt.toISOString()}`;
  }
  return "Unknown";
}

// Good: a new status fails to compile here
function labelExhaustive(status: PaymentStatus): string {
  switch (status.kind) {
    case "pending": return "Waiting";
    case "paid": return `Paid ${status.paidAt.toISOString()}`;
    case "refunded": return `Refunded: ${status.reason}`;
    default: {
      const unhandled: never = status;
      return unhandled;
    }
  }
}
```

### TS-10 Const object instead of enum

```ts
// Bad
enum OrderState { Draft, Placed, Shipped }

// Good
export const OrderState = {
  Draft: "draft",
  Placed: "placed",
  Shipped: "shipped",
} as const;
export type OrderState = (typeof OrderState)[keyof typeof OrderState];

function canCancel(state: OrderState): boolean {
  return state === OrderState.Draft || state === OrderState.Placed;
}
```

### TS-11 satisfies keeps the literal type

```ts
type Route = { path: string; roles: readonly string[] };

// Bad: the annotation widens, routes.checkout is only Route
const routes: Record<string, Route> = {
  checkout: { path: "/checkout", roles: ["customer"] },
};

// Good: keys are checked and stay known; a typo in a field fails
const checked = {
  checkout: { path: "/checkout", roles: ["customer"] },
  admin: { path: "/admin", roles: ["staff"] },
} satisfies Record<string, Route>;

checked.admin.path; // known key, no undefined
```

### TS-17 Typed result for an expected failure

```ts
type Result<T, E> = { ok: true; value: T } | { ok: false; error: E };

// Bad: caller must know to try/catch a business outcome
async function reserveStock(sku: string, qty: number): Promise<number> {
  throw new Error("insufficient stock");
}

// Good: the failure is part of the signature
async function reserve(
  sku: string,
  qty: number,
): Promise<Result<{ reservationId: string }, "out_of_stock" | "unknown_sku">> {
  // ...
  return { ok: false, error: "out_of_stock" };
}

const result = await reserve("A-100", 2);
if (!result.ok) return handle(result.error);
```

### TS-18 Floating promise

```ts
// Bad: failure is unhandled, the response does not wait for the email
function onOrderPlaced(order: Order): void {
  sendConfirmationEmail(order);
}

// Good
async function onOrderPlaced(order: Order): Promise<void> {
  await sendConfirmationEmail(order);
}
```

### TS-21 Timeout and caller cancellation

```ts
// Bad: no way to stop the request
const response = await fetch(url);

// Good: stops after 5 s or when the caller aborts
async function fetchInvoice(url: string, signal?: AbortSignal): Promise<Response> {
  const limit = AbortSignal.timeout(5_000);
  return fetch(url, { signal: signal ? AbortSignal.any([signal, limit]) : limit });
}
```

### TS-25 Validate at the boundary

```ts
interface CreateUser { email: string; age: number }

// Bad: the cast is erased, a bad body reaches the domain
const body = JSON.parse(raw) as CreateUser;

// Good: the guard is the only place that trusts the shape
function isCreateUser(value: unknown): value is CreateUser {
  return (
    typeof value === "object" && value !== null &&
    "email" in value && typeof value.email === "string" &&
    "age" in value && typeof value.age === "number"
  );
}
const parsed: unknown = JSON.parse(raw);
if (!isCreateUser(parsed)) throw new Error("invalid body");
```

## When not to apply

- TS-4: a third-party type or a generic higher-order helper may need `any` in one signature. Confine it to one line with a comment, and convert to `unknown` at the first use.
- TS-9: when a library or declaration merging needs open extension, use `interface`. Between two equal choices, follow the file's existing style.
- TS-10: a codebase that already uses `enum` throughout keeps it until a planned change. Do not mix both styles in one module.
- TS-17: in a small script or a deep internal helper, a thrown `Error` is simpler. Use results where the caller branches on the outcome.
- TS-20: a call that needs another call's result stays sequential. Keep a rate-limited API sequential or batched.
- TS-23: a project that emits CommonJS cannot enable `verbatimModuleSyntax`, because ES imports are not rewritten to `require` there. A class used for dependency injection or validation through decorator metadata (`emitDecoratorMetadata`) must stay a value import: `import type` erases it and the framework loses the runtime reference. NestJS documents this for DTOs.
- TS-25: data produced and consumed by the same process in the same type needs no parse. Hand-written guards suit small shapes; use a schema library for large ones.

## Sources

- [TSConfig Reference](https://www.typescriptlang.org/tsconfig/), Microsoft. Supports TS-1, TS-2, TS-3, TS-10, TS-16, TS-23.
- [Handbook: Narrowing](https://www.typescriptlang.org/docs/handbook/2/narrowing.html), Microsoft. Supports TS-5, TS-6, TS-7, TS-17.
- [Handbook: Everyday Types](https://www.typescriptlang.org/docs/handbook/2/everyday-types.html), Microsoft. Supports TS-9, TS-12, TS-25 (types are erased; validation itself is convention).
- [Handbook: Enums](https://www.typescriptlang.org/docs/handbook/enums.html), Microsoft. Supports TS-10.
- [TypeScript 4.9 release notes: satisfies](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-4-9.html), Microsoft. Supports TS-11.
- [Handbook: Generics](https://www.typescriptlang.org/docs/handbook/2/generics.html), Microsoft. Supports TS-13.
- [Handbook: Utility Types](https://www.typescriptlang.org/docs/handbook/utility-types.html), Microsoft. Supports TS-14.
- [Google TypeScript Style Guide](https://google.github.io/styleguide/tsguide.html), Google. Supports TS-4, TS-8, TS-12, TS-15, TS-22, TS-23.
- [OWASP Input Validation Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html), OWASP. Supports TS-25.
- [Understanding the module graph](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide/Modules/Module_graph), MDN. Supports TS-24.
- [Error: cause](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Error/cause), MDN. Supports TS-15.
- [await](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Operators/await), MDN. Supports TS-26.
- [Validation](https://docs.nestjs.com/techniques/validation), NestJS. Supports the TS-23 exception for DTO classes.
- [async function](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Statements/async_function), MDN. Supports TS-18, TS-19 (ordinary `try`/`catch` around `await`).
- [Promise.allSettled](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Promise/allSettled), MDN. Supports TS-20.
- [AbortSignal](https://developer.mozilla.org/en-US/docs/Web/API/AbortSignal), MDN. Supports TS-21.
