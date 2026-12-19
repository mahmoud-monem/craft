# Backend Service Practices

How a backend service handles configuration, input, data, failure, observability, schema change and runtime life. The HTTP contract is in `rest-api.md`. Layers and ports are in `clean-architecture.md`. Framework specifics are in the stack files.

## Rules

### Configuration and secrets

- **BE-1** Read configuration from environment variables once at startup into one typed, immutable config object, and fail fast when a value is missing or invalid. Do not read `process.env` or `os.environ` elsewhere, and do not default a production value.
- **BE-2** Keep secrets out of source, images, config files and logs. Inject them at deploy time from a secrets manager or the platform, and rotate any secret that was exposed. Check: the repository could be published without leaking a credential.

### Input and access

- **BE-3** Validate every external input (body, query, headers, queue messages) at the service boundary, on the server, against an allowlist schema with size limits. Copy only declared fields into your own objects. Reject the rest.
- **BE-4** Pass values to SQL as bound parameters, never by string concatenation or formatting. Map a sort column or table name from user input to a fixed allowlist, because parameters cannot bind identifiers.
- **BE-5** Enforce access rules inside the use case, not only at the route, so jobs, consumers and other entry points get the same checks. Per-object checks on HTTP requests are in `rest-api.md`.

### Transactions

- **BE-6** Run one use case as one unit of work with one transaction, committed or rolled back as a whole. Open it in the application layer, keep it short, and never leave it open across user interaction.
- **BE-7** Make no remote call (HTTP, message publish, email) inside a transaction. It holds locks and a connection for as long as the remote is slow. Call before or after, or insert the message into an outbox table in the same transaction and let a relay send it after commit. The relay delivers at least once, so the consumer must be idempotent.

### Concurrency

- **BE-8** Guard read-modify-write with optimistic locking: a `version` column and `UPDATE ... WHERE id = ? AND version = ?`. Zero rows updated means conflict: reload or return an error. Do not overwrite blindly.
- **BE-9** Enforce uniqueness with a unique index and handle the violation (or use `INSERT ... ON CONFLICT`). A check-then-insert has a race: two requests both pass the check.
- **BE-10** Make message and job handlers idempotent, because delivery is at least once: record the processed message id or write the operation so a repeat changes nothing.
- **BE-25** Give every queue consumer and job a retry limit and a dead-letter destination for messages that keep failing, and alert on it. A poison message must not be retried forever.

### Timeouts and retries

- **BE-11** Set a timeout on every remote call, database statement and lock wait. Set connect and read timeouts separately. A missing timeout is an infinite wait that ties up a thread or connection.
- **BE-12** Retry only idempotent calls (or calls that carry an idempotency key), only on transient errors (timeout, 503, 429, 408), at most 3 attempts per request, with capped exponential backoff and random jitter, at one layer only. Never retry any other 4xx.
- **BE-13** Cap the extra load retries add: a retry budget (retries under about 10% of requests) or a circuit breaker that fails fast with a fallback or 503 when a dependency is down. Bound queues and pools, and shed excess work early.

### Observability

- **BE-14** Write structured logs (one JSON object per line) to standard output, with level, time, event name and context fields. Do not build messages by string concatenation, and do not manage log files in the app.
- **BE-15** Accept or create a trace context (W3C `traceparent`) per request, put the trace id in every log line, and send it on every outgoing call and message. One id must link all events of a request.
- **BE-16** Never log secrets, tokens, passwords, card numbers or personal data; omit or mask them. Encode or strip CR and LF in user-supplied values to stop log injection.
- **BE-17** Expose the four golden signals per endpoint and per dependency: request rate, error rate, latency and saturation. Read latency as a distribution (p50, p99), not an average. Check: an alert can fire on the error rate and the p99.

### Database change and performance

- **BE-18** Ship every schema change as a small, versioned migration script in the repository, compatible with the previous app version. Rename or remove in steps: expand, migrate data and code, then contract in a later release.
- **BE-19** Avoid N+1 queries: load related rows with a join or one batched `IN` query, not one query per row in a loop. Check: query count per request does not grow with the result size.
- **BE-20** Paginate in the database with `LIMIT`, never by loading all rows and slicing in memory, and index the columns used in `WHERE`, `JOIN` and `ORDER BY`. Cursor design is in `rest-api.md`.
- **BE-21** Cache only reusable data, with an explicit TTL and a defined invalidation path. The cache is never the source of truth. Callers must still work when the cache is empty or stale.

### Runtime

- **BE-22** Keep processes stateless: no session, upload or counter held in process memory or local disk between requests. Put state in the database or a shared store, and never rely on sticky sessions.
- **BE-23** Handle SIGTERM: stop accepting work, finish in-flight requests within a deadline, return running jobs to the queue, close pools, then exit. Start in seconds so deploys and scaling are quick.
- **BE-24** Expose separate liveness and readiness checks. Liveness checks only the process itself. Readiness also checks each required back-end service. Check: stopping the database makes readiness fail and liveness still pass.

## Examples

### BE-1 Typed config, fail fast

```ts
// Bad: silent default, read in many places
const url = process.env.DATABASE_URL ?? "postgres://localhost/dev";

// Good: one place, fails at startup
function loadConfig(env: NodeJS.ProcessEnv) {
  const databaseUrl = env.DATABASE_URL;
  if (!databaseUrl) throw new Error("DATABASE_URL is required");
  const port = Number(env.PORT);
  if (!Number.isInteger(port) || port < 1 || port > 65535) {
    throw new Error("PORT must be an integer from 1 to 65535");
  }
  return Object.freeze({ databaseUrl, port });
}
```

### BE-7 No remote call in a transaction

```ts
// Bad: the gateway call holds the transaction open
await db.transaction(async (tx) => {
  const order = await tx.orders.insert(draft);
  await paymentGateway.charge(order.total);
  await tx.orders.markPaid(order.id);
});

// Good: outbox row in the transaction; a relay calls the gateway after commit
await db.transaction(async (tx) => {
  const order = await tx.orders.insert(draft);
  await tx.outbox.insert({ type: "charge_requested", orderId: order.id });
});
```

### BE-8 Optimistic locking

```python
# Bad: a concurrent change to the order is overwritten
order = db.query_one("SELECT * FROM orders WHERE id = %s", (order_id,))
db.execute("UPDATE orders SET status = %s WHERE id = %s", (new_status, order_id))

# Good: the version in the WHERE clause detects the conflict
updated = db.execute(
    "UPDATE orders SET status = %s, version = version + 1 "
    "WHERE id = %s AND version = %s",
    (new_status, order_id, order.version))
if updated == 0:
    raise ConcurrentModification(order_id)
```

### BE-9 Race-free uniqueness

```python
# Bad: two requests can both pass the check
if db.query_one("SELECT 1 FROM users WHERE email = %s", (email,)):
    raise EmailTaken()
db.execute("INSERT INTO users (email) VALUES (%s)", (email,))

# Good: a unique index on lower(email) decides; handle the violation
try:
    db.execute("INSERT INTO users (email) VALUES (%s)", (email,))
except UniqueViolation:
    raise EmailTaken()
```

### BE-12 Bounded retry with jitter

```python
# Bad: endless, immediate, and repeats a non-idempotent POST
while True:
    try:
        return http.post(url, json=payment)
    except Exception:
        continue

# Good: 3 attempts, timeouts, idempotency key, backoff with full jitter
def charge(payment, key):
    for attempt in range(3):
        try:
            return http.post(url, json=payment, timeout=(1, 3),
                             headers={"Idempotency-Key": key})
        except (ConnectTimeout, ReadTimeout):
            if attempt == 2:
                raise
            time.sleep(random.uniform(0, min(2.0, 0.1 * 2 ** attempt)))
```

### BE-16 Log events, not secrets

```ts
// Bad: credential and personal data in the message
logger.info(`login ok for ${email} password ${password}`);

// Good: event name, ids, trace id
logger.info({ event: "login_succeeded", userId: user.id, traceId });
```

### BE-18 Expand, migrate, contract

```sql
-- Bad: one release renames; the old app version fails during rollout
ALTER TABLE customers RENAME COLUMN phone TO phone_number;

-- Good: three releases
-- 1 expand:   ALTER TABLE customers ADD COLUMN phone_number text;   (app writes both)
-- 2 migrate:  UPDATE customers SET phone_number = phone
--             WHERE phone_number IS NULL;                           (app reads new)
-- 3 contract: ALTER TABLE customers DROP COLUMN phone;              (no code reads it)
```

### BE-19 N+1 queries

```ts
// Bad: 1 + N queries
const orders = await db.orders.findMany({ where: { status: "open" } });
for (const o of orders) o.customer = await db.customers.findById(o.customerId);

// Good: 2 queries
const ids = [...new Set(orders.map((o) => o.customerId))];
const customers = await db.customers.findMany({ where: { id: { in: ids } } });
const byId = new Map(customers.map((c) => [c.id, c]));
for (const o of orders) o.customer = byId.get(o.customerId);
```

## When not to apply

- BE-1: a setting that must change at runtime (a feature flag, a rate-limit value) may come from a store with a refresh. Keep boot-time settings in the config object.
- BE-2: environment variables can leak through process listings and dumps. Where the platform offers mounted secret files or a secrets manager, prefer them to plain variables.
- BE-7: when the remote call must succeed for the data to be valid and no outbox design fits, call it first, then open the transaction, and make the call idempotent.
- BE-13: a circuit breaker adds a mode that is hard to test. At low volume a retry cap and timeouts are enough.
- BE-18: a table that is empty, or an internal tool with an agreed downtime window, may take the direct change.
- BE-19: a loop over a handful of rows with a cheap query is not worth a batch query. Measure before rewriting.
- BE-21: do not cache data that must be exact at read time (balances, stock at checkout). Fix the slow query instead.

## Sources

- [The Twelve-Factor App: Config](https://12factor.net/config), Adam Wiggins. Supports BE-1, BE-2.
- [The Twelve-Factor App: Processes](https://12factor.net/processes), Adam Wiggins. Supports BE-22.
- [The Twelve-Factor App: Disposability](https://12factor.net/disposability), Adam Wiggins. Supports BE-10 (reentrant jobs), BE-23.
- [The Twelve-Factor App: Logs](https://12factor.net/logs), Adam Wiggins. Supports BE-14.
- [Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html), OWASP. Supports BE-2.
- [Input Validation Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html), OWASP. Supports BE-3.
- [SQL Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html), OWASP. Supports BE-4.
- [Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html), OWASP. Supports BE-5 (server-side checks on every request).
- [Logging Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html), OWASP. Supports BE-14, BE-16.
- [PostgreSQL: Client connection defaults](https://www.postgresql.org/docs/current/runtime-config-client.html), PostgreSQL Global Development Group. Supports BE-6, BE-7, BE-11.
- [Optimistic Offline Lock](https://martinfowler.com/eaaCatalog/optimisticOfflineLock.html), Martin Fowler. Supports BE-8.
- [PostgreSQL: INSERT](https://www.postgresql.org/docs/current/sql-insert.html), PostgreSQL Global Development Group. Supports BE-9.
- [Timeouts, retries and backoff with jitter](https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter), AWS Builders' Library. Supports BE-11, BE-12, BE-13.
- [Handling Overload](https://sre.google/sre-book/handling-overload/), Google SRE Book. Supports BE-12 (three attempts per request), BE-13.
- [Addressing Cascading Failures](https://sre.google/sre-book/addressing-cascading-failures/), Google SRE Book. Supports BE-11, BE-12, BE-13, BE-24 (process health versus service health only).
- [Trace Context](https://www.w3.org/TR/trace-context/), W3C. Supports BE-15.
- [Evolutionary Database Design](https://martinfowler.com/articles/evodb.html), Martin Fowler and Pramod Sadalage. Supports BE-18.
- [Parallel Change](https://martinfowler.com/bliki/ParallelChange.html), Martin Fowler. Supports BE-18.
- [Don't do this: N+1](https://www.jooq.org/doc/dev/manual/reference/dont-do-this/dont-do-this-n-plus-one), jOOQ manual. Supports BE-19.
- [Fetching the next page](https://use-the-index-luke.com/sql/partial-results/fetch-next-page), Markus Winand. Supports BE-20.
- [Caching challenges and strategies](https://builder.aws.com/content/3K9TeXp6strMiJ4vhakpRD7BQWO/caching-challenges-and-strategies), AWS Builders' Library. Supports BE-21.
- [Liveness, readiness and startup probes](https://kubernetes.io/docs/concepts/configuration/liveness-readiness-startup-probes/), Kubernetes documentation. Supports BE-24.
- [Monitoring Distributed Systems](https://sre.google/sre-book/monitoring-distributed-systems/), Google SRE Book. Supports BE-17.
- [Pattern: Transactional outbox](https://microservices.io/patterns/data/transactional-outbox.html), Chris Richardson. Supports BE-7.
- [Using dead-letter queues in Amazon SQS](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html), AWS documentation. Supports BE-25.
