# NestJS

Backend rules for NestJS: modules, dependency injection, the request pipeline, configuration and tests. Checked against the NestJS documentation at docs.nestjs.com (current release line, `@nestjs/core` 12.7 on npm), 2026-12-18. TypeScript language rules live in `typescript.md`. HTTP contract rules live in `rest-api.md`. Jest and Vitest usage lives in `js-testing.md`.

## Rules

### Modules

- **NEST-1** Give each feature its own module that declares its controllers and providers, and import it into the root module. Check: a feature's classes are not listed in `AppModule`.
- **NEST-2** Export from a module only the providers that other modules inject. Keep repositories and helpers private. An export is the module's public API, and a smaller API is cheaper to change.
- **NEST-3** Do not mark a module `@Global()` unless it is core infrastructure used everywhere, such as configuration. Other modules list their dependencies in `imports`, so the dependency graph stays readable.
- **NEST-4** Treat `forwardRef()` as a warning sign, not a fix. Break the cycle: move the shared logic into a third provider or module, or fetch one side lazily with `ModuleRef`. Do not use barrel files for module and provider classes.

### Providers and injection

- **NEST-5** Inject dependencies through the constructor as `private readonly` parameters. Never call `new` on a provider, or read one from a static or a module-level variable.
- **NEST-6** Inject a non-class dependency (a client, an interface, a setting) through a custom provider with a token constant, and `@Inject(TOKEN)`. Bind an abstraction with `useClass`, build a value with `useFactory` and `inject`. Export the token for other modules.
- **NEST-7** Keep providers in the default singleton scope. Use `Scope.REQUEST` or `Scope.TRANSIENT` only when state must differ per request or per consumer. Request scope spreads to every consumer up the chain and costs an instance per request.
- **NEST-8** Do async setup (open a connection, load a file) in an `async` `useFactory` provider. Nest waits for it before it builds the classes that inject it. Do not start async work in a constructor.
- **NEST-9** Release resources in `onModuleDestroy` or `onApplicationShutdown`, and call `app.enableShutdownHooks()` in `main.ts`. Hooks do not run for request-scoped classes, so such a class must not own a connection.
- **NEST-10** Expose the database client or repository as an injectable provider that a feature module imports. A controller never imports the client, and a test can override the provider. For the repository pattern itself, see `design-patterns.md`.

### Controllers and validation

- **NEST-11** Make each controller method call one provider method and return its result. A method with branching business rules or a database client call belongs in a provider. For the layering principle, see `clean-architecture.md`.
- **NEST-12** Type a request body as a DTO class, not an interface or inline type. Interfaces are erased at compile time, so Nest has no runtime type to validate. Put validation decorators on the class fields.
- **NEST-13** Register a global `ValidationPipe` with `whitelist: true`, `forbidNonWhitelisted: true` and `transform: true`. Unknown fields are rejected, and bodies and primitive params arrive as typed instances. `forbidNonWhitelisted` needs `whitelist`.
- **NEST-14** Register global pipes, guards, interceptors and filters with the `APP_PIPE`, `APP_GUARD`, `APP_INTERCEPTOR` and `APP_FILTER` tokens in a module. `app.useGlobal*()` runs outside any module, so it cannot inject. `main.ts` bootstrap code is not run by `Test.createTestingModule`, so a pipe set there is missing in end-to-end tests.

### Request pipeline

- **NEST-15** Give each pipeline part one job. Guard: allow or deny a request (authorization). Pipe: validate or convert one argument. Interceptor: wrap the handler (logging, mapping, caching, timeout). Filter: turn an exception into a response.
- **NEST-16** Do not read a validated or transformed DTO in a guard or in the "before" part of an interceptor. The order is middleware, guards, interceptors, pipes, handler, interceptors, filters. Filters run only for a thrown exception and resolve route first, then controller, then global; the others resolve global first. A guard sees the raw request.
- **NEST-17** Signal failure by throwing, from the service or the controller: an `HttpException` subclass such as `NotFoundException`, or a domain error that an exception filter maps to a status. Do not write the error response by hand. A filter only sees uncaught exceptions.

### Configuration

- **NEST-18** Load and validate configuration at startup with `ConfigModule.forRoot({ isGlobal: true, validationSchema })` or a `validate` function. A missing or malformed variable then stops bootstrap instead of failing on first use.
- **NEST-19** Read settings through an injected `ConfigService` (`getOrThrow` for required values) or a `registerAs` namespace with `ConfigType`. Do not read `process.env` outside the config module and `main.ts`.

### Testing

- **NEST-20** Unit test a provider with `Test.createTestingModule({ providers: [...] })`, and replace its collaborators with `.overrideProvider(TOKEN).useValue(fake)` or with `useMocker`. A unit test does not open a database or HTTP port.
- **NEST-21** Test the HTTP contract end to end: `createNestApplication()`, then `await app.init()`, then `supertest` against `app.getHttpServer()`, and `await app.close()` in `afterAll`. For what to fake, see `testing.md`.

## Examples

### NEST-6 Token for an external client

```ts
// Bad: concrete client created inside the service
@Injectable()
export class InvoiceService {
  private readonly mailer = new SmtpMailer(process.env.SMTP_URL!);
}

// Good: token, factory, injected through the constructor
export const MAILER = Symbol("MAILER");

@Module({
  providers: [
    {
      provide: MAILER,
      useFactory: (config: ConfigService) =>
        new SmtpMailer(config.getOrThrow<string>("SMTP_URL")),
      inject: [ConfigService],
    },
    InvoiceService,
  ],
})
export class InvoiceModule {}

@Injectable()
export class InvoiceService {
  constructor(@Inject(MAILER) private readonly mailer: Mailer) {}
}
```

### NEST-8 Async provider

```ts
// Bad: the connection may not exist when the first request arrives
@Injectable()
export class AuditLog {
  private connection!: Connection;
  constructor() {
    void createConnection(options).then((c) => (this.connection = c));
  }
}

// Good: Nest waits for the factory
export const AUDIT_CONNECTION = "AUDIT_CONNECTION";
export const auditConnectionProvider = {
  provide: AUDIT_CONNECTION,
  useFactory: async () => createConnection(options),
};
```

### NEST-11 Thin controller

```ts
// Bad: rules and persistence in the controller
@Post()
async create(@Body() dto: CreateOrderDto) {
  if (dto.items.length === 0) throw new BadRequestException("empty order");
  const total = dto.items.reduce((sum, i) => sum + i.price * i.qty, 0);
  return this.db.order.create({ data: { ...dto, total } });
}

// Good
@Post()
create(@Body() dto: CreateOrderDto) {
  return this.orders.place(dto);
}
```

### NEST-13 DTO class and validation pipe

```ts
// create-user.dto.ts
import { IsEmail, IsNotEmpty } from "class-validator";

export class CreateUserDto {
  @IsEmail()
  email!: string;

  @IsNotEmpty()
  password!: string;
}

// Bad: bare pipe passes unknown fields such as isAdmin
{ provide: APP_PIPE, useValue: new ValidationPipe() }

// Good
{
  provide: APP_PIPE,
  useValue: new ValidationPipe({
    whitelist: true,
    forbidNonWhitelisted: true,
    transform: true,
  }),
}
```

### NEST-14 Global pipe that tests also get

```ts
// Bad: set in main.ts only, e2e tests and DI-needing pipes miss it
app.useGlobalPipes(new ValidationPipe({ whitelist: true }));

// Good: part of the module graph
@Module({
  providers: [{ provide: APP_PIPE, useClass: ValidationPipe }],
})
export class AppModule {}
```

### NEST-18 Validated configuration

```ts
// Bad: NaN when PORT is unset
const port = Number(process.env.PORT);

// Good: bootstrap fails on a bad value
ConfigModule.forRoot({
  isGlobal: true,
  validate: (raw: Record<string, unknown>) => parseEnvironment(raw), // throws on error
});
```

### NEST-21 End-to-end test

```ts
describe("Orders", () => {
  let app: INestApplication;

  beforeAll(async () => {
    // OrdersModule provides the validating pipe through APP_PIPE
    const moduleRef = await Test.createTestingModule({ imports: [OrdersModule] })
      .overrideProvider(PaymentGateway)
      .useValue({ charge: async () => ({ ok: true }) })
      .compile();
    app = moduleRef.createNestApplication();
    await app.init();
  });

  it("rejects an empty order", () =>
    request(app.getHttpServer()).post("/orders").send({ items: [] }).expect(400));

  afterAll(() => app.close());
});
```

## When not to apply

- NEST-1: a tiny service with two classes may stay in one module. Split when a second feature or an export appears.
- NEST-4: some real cycles stay (two modules that need each other at the model level). Use `forwardRef()` on both sides, keep constructors free of use, and plan the refactor.
- NEST-6: a single concrete class that never has a second implementation or a fake needs no token. Inject the class itself.
- NEST-7: per-request data (tenant, authenticated user) can need request scope. Prefer passing the value as an argument first. Accept the cost when that is not possible.
- NEST-10: a script or a single-query service may inject the client directly. Add a repository provider when a second consumer or a test fake appears.
- NEST-14: a stateless global pipe with no dependencies may use `useGlobalPipes` in `main.ts`, if tests build the app through the same setup function.
- NEST-21: when a rule is fully covered by a unit test on a provider, skip an e2e case for it. Keep e2e for routing, validation and status codes.

## Sources

- [Modules](https://docs.nestjs.com/modules), NestJS. Supports NEST-1, NEST-2, NEST-3.
- [Circular dependency](https://docs.nestjs.com/fundamentals/circular-dependency), NestJS. Supports NEST-4.
- [Custom providers](https://docs.nestjs.com/fundamentals/custom-providers), NestJS. Supports NEST-5, NEST-6.
- [Injection scopes](https://docs.nestjs.com/fundamentals/injection-scopes), NestJS. Supports NEST-7.
- [Asynchronous providers](https://docs.nestjs.com/fundamentals/async-providers), NestJS. Supports NEST-8.
- [Lifecycle events](https://docs.nestjs.com/fundamentals/lifecycle-events), NestJS. Supports NEST-9.
- [Database](https://docs.nestjs.com/techniques/database), NestJS. Supports NEST-10.
- [Prisma recipe](https://docs.nestjs.com/recipes/prisma), NestJS. Supports NEST-9, NEST-10.
- [Controllers](https://docs.nestjs.com/controllers), NestJS. Supports NEST-11, NEST-12.
- [Validation](https://docs.nestjs.com/techniques/validation), NestJS. Supports NEST-12, NEST-13.
- [Pipes](https://docs.nestjs.com/pipes), NestJS. Supports NEST-13, NEST-14, NEST-15.
- [Guards](https://docs.nestjs.com/guards), NestJS. Supports NEST-14, NEST-15.
- [Interceptors](https://docs.nestjs.com/interceptors), NestJS. Supports NEST-14, NEST-15.
- [Exception filters](https://docs.nestjs.com/exception-filters), NestJS. Supports NEST-14, NEST-15, NEST-17.
- [Request lifecycle](https://docs.nestjs.com/faq/request-lifecycle), NestJS. Supports NEST-16, NEST-17.
- [Configuration](https://docs.nestjs.com/techniques/configuration), NestJS. Supports NEST-18, NEST-19.
- [Testing](https://docs.nestjs.com/fundamentals/testing), NestJS. Supports NEST-20, NEST-21.
