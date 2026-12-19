# Angular

Rules for modern Angular: standalone components, signals, dependency injection, RxJS, templates, forms, routing, HTTP and tests. Checked against Angular 22 documentation (angular.dev, version 22.3.4 shown on its versions page), 2026-12-18. Where a rule needs a newer feature, it names the version. TypeScript rules are in `typescript.md`. Jest and Vitest mechanics are in `js-testing.md`.

## Rules

### Components

- **NG-1** Write components as standalone and list what the template uses in `imports`. Do not write `standalone: true`, which is the default since Angular 19.
- **NG-2** Mark members that only the template uses as `protected`, and mark `input()`, `model()`, `output()` and query properties as `readonly`. Public members are the class API, so a public field invites outside use.
- **NG-3** Declare inputs with `input()` or `input.required<T>()`, two-way bindings with `model()`, and events with `output()`. Name an output in camelCase, without an `on` prefix and not like a DOM event. Convert values with `booleanAttribute` or `numberAttribute`.
- **NG-4** Split a view into a presentational component when it cannot be tested without a service. The container injects services and owns state. The presentational component has only `input()` and `output()` and injects no data service (convention).
- **NG-23** Keep one concept per file (usually one component, directive or service), and name files with hyphens (`user-profile.ts`) after the main class.

### Signals

- **NG-5** Keep local state in `signal()`, change it with `set` or `update`, and derive other values with `computed()`. Never write an `effect` that sets one signal from another. Use `computed`, or `linkedSignal` when the derived value must be writable.
- **NG-6** Use `effect` only to reach a non-reactive API: logging, a third-party widget, `localStorage`, canvas. Read signals before any `await`, because reads after it are not tracked, and wrap incidental reads in `untracked`.

### Dependency injection

- **NG-7** Get dependencies with `inject()` in a field initializer, not constructor parameters. It infers types and works in functional guards and interceptors.
- **NG-8** Make a new app-wide singleton with `@Service()` (Angular 22). Use `@Injectable({ providedIn: 'root' })` on older versions, or when you need constructor injection, `useClass`, `useValue`, `useFactory` or a non-root scope.
- **NG-9** Inject a value that is not a class (config, a function, a flag) through `new InjectionToken<T>('description', { providedIn: 'root', factory })`. Do not inject by string name.

### RxJS and async data

- **NG-10** Show an observable with the `async` pipe, or with `toSignal(source$, { initialValue })` called once per observable. Do not subscribe in the component only to copy the value into a field. The `async` pipe type is `T | null` before the first emission.
- **NG-11** When you must call `subscribe`, put `takeUntilDestroyed()` before it. Call it in an injection context, or pass a `DestroyRef`. A subscription without it outlives the component. Never call `subscribe` inside another `subscribe`.
- **NG-12** Choose the flattening operator on purpose. Use `switchMap` for the latest request only (search, route-driven load), `concatMap` for in-order work (saves), `exhaustMap` to ignore clicks while busy (submit), `mergeMap` for independent parallel work.

### Change detection and templates

- **NG-13** Set `changeDetection: ChangeDetectionStrategy.OnPush` on every component. It is the default only since Angular 22. Hold state in signals or replace objects with new references, because mutating an input object in place is not detected. New apps are zoneless since Angular 21, so do not add `provideZoneChangeDetection()` without a reason.
- **NG-14** Write `@if`, `@for` and `@switch` in new templates, not `*ngIf` and `*ngFor`. Give `@for` a `track` expression with a unique ID (`track item.id`). Use `$index` only for a list that never changes, and add `@empty` for the empty case.
- **NG-15** Bind classes and styles with `[class.active]` and `[style.width.px]`, not `NgClass` and `NgStyle`. The bindings are simpler and faster.

### Forms, routing and HTTP

- **NG-16** Build reactive forms typed and non-nullable: `inject(NonNullableFormBuilder)` or `fb.nonNullable.group({...})`. Read `form.getRawValue()` to avoid `undefined` fields. Give a control that starts as `null` an explicit type: `new FormControl<string | null>(null)`.
- **NG-17** Lazy-load every route except the landing page with `loadComponent: () => import('./orders/orders-page')` or `loadChildren`. A file with a default export needs no `.then`. The router runs these loaders in an injection context.
- **NG-18** Write guards as functions (`CanActivateFn`, `CanMatchFn`, `CanDeactivateFn`) that call `inject()`. Redirect by returning a `UrlTree` or `RedirectCommand`, not by `false` plus `navigate`. A guard is a UI convenience, so the server must check access too.
- **NG-19** Register `HttpClient` with `provideHttpClient(withInterceptors([...]))` and write interceptors as functions. Change a request only through `req.clone({...})`, because requests are immutable. The order of the array is the order of execution.

### Testing

- **NG-20** Configure `TestBed` with the providers the component needs, create it with `TestBed.createComponent`, set inputs with `fixture.componentRef.setInput(name, value)`, and `await fixture.whenStable()`.
- **NG-21** Drive a component through its test harness: `TestbedHarnessEnvironment.loader(fixture)`, then `await loader.getHarness(Harness)` and the harness methods. A harness hides DOM details and handles async behavior, so a markup change does not break the test.
- **NG-22** Test HTTP with `provideHttpClient(...)` listed before `provideHttpClientTesting()`. Match the call with `expectOne`, answer it with `flush`, and call `HttpTestingController.verify()` in `afterEach`. A flush with `{ status: 500 }` covers the error path.

## Examples

### NG-5 Derive with computed

```ts
// Bad
readonly subtotal = signal(0);
constructor() {
  effect(() => this.subtotal.set(this.lines().reduce((s, l) => s + l.price * l.qty, 0)));
}

// Good
readonly lines = input.required<OrderLine[]>();
protected readonly subtotal = computed(() =>
  this.lines().reduce((sum, l) => sum + l.price * l.qty, 0),
);
```

### NG-12 Flatten with switchMap

```ts
// Bad
this.query.valueChanges.subscribe((q) => {
  this.api.searchProducts(q).subscribe((found) => (this.results = found));
});

// Good: stale requests are cancelled, cleanup is automatic
readonly query = new FormControl('', { nonNullable: true });
protected readonly results = toSignal(
  this.query.valueChanges.pipe(
    debounceTime(300),
    switchMap((q) => this.api.searchProducts(q)),
  ),
  { initialValue: [] as Product[] },
);
```

### NG-14 Track by ID

```html
<!-- Bad -->
<li *ngFor="let invoice of invoices">{{ invoice.number }}</li>

<!-- Good -->
@for (invoice of invoices(); track invoice.id) {
  <li>{{ invoice.number }}</li>
} @empty {
  <li>No invoices yet.</li>
}
```

### NG-16 Typed form

```ts
// Bad: values are string | null, reset() sets null
readonly form = new FormGroup({ email: new FormControl(''), name: new FormControl('') });

// Good
private readonly fb = inject(NonNullableFormBuilder);
readonly form = this.fb.group({ email: [''], name: [''] });
// this.form.getRawValue() -> { email: string; name: string }
```

### NG-18 Functional guard

```ts
// Bad: class guard that navigates by hand
@Injectable({ providedIn: 'root' })
export class AuthGuard implements CanActivate {
  constructor(private auth: AuthService, private router: Router) {}
  canActivate() {
    if (!this.auth.isSignedIn()) { this.router.navigate(['/login']); return false; }
    return true;
  }
}
// Good
export const authGuard: CanActivateFn = () =>
  inject(AuthService).isSignedIn() || inject(Router).createUrlTree(['/login']);
```

### NG-22 HTTP test

```ts
TestBed.configureTestingModule({
  providers: [provideHttpClient(), provideHttpClientTesting()],
});
const http = TestBed.inject(HttpTestingController);

it('maps a 500 to an error state', () => {
  let failed = false;
  TestBed.inject(OrderApi).load('o1').subscribe({ error: () => (failed = true) });
  http.expectOne('/api/orders/o1').flush('boom', { status: 500, statusText: 'Server Error' });
  expect(failed).toBe(true);
});
afterEach(() => http.verify());
```

## When not to apply

- NG-4: a small screen that has one component and no reuse needs no split. Split when a second screen reuses the view, or when the view cannot be tested without a service.
- NG-8: keep `@Injectable` where the docs tell you to: constructor injection, a provider option such as `useFactory`, or a service provided at component or route level.
- NG-10: an observable you need only once in a handler (a save call) is simply subscribed to, with `takeUntilDestroyed` (NG-11), or converted with `firstValueFrom`.
- NG-12: no operator is needed for a call that emits once and is not repeated, such as a one-off `http.get`.
- NG-13: a library component that hosts user components with the eager strategy generally cannot use `OnPush`. Follow the zoneless guide for it.
- NG-14: use `$index` as the `track` key for a static list that never reorders or changes.
- NG-17: do not lazy-load a route the user lands on first, because it only adds a request.
- NG-21: a pure function or a pipe is tested directly, without a fixture or a harness.

## Sources

- [Components](https://angular.dev/guide/components), Angular team. Supports NG-1.
- [Style guide](https://angular.dev/style-guide), Angular team. Supports NG-2, NG-7, NG-15, NG-23.
- [Accepting data with input properties](https://angular.dev/guide/components/inputs), Angular team. Supports NG-3.
- [Custom events with outputs](https://angular.dev/guide/components/outputs), Angular team. Supports NG-3.
- [Signals](https://angular.dev/guide/signals), Angular team. Supports NG-5, NG-6.
- [Dependency injection](https://angular.dev/guide/di), Angular team. Supports NG-7.
- [Creating and using services](https://angular.dev/guide/di/creating-and-using-services), Angular team. Supports NG-8.
- [InjectionToken API](https://angular.dev/api/core/InjectionToken), Angular team. Supports NG-9.
- [RxJS interop](https://angular.dev/ecosystem/rxjs-interop), Angular team. Supports NG-10.
- [AsyncPipe API](https://angular.dev/api/common/AsyncPipe), Angular team. Supports NG-10.
- [takeUntilDestroyed API](https://angular.dev/api/core/rxjs-interop/takeUntilDestroyed), Angular team. Supports NG-11.
- [switchMap source and documentation](https://raw.githubusercontent.com/ReactiveX/rxjs/7.x/src/internal/operators/switchMap.ts), RxJS team. Supports NG-12.
- [mergeMap source and documentation](https://raw.githubusercontent.com/ReactiveX/rxjs/7.x/src/internal/operators/mergeMap.ts), RxJS team. Supports NG-12.
- [concatMap source and documentation](https://raw.githubusercontent.com/ReactiveX/rxjs/7.x/src/internal/operators/concatMap.ts), RxJS team. Supports NG-12.
- [exhaustMap source and documentation](https://raw.githubusercontent.com/ReactiveX/rxjs/7.x/src/internal/operators/exhaustMap.ts), RxJS team. Supports NG-12.
- [Zoneless change detection](https://angular.dev/guide/zoneless), Angular team. Supports NG-13, NG-20.
- [Skipping component subtrees](https://angular.dev/best-practices/skipping-subtrees), Angular team. Supports NG-13.
- [Control flow](https://angular.dev/guide/templates/control-flow), Angular team. Supports NG-14.
- [Typed forms](https://angular.dev/guide/forms/typed-forms), Angular team. Supports NG-16.
- [Lazy loading routes](https://angular.dev/guide/routing/loading-strategies), Angular team. Supports NG-17.
- [Route guards](https://angular.dev/guide/routing/route-guards), Angular team. Supports NG-18.
- [HTTP client setup](https://angular.dev/guide/http/setup), Angular team. Supports NG-19.
- [HTTP interceptors](https://angular.dev/guide/http/interceptors), Angular team. Supports NG-19.
- [Basics of testing components](https://angular.dev/guide/testing/components-basics), Angular team. Supports NG-20.
- [ComponentRef API](https://angular.dev/api/core/ComponentRef), Angular team. Supports NG-20.
- [Using component harnesses](https://angular.dev/guide/testing/using-component-harnesses), Angular team. Supports NG-21.
- [Testing HTTP requests](https://angular.dev/guide/http/testing), Angular team. Supports NG-22.
