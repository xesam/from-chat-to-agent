"""
v4: Web summarizer

Demonstrate how to build a practical application with AgentLoop.
Only the tool function is application-specific; the agent loop is reused unchanged.
"""

import httpx
from bs4 import BeautifulSoup
from v3_agent_loop import AgentLoop


# ── 1. Define tool functions ────────────────────────────────────────────────────
MAX_CONTENT_CHARS = 8000


def fetch_webpage(url: str) -> str:
    """Fetch a web page and extract readable text."""
    try:
        headers = {"User-Agent": "Mozilla/5.0 (compatible; summarizer-bot/1.0)"}
        response = httpx.get(url, timeout=15, follow_redirects=True, headers=headers)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        # Remove noisy page elements.
        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()

        # Extract the title and body.
        title = soup.title.string.strip() if soup.title else "(untitled)"
        body_text = soup.get_text(separator="\n", strip=True)

        # Combine and truncate the content.
        content = f"Page title: {title}\n\n{body_text}"
        if len(content) > MAX_CONTENT_CHARS:
            content = content[:MAX_CONTENT_CHARS] + "\n...[Content truncated; showing the first 8000 characters]"

        return content

    except httpx.TimeoutException:
        return "Error: request timed out after 15 seconds"
    except httpx.HTTPStatusError as e:
        return f"Error: HTTP {e.response.status_code}; unable to access the page"
    except Exception as e:
        return f"Error: {str(e)}"


# ── 2. Register tools ────────────────────────────────────────────────────────
FUNCTIONS = {"fetch_webpage": fetch_webpage}

# Simplified tool definition used to build the prompt.
tools = [
    {
        "name": "fetch_webpage",
        "description": "Fetch a URL and return the page title and body text",
        "parameters": {
            "url": {
                "type": "str",
                "description": "URL to fetch; must start with http:// or https://",
                "required": True
            }
        }
    }
]


# ── 3. System prompt ────────────────────────────────────────────────────────
SYSTEM_PROMPT = """You are a web-page summarization assistant.
When the user provides a URL, use fetch_webpage to retrieve the content and produce a clear, structured summary.

Summary format:
1. Main topic: one sentence describing what the page is about
2. Key points: 3-5 bullet points
3. Important details: notable numbers, dates, names, and other facts

If the page cannot be accessed, explain why."""


# ── 4. Create an AgentLoop instance ──────────────────────────────────────────────
agent = AgentLoop(
    tools=tools,
    functions=FUNCTIONS,
    system_prompt=SYSTEM_PROMPT,
    max_iterations=5,
    verbose=True
)


# ── 5. Interactive entry point ──────────────────────────────────────────────────────
if __name__ == "__main__":
    print("Web summarizer (type 'quit' to exit)")
    print("Usage: enter a URL or type 'summarize <URL>'")
    print("-" * 50)

    while True:
        user_input = input("\nYou: ").strip()

        if user_input.lower() == "quit":
            print("Goodbye!")
            break

        if not user_input:
            continue

        print("AI: (processing...)")
        result = agent.run(user_input)
        print(f"AI: {result}")
