# React

Rules for React components, hooks, state, effects and component tests. Checked against React 19.3 documentation (react.dev, latest release listed on its versions page) and React Testing Library with `user-event` 14 documentation, 2026-12-18. TypeScript rules are in `typescript.md`. Next.js routing, server components and caching are in `nextjs.md`. Jest and Vitest mechanics are in `js-testing.md`.

## Rules

### Components and hooks

- **REACT-1** Keep components and hooks pure: never mutate props, state or hook arguments, and run no side effect during render. React may render a component more than once, and a mutation makes the output differ between renders.
- **REACT-2** Call hooks only at the top level of a component or custom hook, before any early return. Never call one inside a condition, loop, event handler, `try`/`catch` or a callback passed to `useMemo` or `useEffect`.
- **REACT-3** Render components through JSX, never as function calls, and define each component at module level, not inside another component. A component defined in a render gets a new identity each time and loses its state.

### State

- **REACT-4** Derive a value from props and state during render instead of storing it. If `fullName` is `firstName + ' ' + lastName`, it is a `const`, not a `useState` plus an effect that syncs it.
- **REACT-5** Replace booleans that can contradict each other (`isSending` and `isSent`) with one status value from a union type. Derive the booleans from it.
- **REACT-6** Store an ID, not a copy of the object. Look the object up during render (`items.find`). Never copy a prop into state, unless the prop is named `initialX` or `defaultX` to show that later changes are ignored.
- **REACT-7** Keep state in the component that uses it. Lift it to the nearest common parent only when two components need it. A keystroke that re-renders a large tree means the state sits too high.
- **REACT-8** Reset state when an entity changes by passing `key={entityId}` to the component, not with an effect that sets state back to its start.

### Effects

- **REACT-9** Run code caused by a user action in the event handler, not in an effect. Call the parent's `onChange` in the same handler that sets the child state. Do not chain effects that set state to trigger each other.
- **REACT-10** Use an effect only to synchronize with an external system (network, timer, DOM API, widget). List every reactive value it reads as a dependency and never suppress the lint rule. Read a non-reactive value through `useEffectEvent` and leave that function out of the array.
- **REACT-11** Return a cleanup function that undoes what the effect set up. The effect must survive Strict Mode in development, where React runs setup, cleanup, setup.
- **REACT-12** Guard an effect that fetches with a cleanup flag (`let ignore = false`, set to `true` in cleanup) so a late response of an old request is dropped. Prefer the framework's data fetching or a query library to a hand-written effect.
- **REACT-13** Read an external mutable store with `useSyncExternalStore`, not with state set from an effect. Give it `subscribe`, a client snapshot and a server snapshot.

### Lists, inputs and context

- **REACT-14** Give each list item a `key` taken from the data (a database ID, or `crypto.randomUUID()` set when the item is created). Never use `Math.random()`. Use the index only for a list that never reorders.
- **REACT-15** Pair `value` with `onChange` on a controlled input, or use `readOnly`. Never pass `null` or `undefined` as `value` (use `apiValue ?? ''`). Set state synchronously from `e.target.value`.
- **REACT-16** Use context only for values many distant components read and that change rarely, such as the theme or the current user. Memoize an object passed as the context `value`, because every consumer re-renders when it changes.

### Reuse, performance and boundaries

- **REACT-17** Extract a custom hook when stateful logic repeats, or to wrap an effect that talks to an external system. Start the name with `use` only if the function calls a hook. Do not write `useMount`-style wrappers or hooks around a single `useState`.
- **REACT-18** Add `memo`, `useMemo` or `useCallback` only after the profiler shows a slow re-render, and never let correctness depend on them. If the React Compiler is enabled, write plain code and drop manual memoization for speed.
- **REACT-19** Wrap a subtree that suspends in `<Suspense fallback>`, and put an error boundary outside it. Error boundaries do not catch errors in event handlers or async code, so handle those with `try`/`catch` and state.

### Accessibility

- **REACT-20** Use the semantic element for the job (`button`, `a`, `label`, `main`, `ul`), not a `div` with `onClick`. Give every form control a label: wrap it, or use `htmlFor` with an ID from `useId`.
- **REACT-21** Keep every pointer interaction usable from the keyboard, and write ARIA attributes with their hyphenated names (`aria-label`).

- **REACT-26** Move focus with a ref when UI opens or closes, such as returning it to the button that opened a dialog.

### Testing with React Testing Library

- **REACT-22** Query as a user finds the element: `screen.getByRole('button', { name: /save/i })` first, then `getByLabelText`, `getByText`, and `getByTestId` last. Do not select by class or tag, and do not destructure queries from `render`.
- **REACT-23** Create `const user = userEvent.setup()` before `render`, and `await` every `user.click`, `user.type` and `user.keyboard`. Do not use `fireEvent` for what a user does.
- **REACT-24** Use `await screen.findBy...` for an element that appears later. Use `queryBy...` only to assert absence. Keep `waitFor` for one assertion with no side effect inside, never an empty callback.
- **REACT-25** Assert what the user sees with jest-dom matchers (`toBeDisabled`, `toHaveTextContent`, `toBeInTheDocument`). Do not assert on component state, hook calls or child props. Do not wrap calls in `act` by hand.

## Examples

### REACT-4 Derive instead of sync

```tsx
// Bad
function Cart({ items }: { items: LineItem[] }) {
  const [total, setTotal] = useState(0);
  useEffect(() => {
    setTotal(items.reduce((sum, i) => sum + i.price * i.qty, 0));
  }, [items]);
  return <p>Total: {total}</p>;
}

// Good
function Cart({ items }: { items: LineItem[] }) {
  const total = items.reduce((sum, i) => sum + i.price * i.qty, 0);
  return <p>Total: {total}</p>;
}
```

### REACT-6 Store the ID, not the object

```tsx
// Bad: selected goes stale when the list item is edited
const [selected, setSelected] = useState<Customer | null>(null);

// Good: one source of truth
const [selectedId, setSelectedId] = useState<string | null>(null);
const selected = customers.find((c) => c.id === selectedId) ?? null;
```

### REACT-8 Reset with a key

```tsx
// Bad
function OrderNote({ orderId }: { orderId: string }) {
  const [note, setNote] = useState("");
  useEffect(() => setNote(""), [orderId]);
  return <textarea value={note} onChange={(e) => setNote(e.target.value)} />;
}

// Good: the parent remounts the component for each order
<OrderNote key={order.id} orderId={order.id} />
```

### REACT-12 Fetch without a race

```tsx
// Bad: a slow response for an old query overwrites the new one
useEffect(() => {
  searchProducts(query).then(setResults);
}, [query]);

// Good
useEffect(() => {
  let ignore = false;
  searchProducts(query).then((found) => {
    if (!ignore) setResults(found);
  });
  return () => {
    ignore = true;
  };
}, [query]);
```

### REACT-16 Stable context value

```tsx
// Bad: new object each render, so every consumer re-renders
<AuthContext value={{ user, signOut }}>{children}</AuthContext>

// Good
const value = useMemo(() => ({ user, signOut }), [user, signOut]);
<AuthContext value={value}>{children}</AuthContext>
// signOut must be stable too: wrap it in useCallback, or let the
// React Compiler do it
```

### REACT-22 Test what the user does

```tsx
// Bad
const { container } = render(<InviteForm onSend={onSend} />);
fireEvent.change(container.querySelector("#email")!, { target: { value: "a@b.co" } });
fireEvent.click(container.querySelector(".send")!);

// Good
const user = userEvent.setup();
render(<InviteForm onSend={onSend} />);
await user.type(screen.getByRole("textbox", { name: /email/i }), "a@b.co");
await user.click(screen.getByRole("button", { name: /send invite/i }));
expect(onSend).toHaveBeenCalledWith("a@b.co");
expect(await screen.findByRole("status")).toHaveTextContent(/invite sent/i);
```

## When not to apply

- REACT-4: derive during render only when the calculation is cheap. For a slow, pure calculation that the profiler shows, wrap it in `useMemo`, which stays a derivation and not a copy.
- REACT-7: when many distant components read the same state, a context or a store is right. Do not pass props through ten levels to avoid it.
- REACT-12: a framework or query library (see `nextjs.md` for server components) replaces the hand-written effect. Use the effect only when none is available.
- REACT-14: an index key is correct for a static list that is never reordered, filtered or edited in the middle.
- REACT-17: do not extract a hook for logic used once. Extract at the second real use, or when the hook names an external-system effect.
- REACT-18: if a measured slowness needs `memo`, a stable callback or a stable object prop, add it with a comment that names the measurement. Libraries that compare props or dependencies by identity also need stable values.
- REACT-22: use `getByTestId` when an element has no role, label or text that a user can perceive, and adding one would make the UI worse.

## Sources

- [Rules of React](https://react.dev/reference/rules), React team. Supports REACT-1, REACT-3.
- [Rules of Hooks](https://react.dev/reference/rules/rules-of-hooks), React team. Supports REACT-2.
- [Choosing the State Structure](https://react.dev/learn/choosing-the-state-structure), React team. Supports REACT-4, REACT-5, REACT-6, REACT-7.
- [You Might Not Need an Effect](https://react.dev/learn/you-might-not-need-an-effect), React team. Supports REACT-4, REACT-8, REACT-9, REACT-12, REACT-13.
- [useEffect reference](https://react.dev/reference/react/useEffect), React team. Supports REACT-10, REACT-11, REACT-12.
- [Rendering Lists](https://react.dev/learn/rendering-lists), React team. Supports REACT-14.
- [`<input>` reference](https://react.dev/reference/react-dom/components/input), React team. Supports REACT-3, REACT-7, REACT-15, REACT-20.
- [useContext reference](https://react.dev/reference/react/useContext), React team. Supports REACT-16.
- [Reusing Logic with Custom Hooks](https://react.dev/learn/reusing-logic-with-custom-hooks), React team. Supports REACT-17.
- [memo reference](https://react.dev/reference/react/memo), React team. Supports REACT-18.
- [React Compiler](https://react.dev/learn/react-compiler), React team. Supports REACT-18.
- [Suspense reference](https://react.dev/reference/react/Suspense), React team. Supports REACT-19.
- [Component reference, error boundaries](https://react.dev/reference/react/Component), React team. Supports REACT-19.
- [Accessibility (legacy docs, React 18.2)](https://legacy.reactjs.org/docs/accessibility.html), React team. Supports REACT-20, REACT-21, REACT-26. These rules rest on the legacy page only, because react.dev has no current accessibility page.
- [About queries](https://testing-library.com/docs/queries/about/), Testing Library. Supports REACT-22, REACT-24.
- [user-event introduction](https://testing-library.com/docs/user-event/intro), Testing Library. Supports REACT-23.
- [Guiding principles](https://testing-library.com/docs/guiding-principles), Testing Library. Supports REACT-22, REACT-25.
- [Common mistakes with React Testing Library](https://kentcdodds.com/blog/common-mistakes-with-react-testing-library), Kent C. Dodds. Supports REACT-22, REACT-24, REACT-25.
