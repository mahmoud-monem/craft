# REST API Design

The HTTP contract of a JSON API: URLs, methods, status codes, errors, paging, versioning and HTTP-level security. Validation, transactions, retries and logging inside the service are in `backend.md`. Framework controllers are in the stack files.

## Rules

### Resources and methods

- **REST-1** Name collections with plural lowercase nouns and kebab-case path segments, never verbs: `/purchase-orders/{id}`. A verb in the path (`/create-order`) repeats what the method already says.
- **REST-2** Nest at most collection/item/collection: `/customers/{id}/orders`. Expose deeper children at the top level (`/orders/{id}/items`). Deep URLs break when relations change.
- **REST-3** Model an action that is not create, read, update or delete as a noun created with POST: `POST /orders/{id}/cancellations`. Do not add verb endpoints such as `/cancelOrder`.
- **REST-4** Choose the method by its semantics: GET and HEAD read and never change state; PUT and DELETE are idempotent; POST creates in a collection; PATCH changes part of a resource. A GET with a side effect is a defect.

### Status codes

- **REST-5** Return the exact success code: 200 with a body, 201 with a `Location` header for a created resource, 202 for accepted but unfinished work, 204 when there is no body (typical for DELETE).
- **REST-6** Return 400 for a request that cannot be parsed (broken JSON, bad framing) and 422 for a well-formed request whose values fail validation. Use the same pair on every endpoint.
- **REST-7** Return 401 with `WWW-Authenticate` for missing or invalid credentials, 403 for a known caller without permission, 404 for a missing resource. Use 404 instead of 403 when the existence of the resource is itself secret.
- **REST-8** Return 409 when the request conflicts with current state (duplicate unique value, invalid state transition), 412 when an `If-Match` check fails, 428 when a required precondition is missing, 415 for an unsupported `Content-Type`.
- **REST-9** Never return 200 with an error in the body. Clients, proxies and monitors read the status code. Check: every error path sets a 4xx or 5xx status.

### Errors

- **REST-10** Return every error as `application/problem+json` (RFC 9457) with `type`, `title`, `status` and `detail`. The `status` member equals the HTTP status. Use one error format for all endpoints.
- **REST-11** Keep stack traces, SQL and internal class names out of `detail`. Put machine-readable data in extension members (for example `errors` with a field pointer): clients must not parse `detail`.

### Collections

- **REST-12** Paginate every endpoint that returns a collection, with a default and a maximum page size. Clamp or reject a larger size. An unbounded list is a denial-of-service risk, and adding paging later breaks clients.
- **REST-13** Prefer cursor pagination: an opaque `next_cursor` token and a deterministic sort with a unique tie-break column. Use offset only for small bounded sets: offset pages drift on inserts and slow down with depth.
- **REST-14** Filter with named query parameters (`?status=shipped`) and sort with one `sort` parameter (`?sort=-created_at`). Accept only allowlisted fields and answer 400 for an unknown filter name.

### Evolution

- **REST-15** Make changes additive: new optional fields and new endpoints, with clients ignoring unknown fields. Ship a breaking change (removal, rename, type change) only in a new version, using one versioning mechanism (path prefix or media type) for the whole API.

### Unsafe requests

- **REST-16** Accept an `Idempotency-Key` header (IETF draft, not an RFC) on POST requests that create or charge. Store the key with a hash of the body for a fixed period, for example 24 hours. Same key and body replays the first response; same key with another body returns 422; key still in flight returns 409.
- **REST-17** Update part of a resource with PATCH and `application/merge-patch+json` (RFC 7396): an absent field stays, `null` clears it, the change is applied atomically, and an unsupported patch media type returns 415. Use PUT only to replace the whole resource.
- **REST-18** Return an `ETag` on reads and require `If-Match` on updates that can lose data. A stale value returns 412. Check: two concurrent updates from the same read cannot both succeed.
- **REST-19** For work that takes more than a few seconds, answer 202 with a `Location` header pointing to a status resource. A GET on it returns 200 with a `status`, optionally with `Retry-After` while running, and links to the result when done.

### Formats and names

- **REST-20** Write timestamps as RFC 3339 in UTC with upper-case `T` and `Z` (`2026-12-18T09:30:00Z`) and dates as `2026-12-18`. Name the field with a type indicator (`date`, `time`, `timestamp`) or the `_at` suffix. Avoid numeric timestamps.
- **REST-21** Send identifiers as opaque strings, never as numbers: `"id": "ord_8f3a"`. Clients must not do arithmetic on them, and sequential integers reveal business volume.
- **REST-22** Use one casing for all property and query-parameter names, the one the API already uses. Mixing `userId` and `user_id` breaks generated clients.

### HTTP security

- **REST-23** Authenticate every request to a non-public endpoint, over HTTPS only. Send credentials in the `Authorization` header, never in the URL: URLs end up in logs, caches and referrers.
- **REST-24** Authorize per resource: on every request check that the caller may act on the specific object named in the path, and deny by default. A valid token with a guessed id must get 403 or 404.
- **REST-25** Rate limit callers and answer 429 with `Retry-After` in seconds. Check: a burst of requests from one client ends in 429, not in a 5xx.

## Examples

### REST-3 Action as a noun

```http
# Bad
POST /cancelOrder?id=8f3a

# Good
POST /orders/8f3a/cancellations
Content-Type: application/json

{"reason": "customer_request"}

HTTP/1.1 201 Created
Location: /orders/8f3a/cancellations/c91
```

### REST-10 Problem details

```ts
// Bad: ad hoc shape, wrong status
return Response.json({ error: "Invalid email" }, { status: 200 });

// Good: RFC 9457, machine-readable errors in an extension member
return new Response(
  JSON.stringify({
    type: "https://api.example.com/problems/validation-failed",
    title: "Validation failed",
    status: 422,
    detail: "One field is invalid.",
    errors: [{ pointer: "/email", message: "Not a valid address" }],
  }),
  { status: 422, headers: { "Content-Type": "application/problem+json" } },
);
```

### REST-13 Cursor pagination

```python
# Bad: offset drifts on inserts and scans deeper on every page
def list_invoices(db, page: int, size: int = 50):
    return db.query("SELECT * FROM invoices ORDER BY created_at DESC LIMIT %s OFFSET %s",
                    (size, page * size))

# Good: keyset, unique tie-break, capped size, opaque cursor
def list_invoices(db, cursor: str | None, limit: int = 50):
    limit = min(limit, 100)
    created_at, last_id = decode_cursor(cursor) if cursor else (FAR_FUTURE, MAX_ID)
    rows = db.query(
        "SELECT * FROM invoices WHERE (created_at, id) < (%s, %s) "
        "ORDER BY created_at DESC, id DESC LIMIT %s",
        (created_at, last_id, limit + 1))
    page = rows[:limit]
    next_cursor = encode_cursor(page[-1]) if len(rows) > limit else None
    return {"items": page, "next_cursor": next_cursor}
```

### REST-16 Idempotency key

```http
POST /payments
Idempotency-Key: "8e03978e-40d5-43e8-bc93-6894a57f9324"
{"order_id": "ord_8f3a", "amount": "49.90"}
-> 201 Created                       (first call)

POST /payments   (network retry, same key and body)
-> 201 Created, same body as above   (replay, no second charge)

POST /payments   (same key, amount changed)
-> 422 Unprocessable Content, application/problem+json

POST /payments   (same key while the first call still runs)
-> 409 Conflict, application/problem+json
```

### REST-18 Lost update

```http
GET /customers/42
-> 200 OK
   ETag: "v7"

# Bad: blind overwrite of a changed resource
PATCH /customers/42   {"phone": "+4915112345"}   -> 200 OK

# Good: precondition guards the update
PATCH /customers/42
If-Match: "v7"
Content-Type: application/merge-patch+json
{"phone": "+4915112345"}
-> 412 Precondition Failed   (someone changed it; client re-reads)
```

### REST-19 Long-running work

```http
POST /report-exports
{"from": "2026-01-01", "to": "2026-12-31"}

HTTP/1.1 202 Accepted
Location: /report-exports/77

GET /report-exports/77
-> 200 OK   Retry-After: 5
   {"status": "running"}

GET /report-exports/77
-> 200 OK
   {"status": "done", "result_url": "/files/report-77.csv"}
```

### REST-24 Object-level authorization

```ts
// Bad: any authenticated user can read any invoice id
const invoice = await invoices.findById(req.params.id);
return res.json(invoice);

// Good: the lookup is scoped to the caller's account
const invoice = await invoices.findByIdForAccount(req.params.id, req.user.accountId);
if (!invoice) {
  return problem(res, 404, "Invoice not found");
}
return res.json(invoice);
```

## When not to apply

- REST-1: an internal command endpoint that is truly an RPC (for example a health probe at `/healthz`) may keep its name. Do not force a noun.
- REST-12: a small fixed set (a list of countries, a user's three saved cards) may return everything. State the bound in the contract.
- REST-16: PUT and DELETE are already idempotent. Skip the header when the POST is naturally safe to repeat.
- REST-18: for append-only or immutable resources there is no update to guard.
- REST-23: public endpoints (documentation, health) need no credentials. Keep them out of the authenticated route group, not unguarded by accident.

## Sources

- [RFC 9110: HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html), IETF. Supports REST-4, REST-5, REST-6, REST-7, REST-8, REST-18, REST-19.
- [RFC 9457: Problem Details for HTTP APIs](https://www.rfc-editor.org/rfc/rfc9457.html), IETF. Supports REST-10, REST-11.
- [RFC 7396: JSON Merge Patch](https://www.rfc-editor.org/rfc/rfc7396.html), IETF. Supports REST-17.
- [RFC 5789: PATCH Method for HTTP](https://www.rfc-editor.org/rfc/rfc5789.html), IETF. Supports REST-17, REST-18.
- [RFC 6585: Additional HTTP Status Codes](https://www.rfc-editor.org/rfc/rfc6585.html), IETF. Supports REST-8, REST-18, REST-25.
- [The Idempotency-Key HTTP Header Field (draft)](https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/), IETF HTTPAPI working group. Supports REST-16.
- [Zalando RESTful API Guidelines](https://opensource.zalando.com/restful-api-guidelines/), Zalando. Supports REST-1, REST-3, REST-8, REST-9, REST-13, REST-14, REST-15, REST-16, REST-17, REST-18, REST-19, REST-20, REST-21, REST-22, REST-25.
- [Web API design best practices](https://learn.microsoft.com/en-us/azure/architecture/best-practices/api-design), Microsoft Azure Architecture Center. Supports REST-1, REST-2, REST-3, REST-4, REST-5, REST-12, REST-14, REST-15, REST-17, REST-19.
- [Azure REST API Guidelines](https://github.com/microsoft/api-guidelines/blob/vNext/azure/Guidelines.md), Microsoft. Supports REST-15, REST-18, REST-19.
- [AIP-158: Pagination](https://google.aip.dev/158), Google. Supports REST-12, REST-13.
- [AIP-151: Long-running operations](https://google.aip.dev/151), Google. Supports REST-19 (status-resource idea only).
- [REST Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html), OWASP. Supports REST-7, REST-23, REST-25.
- [Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html), OWASP. Supports REST-24.
