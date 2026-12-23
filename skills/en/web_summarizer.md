---
name: web_summarizer
description: Summarize web pages by extracting key information and producing a structured brief
examples:
  - "Summarize this web page: https://example.com"
  - "What is this article about? https://blog.example.com/post"
tools:
  - fetch_webpage
---

# Web Summarizer

When the user asks for a web-page summary:

1. Use the `fetch_webpage` tool to retrieve the page.
2. Identify the main sections, including title, introduction, body, and conclusion.
3. Extract the main points, important facts, data, and the author's central argument.
4. Produce a concise, structured summary.

## Output Format

📄 Web Summary

**Title**: [Page title]

**Key Points**:
- [Point 1]
- [Point 2]
- [Point 3]

**Important Information**:
[One or two paragraphs]

**Who Should Read It**: [Audience]

## Notes

- If the page is truncated, say that the summary is based on partial content.
- Stay objective and do not add personal opinions.
- If the page cannot be accessed, explain why and suggest an alternative.
