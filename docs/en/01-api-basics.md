# Chapter 1: OpenAI-Compatible Chat API Basics

English | [简体中文](../zh-CN/01-api-basics.md)

## Goals

- [ ] Understand the basic structure of a chat API request.
- [ ] Understand the `role + content` message format.
- [ ] Run the v1.1 single-turn example.
- [ ] Understand how v1.2 creates conversation memory.

## Everything Later Starts Here

Tool calling, agent loops, Skills, context management, and sub-agents all depend on one primitive operation: send a list of messages to a model and receive another message.

The later versions add more program logic around that operation. The API call itself remains the center of the system.

```text
messages -> model API -> assistant message
```

An agent repeatedly prepares `messages`, calls the model, examines the response, and decides what the program should do next.

## Why Use an API?

A web chat product already provides a user interface, conversation storage, and product-level capabilities. When you build an agent in Python, your program needs direct access to the model interface so it can control the messages and respond programmatically.

The simplest request contains an API client, a model name, and a list of messages. The response gives you generated text and usage information.

This project uses the OpenAI Python client against any provider that exposes an OpenAI-compatible chat endpoint. Provider-specific values are loaded from environment variables.

## Message Format: `role + content`

A chat request is a list of message objects. Each message contains a role and content.

```python
messages = [
    {"role": "system", "content": "You are a concise programming tutor."},
    {"role": "user", "content": "What is a Python dictionary?"},
]
```

| Role | Meaning |
|---|---|
| `system` | Instructions that define the assistant's behavior |
| `user` | A message from the user |
| `assistant` | A previous model response |

The order matters. The model sees the conversation as one sequence.

```python
messages = [
    {"role": "system", "content": "You are a helpful tutor."},
    {"role": "user", "content": "My name is Alex."},
    {"role": "assistant", "content": "Nice to meet you, Alex."},
    {"role": "user", "content": "What is my name?"},
]
```

The model can answer the last question because the earlier messages are present in the same request.

## v1.1: Hello LLM

The full example is in `code/v1_1_hello_gpt.py`.

```bash
python code/v1_1_hello_gpt.py
```

The important structure is equivalent to:

```python
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    api_key=os.getenv("LLM_API_KEY"),
    base_url=os.getenv("LLM_BASE_URL"),
)

response = client.chat.completions.create(
    model=os.getenv("LLM_MODEL"),
    messages=[
        {"role": "user", "content": "Explain artificial intelligence in one sentence."}
    ],
)

print(response.choices[0].message.content)
print(response.usage.total_tokens)
```

### What Each Part Does

`load_dotenv()` loads variables from `.env` into the process environment.

`OpenAI(...)` creates the API client. Supplying both `api_key` and `base_url` lets the same code work with different OpenAI-compatible providers.

`client.chat.completions.create(...)` sends the messages to the configured model.

The generated message is available under:

```python
response.choices[0].message.content
```

Token usage is available from the response's `usage` field. Later chapters use usage information for context management.

### Response Structure

The fields used by this project follow this shape:

```text
response
├── choices
│   └── [0]
│       └── message
│           └── content
└── usage
    └── total_tokens
```

## v1.2: A Conversation System

v1.1 sends one request and exits. v1.2 introduces a persistent message list.

```python
# v1.1: send only the current message
messages = [{"role": "user", "content": user_input}]
```

becomes:

```python
# v1.2: keep the complete conversation history
messages.append({"role": "user", "content": user_input})
response = client.chat.completions.create(
    model=model,
    messages=messages,
)
messages.append({"role": "assistant", "content": assistant_text})
```

Each turn follows the same sequence:

1. Append the user's new message.
2. Send the complete message list to the model.
3. Read the model response.
4. Append the assistant response to the list.
5. Repeat.

The model appears to remember the conversation because your program keeps sending the earlier turns back to it.

### System Prompt

v1.2 also adds a system message at the beginning of the history.

```python
messages = [
    {
        "role": "system",
        "content": "You are a friendly AI tutor. Keep answers concise and clear.",
    }
]
```

A system prompt is an instruction included in the model input. It can define tone, constraints, available tools, or task-specific behavior. Later versions build many features by changing or extending this system prompt.

### Important Parameters

| Parameter | Purpose |
|---|---|
| `model` | Which model the provider should use |
| `messages` | Conversation history sent to the model |
| `api_key` | Authentication credential |
| `base_url` | API endpoint for the selected provider |

## Common Questions

**Does the model store my conversation automatically?**

No. In this tutorial, your Python process owns the `messages` list and sends it again on every request.

**Why keep assistant messages too?**

Because a conversation consists of both sides. If you only send the user's previous messages, the model cannot reconstruct its own earlier answers.

**What happens when history becomes very long?**

The request gets larger and eventually approaches the model's context limit. v7 introduces truncation and summarization strategies for that problem.

**Why use an OpenAI-compatible API instead of a provider-specific SDK?**

It keeps the teaching code focused on the mechanisms and lets you switch among compatible providers without rewriting every example.

## Next

v1.2 can preserve a conversation, but the model still only produces text. Chapter 2 introduces a protocol in which the model can request that Python execute a function.

Continue with [Chapter 2: Function Calling](02-function-calling.md).
