# Vercel AI SDK

TypeScript practice for the Vercel AI SDK. Checked against the AI SDK 7 documentation (ai-sdk.dev) and the `ai` package 7.1.14 on npm, 2026-12-18. Names changed in 7.0 and in 6.0, so do not copy older snippets. Framework-independent rules (workflow shapes, tool design, guardrails, evaluation) are in `agent-principles.md`; this file holds only what is specific to the SDK.

## Rules

### Calls and structured output

- **AISDK-1** Use `generateText` when code needs the whole result (batch jobs, tool loops, structured output) and `streamText` when a person watches. A stream must be consumed (iterate `result.stream` or `result.textStream`, or return it in a response), or it never finishes.
- **AISDK-2** Get structured output with `output: Output.object({ schema })` on `generateText` or `streamText`, and read `result.output`. Use a Zod, Valibot or JSON schema, and `.describe()` on fields.
- **AISDK-3** Pick the `Output` helper by shape: `Output.array({ element })` for lists, `Output.choice({ options })` for classification, `Output.text()` by default. `Output.json()` only checks that the reply parses and does not validate a schema.
- **AISDK-4** Catch `NoObjectGeneratedError` (output failed parsing or validation) and `NoOutputGeneratedError` (final step did not stop normally) with `.isInstance(error)`. Output counts as a step, so with tools raise `stopWhen`.
- **AISDK-5** Use the 7.0 names: `result.stream` (not `fullStream`), `onEnd` and `onStepEnd` (not `onFinish` and `onStepFinish`), `instructions` (not `system`) on `generateText`, `streamText` and agents (`system` is a deprecated fallback), `telemetry` (not `experimental_telemetry`), `toolApproval` (not `needsApproval`). The old names are deprecated aliases or removed. All packages are ESM only.

### Tools and the tool loop

- **AISDK-6** Define a tool with `tool({ description, inputSchema, execute })` from `ai`. The schema field is `inputSchema`, not `parameters`. Without `execute` the loop stops at that call so the caller can run it.
- **AISDK-7** Set `strict: true` on a tool to request strict schema validation (providers without it ignore the flag), and `inputExamples` to show valid calls (only Anthropic providers use them). Use `dynamicTool` only for tools whose schema is unknown at build time, and validate its `input` yourself.
- **AISDK-8** Throw an error in `execute` that the model can act on. The SDK turns it into a `tool-error` part and the loop continues, so the model can retry. Read errors from `steps` or from the stream.
- **AISDK-9** Pass the `abortSignal` from `execute`'s second argument to every `fetch` or client call inside the tool, so cancelling the request cancels the work.
- **AISDK-10** Gate a tool with `toolApproval: { toolName: 'user-approval' }` on `generateText`, `streamText` or the agent. `needsApproval` on `tool()` is deprecated. The call pauses in `approval-requested` until the UI sends `addToolApprovalResponse`.
- **AISDK-11** Bound the loop with `stopWhen: isStepCount(n)` (renamed from `stepCountIs`), alone or in an array with `hasToolCall('done')`, where any condition stops it. `generateText` and `streamText` default to `isStepCount(1)`, so a tool loop needs an explicit `stopWhen`. `isLoopFinished()` removes the cap, so use it only on purpose.
- **AISDK-12** Change settings per step with `prepareStep({ stepNumber, steps, messages })`. It may return `model`, `activeTools`, `toolChoice` or `messages`. Only a returned `messages` persists to later steps. Return `{}` to keep defaults.
- **AISDK-13** Use `ToolLoopAgent({ model, instructions, tools, stopWhen, output })` for a reusable agent and call `agent.generate({ prompt })` or `agent.stream({ prompt })`. It defaults to `isStepCount(20)` and stops on a non-tool finish, a tool with no `execute`, or a pending approval.
- **AISDK-14** Handle bad tool calls: `NoSuchToolError` (unknown tool) and `InvalidToolInputError` (input fails `inputSchema`) are thrown by `generateText`. `repairToolCall` may fix the call and returns `null` to give up. Do not try to repair an unknown tool name.

### UI and messages

- **AISDK-15** On the client, call `useChat` from `@ai-sdk/react` with `transport: new DefaultChatTransport({ api: '/api/chat' })`, send with `sendMessage({ text })`, and render `message.parts` by `part.type`, not a `content` string. Use `status` (`submitted`, `streaming`, `ready`, `error`) to disable input, and `stop()` to abort.
- **AISDK-16** In the route handler, convert with `await convertToModelMessages(messages)`, call `streamText`, and respond with `createUIMessageStreamResponse({ stream: toUIMessageStream({ stream: result.stream }) })`. For an agent use `createAgentUIStreamResponse({ agent, uiMessages })`. `toUIMessageStreamResponse` is deprecated.
- **AISDK-17** Keep two message types apart: `UIMessage` (for display, with parts, tool state and approvals) and `ModelMessage` (for the model). Never pass `UIMessage` to a model call. Type the hook with `InferAgentUIMessage<typeof agent>` so tool parts are typed (`tool-<name>`).
- **AISDK-18** For a client-side tool, check `toolCall.dynamic` first in `onToolCall`, call `addToolOutput` without `await`, and set `sendAutomaticallyWhen: lastAssistantMessageIsCompleteWithToolCalls`. On failure send `state: 'output-error'` with `errorText`.

### Errors, cancellation, usage

- **AISDK-19** Expect most `streamText` errors as stream parts, not thrown, and errors on streams without error-chunk support are thrown, so also wrap the call in `try`/`catch`. Log in `onError`, or switch on `error`, `abort` and `tool-error` parts. The UI stream masks errors as "An error occurred." unless you pass `onError` to `toUIMessageStream`, and the message you return reaches the browser.
- **AISDK-20** Cancel with `abortSignal` and bound time with `timeout` (milliseconds, or an object with `totalMs`, `stepMs`, `chunkMs`, `toolMs`). `maxRetries` defaults to 2. After an abort, `onAbort` runs and `onEnd` does not.
- **AISDK-21** Read tokens from `result.usage`, which sums all steps. Per-step numbers are on `steps` and `finalStep.usage`. Cache reads are `usage.inputTokenDetails.cacheReadTokens`, reasoning is `usage.outputTokenDetails.reasoningTokens`. Fields can be `undefined`, so guard before summing.

### Providers, middleware, telemetry, tests

- **AISDK-22** Select a model by string (`"anthropic/claude-sonnet-5.5"` goes through the Vercel AI Gateway by default) or by a provider package (`@ai-sdk/anthropic`). Group aliases in `customProvider` or `createProviderRegistry` and keep model ids in one module. Pass provider settings in `providerOptions` keyed by provider name.
- **AISDK-23** Wrap a model with `wrapLanguageModel({ model, middleware })`. A middleware object must set `specificationVersion: 'v4'` and may define `transformParams`, `wrapGenerate` and `wrapStream`. Use the built-ins `defaultSettingsMiddleware`, `extractReasoningMiddleware` and `extractJsonMiddleware` before writing your own.
- **AISDK-24** Enable tracing once at startup with `registerTelemetry(new OpenTelemetry())` from `@ai-sdk/otel` (Next.js: in `instrumentation.ts`). Label calls with `telemetry: { functionId }`. Inputs and outputs are recorded by default, so set `recordInputs` and `recordOutputs` to `false` for sensitive data.
- **AISDK-25** Test with `MockLanguageModelV4` from `ai/test`, never a live model. Give `doGenerate` or `doStream` fixed output, pass an array to `doGenerate` for a tool loop, and assert on `doGenerateCalls`. Use `simulateReadableStream` (from `ai`) for stream chunks.

## Examples

### AISDK-2 Structured output

```ts
// Bad: parse free text by hand
const { text } = await generateText({ model, prompt: `Classify: ${ticket}. Reply as JSON.` });
const result = JSON.parse(text);

// Good
import { generateText, Output } from 'ai';
import { z } from 'zod';

const { output } = await generateText({
  model: 'anthropic/claude-sonnet-5.5',
  output: Output.object({
    schema: z.object({
      category: z.enum(['billing', 'bug', 'other']),
      urgent: z.boolean().describe('True if the customer cannot work'),
    }),
  }),
  prompt: `Classify this support ticket: ${ticket}`,
});
```

### AISDK-6 Tool definition

```ts
// Bad: old field name, no description
const getOrder = tool({
  parameters: z.object({ id: z.string() }),
  execute: async ({ id }) => db.orders.find(id),
});

// Good
const getOrder = tool({
  description: 'Look up one order by its number, for example A-10442.',
  inputSchema: z.object({ orderNumber: z.string().describe('Order number, e.g. A-10442') }),
  execute: async ({ orderNumber }, { abortSignal }) => {
    const res = await fetch(`${API}/orders/${orderNumber}`, { signal: abortSignal });
    if (!res.ok) throw new Error(`No order ${orderNumber}. Check the number and retry.`);
    return res.json();
  },
});
```

### AISDK-11 Stop condition

```ts
// Bad: default stops after one step, the tool result is never used
const result = await generateText({ model, tools: { getOrder }, prompt });

// Good
import { generateText, isStepCount, hasToolCall } from 'ai';

const result = await generateText({
  model,
  tools: { getOrder, finish },
  stopWhen: [isStepCount(8), hasToolCall('finish')],
  prompt,
});
```

### AISDK-16 Chat route handler

```ts
// Bad: UI messages go straight to the model, deprecated response helper
const result = streamText({ model, messages });
return result.toUIMessageStreamResponse();

// Good
import { streamText, convertToModelMessages, createUIMessageStreamResponse, toUIMessageStream } from 'ai';

export async function POST(req: Request) {
  const { messages } = await req.json();
  const result = streamText({
    model: 'anthropic/claude-sonnet-5.5',
    messages: await convertToModelMessages(messages),
    abortSignal: req.signal,
  });
  return createUIMessageStreamResponse({
    stream: toUIMessageStream({ stream: result.stream, onError: () => 'Something went wrong.' }),
  });
}
```

### AISDK-13 Agent

```ts
// Good
import { ToolLoopAgent, isStepCount } from 'ai';

export const supportAgent = new ToolLoopAgent({
  model: 'anthropic/claude-sonnet-5.5',
  instructions: 'You answer order questions. Use tools; never guess a status.',
  tools: { getOrder },
  stopWhen: isStepCount(10),
});

const { text } = await supportAgent.generate({ prompt: 'Where is order A-10442?' });
```

### AISDK-25 Mock model

```ts
const schema = z.object({ category: z.string(), urgent: z.boolean() });
const prompt = 'Classify this support ticket: card charged twice';

// Bad: calls a real provider in CI
await generateText({ model: 'anthropic/claude-sonnet-5.5', output: Output.object({ schema }), prompt });

// Good
import { generateText, Output } from 'ai';
import { MockLanguageModelV4 } from 'ai/test';

const model = new MockLanguageModelV4({
  doGenerate: async () => ({
    content: [{ type: 'text', text: '{"category":"billing","urgent":false}' }],
    finishReason: { unified: 'stop', raw: undefined },
    usage: {
      inputTokens: { total: 10, noCache: 10, cacheRead: 0, cacheWrite: 0 },
      outputTokens: { total: 5, text: 5, reasoning: 0 },
    },
    warnings: [],
  }),
});
const { output } = await generateText({ model, output: Output.object({ schema }), prompt });
```

## When not to apply

- AISDK-5: when a project is pinned to AI SDK 5 or 6, keep that version's names and plan the upgrade with the migration guide. Do not mix names.
- AISDK-13: for a single call or a fixed chain, plain `generateText` calls are simpler than an agent object.
- AISDK-16: a chat that only streams plain text can use `textStream` with a text response helper and no UI message types.
- AISDK-23: when `defaultSettingsMiddleware` covers the need, or per-call options are enough, skip custom middleware.
- AISDK-24: unit tests that do not call `registerTelemetry` emit no spans, so register it only in the application entry point. Set `telemetry: { isEnabled: false }` on a call that must never be traced.

## Sources

- [Generating structured data](https://ai-sdk.dev/docs/ai-sdk-core/generating-structured-data), AI SDK documentation. Supports AISDK-2, AISDK-3, AISDK-4.
- [Generating text](https://ai-sdk.dev/docs/ai-sdk-core/generating-text), AI SDK documentation. Supports AISDK-1, AISDK-21.
- [Migrate AI SDK 6.x to 7.0](https://ai-sdk.dev/docs/migration-guides/migration-guide-7-0), AI SDK documentation. Supports AISDK-5, AISDK-10, AISDK-11, AISDK-16, AISDK-21, AISDK-24.
- [Tools](https://ai-sdk.dev/docs/foundations/tools), AI SDK documentation. Supports AISDK-6.
- [Tools and tool calling](https://ai-sdk.dev/docs/ai-sdk-core/tools-and-tool-calling), AI SDK documentation. Supports AISDK-7, AISDK-8, AISDK-9, AISDK-10, AISDK-14.
- [Loop control](https://ai-sdk.dev/docs/agents/loop-control), AI SDK documentation. Supports AISDK-11, AISDK-12.
- [Building agents](https://ai-sdk.dev/docs/agents/building-agents), AI SDK documentation. Supports AISDK-13, AISDK-16, AISDK-17.
- [Chatbot](https://ai-sdk.dev/docs/ai-sdk-ui/chatbot), AI SDK documentation. Supports AISDK-15, AISDK-16, AISDK-19.
- [convertToModelMessages](https://ai-sdk.dev/docs/reference/ai-sdk-ui/convert-to-model-messages), AI SDK reference. Supports AISDK-16, AISDK-17.
- [Chatbot tool usage](https://ai-sdk.dev/docs/ai-sdk-ui/chatbot-tool-usage), AI SDK documentation. Supports AISDK-10, AISDK-17, AISDK-18.
- [Error handling](https://ai-sdk.dev/docs/ai-sdk-core/error-handling), AI SDK documentation. Supports AISDK-19, AISDK-20.
- [streamText reference](https://ai-sdk.dev/docs/reference/ai-sdk-core/stream-text), AI SDK reference. Supports AISDK-11, AISDK-20.
- [Provider and model management](https://ai-sdk.dev/docs/ai-sdk-core/provider-management), AI SDK documentation. Supports AISDK-22.
- [Language model middleware](https://ai-sdk.dev/docs/ai-sdk-core/middleware), AI SDK documentation. Supports AISDK-23.
- [Telemetry](https://ai-sdk.dev/docs/ai-sdk-core/telemetry), AI SDK documentation. Supports AISDK-24.
- [Testing](https://ai-sdk.dev/docs/ai-sdk-core/testing), AI SDK documentation. Supports AISDK-25.
- [ai on npm registry](https://registry.npmjs.org/ai/latest), npm. Supports the version named in the first paragraph.
