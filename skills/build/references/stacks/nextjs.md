# Next.js

Rules for the Next.js App Router (the `app` directory), loaded together with `react.md`. Checked against Next.js 16 documentation (nextjs.org/docs, pages last updated between August and December 2026; the upgrade guide for version 16 and later minor releases), 2026-12-18. React component and hook rules are in `react.md`. TypeScript rules are in `typescript.md`.

## Rules

### File conventions

- **NEXT-1** Never put `route.ts` in the same segment as `page.tsx`. Put API handlers under a path such as `app/api/...`. The two files conflict because each takes over all HTTP verbs for the segment.
- **NEXT-2** Start `error.tsx` with `'use client'`, and give `global-error.tsx` its own `<html>` and `<body>`. Call `notFound()` with a `not-found.tsx` for a missing record. Add `loading.tsx` only for a whole-segment fallback.
- **NEXT-3** Await `params`, `searchParams`, `cookies()`, `headers()` and `draftMode()`. Synchronous access was removed in version 16. Type pages with the generated `PageProps<'/blog/[slug]'>` (run `next typegen`).
- **NEXT-4** Name the request interception file `proxy.ts` and its export `proxy`. The `middleware` name is deprecated since version 16, and `proxy` runs on Node.js only. Do not use it as the only authorization check.

### Server and client components

- **NEXT-5** Leave layouts and pages as server components. Add `'use client'` to the smallest file that needs state, event handlers, effects or browser APIs. A file with the directive pulls everything it imports into the client bundle.
- **NEXT-6** Pass a server component to a client component as `children` or another prop instead of importing it there. Put a context provider in a small client file that takes `children`, and render it as deep in the tree as possible.
- **NEXT-7** Pass a client component only serializable props, and only the fields it renders (`post.likes`, not the whole `post`). A prop is serialized into the page payload, so an extra field leaks to the browser.
- **NEXT-8** Start every module that reads secrets or the database with `import 'server-only'`. Read secrets through the project's config module (see `backend.md`), and import that module only from `server-only` modules. A client import then fails at build time.
- **NEXT-9** Put a variable in the browser bundle only through the `NEXT_PUBLIC_` prefix, and never for a secret. It is inlined at build time, so it is frozen after the build, and `process.env[name]` is not inlined. Read other values after `await connection()` for runtime reads. A config value read at module import can be fixed at build time in a prerendered route, so read it after `await connection()` when it must be current.

### Data fetching

- **NEXT-10** Fetch in server components with `async` and `await` straight from the database or API, with no `useEffect` for first-load data. Start independent requests before awaiting them (`Promise.all`). Wrap a non-`fetch` query in `React.cache` to share one result per request.
- **NEXT-11** Call the shared data function from a server component, never your own route handler through `fetch('/api/...')`. The call adds a network trip and fails when the page is prerendered at build time.

### Caching and streaming

- **NEXT-12** Read `cacheComponents` in `next.config.ts` before writing caching code. Version 16 has two models. Apps made with the current `create-next-app` enable it. Without it, the older model applies (NEXT-15).
- **NEXT-13** With `cacheComponents: true`, data is dynamic by default and `fetch` is not cached. Cache with `'use cache'` on an async function or component, and add `cacheLife(...)`. Without `cacheLife`, the implicit `default` profile applies.
- **NEXT-14** With `cacheComponents: true`, read `cookies()`, `headers()` or `searchParams` outside the `'use cache'` scope and pass the value in as an argument, or use `'use cache: private'`. Wrap uncached reads in `<Suspense>` as close to the data as possible, because `loading.tsx` does not cover data read in a layout.
- **NEXT-15** Without `cacheComponents`, `fetch` is not cached by default, but a `fetch` with no cache option runs once during `next build` when it is reached before any request-time API, because the route is prerendered up to that point. Opt in per request with `{ cache: 'force-cache' }` or `{ next: { revalidate: 3600 } }`, and tag it with `next.tags`. Use `unstable_cache` for non-`fetch` queries.
- **NEXT-16** After a mutation, expire what changed. In a server action use `updateTag(tag)` when the user must see the change at once, `revalidateTag(tag, 'max')` for stale-while-revalidate, or `revalidatePath(path)`. `revalidateTag` with one argument is deprecated and a TypeScript error in version 16 (pass a profile such as `'max'`), and `refresh()` does not revalidate tagged data.

### Server actions

- **NEXT-17** Treat every server action as a public POST endpoint. Authenticate and check ownership of the resource inside the action, and re-check it there even if the page already did. The action can be called without the page.
- **NEXT-18** Validate every action argument and `FormData` field on the server with a schema, and never trust `params` or `searchParams` for permissions. Return an expected failure as a value for `useActionState` and throw only for unexpected errors.
- **NEXT-19** Return only what the client needs from an action (`{ success: true }`), never the raw database row. The return value is serialized and sent to the browser.
- **NEXT-20** End an action in this order: mutate, revalidate or update the tag, then `redirect()` last. `redirect` throws, so later code never runs and a `try`/`catch` around it swallows it. Make no mutation, cookie write or revalidation during render.

### Authentication

- **NEXT-21** Check authentication and authorization where the data is read: in a server-only data access layer that returns minimal objects (DTOs) for the current user. A check in a layout, a page or `proxy.ts` alone does not protect other callers.

### Metadata, images and fonts

- **NEXT-22** Export `metadata` or `generateMetadata` only from server components (`layout.tsx`, `page.tsx`). When the page reads the same record, put the query in `React.cache` so the page and the metadata run it once.
- **NEXT-23** Render images with `next/image` and always give `alt`, plus `width` and `height` or `fill`. Allow remote hosts in `images.remotePatterns`, not the deprecated `images.domains`. Load fonts with `next/font/google` or `next/font/local` and apply the `className` in the root layout.

## Examples

### NEXT-6 Keep server children inside a client shell

```tsx
// Bad: Cart becomes client code and cannot read the database
"use client";
import Cart from "./cart";
export default function Modal() {
  const [open, setOpen] = useState(false);
  return open ? <Cart /> : null;
}

// Good: Cart stays a server component, passed as children
"use client";
export default function Modal({ children }: { children: React.ReactNode }) {
  const [open, setOpen] = useState(false);
  return open ? <div role="dialog">{children}</div> : null;
}
// app/page.tsx (server): <Modal><Cart /></Modal>
```

### NEXT-14 Pass request data into a cached function

```tsx
// Bad: runtime API read inside the cached scope
async function Prices() {
  "use cache";
  const currency = (await cookies()).get("currency")?.value ?? "EUR";
  return <PriceList items={await getPrices(currency)} />;
}

// Good: read outside, pass as an argument (it joins the cache key)
async function PricesGate() {
  const currency = (await cookies()).get("currency")?.value ?? "EUR";
  return <Prices currency={currency} />;
}
async function Prices({ currency }: { currency: string }) {
  "use cache";
  cacheLife("hours");
  return <PriceList items={await getPrices(currency)} />;
}
// page: <Suspense fallback={<PricesSkeleton />}><PricesGate /></Suspense>
```

### NEXT-16 Revalidate after a write

```ts
// Bad
"use server";
export async function renameProject(id: string, name: string) {
  await db.project.update({ where: { id }, data: { name } });
  revalidateTag(`project-${id}`); // type error in version 16
}

// Good
"use server";
export async function renameProject(id: string, name: string) {
  /* auth + validation first */
  await db.project.update({ where: { id }, data: { name } });
  updateTag(`project-${id}`); // read-your-writes
}
```

### NEXT-17 Authorize inside the action

```ts
// Bad: only the page checked the role
"use server";
export async function deleteInvoice(invoiceId: string) {
  await db.invoice.delete({ where: { id: invoiceId } });
}

// Good
"use server";
export async function deleteInvoice(invoiceId: string) {
  const session = await auth();
  if (!session?.user) throw new Error("Unauthorized");
  const invoice = await db.invoice.findUnique({ where: { id: invoiceId } });
  if (invoice?.ownerId !== session.user.id) throw new Error("Forbidden");
  await db.invoice.delete({ where: { id: invoiceId } });
  revalidatePath("/invoices");
  redirect("/invoices");
}
```

### NEXT-18 Return expected errors as values

```tsx
// Bad: a validation failure becomes an error page
export async function createTeam(_: unknown, form: FormData) {
  const name = String(form.get("name"));
  if (name.length < 3) throw new Error("Name too short");
}

// Good: parse, return a message for useActionState
const schema = z.object({ name: z.string().min(3) });
export async function createTeam(_: unknown, form: FormData) {
  const parsed = schema.safeParse({ name: form.get("name") });
  if (!parsed.success) return { message: "Name must have 3 characters" };
  /* auth, write, revalidate, redirect */
}
```

## When not to apply

- NEXT-5: a page that is only interactive (a drawing board, a map) may start with `'use client'`. Keep its data loading in a parent server component.
- NEXT-10: data that needs browser-only APIs, or polling, is fetched in a client component with SWR or TanStack Query.
- NEXT-11: an endpoint that outside clients call (mobile app, webhook) stays a route handler. Share its core function with the server components that need the same data.
- NEXT-4: a project that needs the `edge` runtime in this file keeps `middleware`, because `proxy` does not support it.
- NEXT-12: without `cacheComponents`, follow NEXT-15. `cacheComponents` is needed for NEXT-13 and NEXT-14 only. `updateTag` and the two-argument `revalidateTag` need Next.js 16 but not `cacheComponents`. On Next.js 15, `revalidateTag(tag)` is the only form.
- NEXT-17: an action defined only to read public data needs no ownership check, but it still validates input (NEXT-18).
- NEXT-21: a cheap `proxy.ts` check, such as redirecting visitors without a session cookie to the login page, is fine as an extra early exit. It never replaces the check at the data.

## Sources

- [Route Handlers](https://nextjs.org/docs/app/getting-started/route-handlers), Vercel. Supports NEXT-1.
- [Error Handling](https://nextjs.org/docs/app/getting-started/error-handling), Vercel. Supports NEXT-2, NEXT-18.
- [How to upgrade to version 16](https://nextjs.org/docs/app/guides/upgrading/version-16), Vercel. Supports NEXT-3, NEXT-4, NEXT-16, NEXT-23.
- [Server and Client Components](https://nextjs.org/docs/app/getting-started/server-and-client-components), Vercel. Supports NEXT-5, NEXT-6, NEXT-7, NEXT-8.
- [Environment variables](https://nextjs.org/docs/app/guides/environment-variables), Vercel. Supports NEXT-9.
- [Fetching Data](https://nextjs.org/docs/app/getting-started/fetching-data), Vercel. Supports NEXT-10, NEXT-14.
- [Backend for Frontend, Caveats](https://nextjs.org/docs/app/guides/backend-for-frontend), Vercel. Supports NEXT-4, NEXT-11, NEXT-21.
- [cacheComponents](https://nextjs.org/docs/app/api-reference/config/next-config-js/cacheComponents), Vercel. Supports NEXT-12.
- [Caching](https://nextjs.org/docs/app/getting-started/caching), Vercel. Supports NEXT-12, NEXT-13, NEXT-14.
- [Caching and Revalidating (Previous Model)](https://nextjs.org/docs/app/guides/caching-without-cache-components), Vercel. Supports NEXT-15, NEXT-16.
- [Mutating Data](https://nextjs.org/docs/app/getting-started/mutating-data), Vercel. Supports NEXT-17, NEXT-20.
- [Data Security](https://nextjs.org/docs/app/guides/data-security), Vercel. Supports NEXT-17, NEXT-18, NEXT-19, NEXT-20, NEXT-21.
- [Metadata and OG images](https://nextjs.org/docs/app/getting-started/metadata-and-og-images), Vercel. Supports NEXT-22.
- [Image Optimization](https://nextjs.org/docs/app/getting-started/images), Vercel. Supports NEXT-23.
- [Font Optimization](https://nextjs.org/docs/app/getting-started/fonts), Vercel. Supports NEXT-23.
