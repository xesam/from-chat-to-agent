# Appendix B: Why Are Prompt Cache Hits Cheaper?

English | [简体中文](../../zh-CN/appendix/prompt-caching.md)

Every model request includes input such as the system prompt, message history, and current question. If the beginning of the input is unchanged, some providers can reuse the computation for that prefix. This is commonly called prompt caching.

## A v3 Example

Suppose an agent needs two tool calls. The system prompt and tool descriptions stay at the beginning of every request, while the conversation grows after them.

```text
Request 1: [stable system prompt] + [user question]
Request 2: [same stable system prompt] + [history] + [tool result]
Request 3: [same stable system prompt] + [longer history] + [tool result]
```

The stable prefix may be reused in requests 2 and 3. The exact cache threshold, lifetime, and pricing depend on the provider.

## Skill Activation Changes the Prefix

When v6 activates a Skill, the system prompt is rebuilt. The next request begins with a different prefix, so the previous cache entry cannot be reused for that request. Once the new system prompt stays unchanged, later requests can reuse the new prefix.

## Keep Stable Content Early

A useful ordering is:

```text
[stable tool descriptions]
[active Skill instructions]
[older message history]
[current user request]
```

Putting changing values such as timestamps or request-specific identifiers into the beginning of the system prompt can reduce cache reuse.

## Common Cache Conditions

Providers typically require:

1. A prefix long enough to meet a token threshold.
2. Exact prefix equality.
3. A request within the cache lifetime.

Some APIs expose fields such as `cache_read_input_tokens` in usage metadata. Consult the provider documentation for the exact semantics.
