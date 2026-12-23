import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    api_key=os.getenv("LLM_API_KEY"),
    base_url=os.getenv("LLM_BASE_URL")
)

# Initialize the conversation history with a system prompt.
messages = [
    {
        "role": "system",
        "content": "You are a friendly AI learning assistant who helps users learn AI and programming. Keep answers concise and clear, and use examples when helpful."
    }
]

print("AI assistant is ready. Type 'quit' to exit.")
print("-" * 40)

while True:
    user_input = input("You: ").strip()

    if user_input.lower() == "quit":
        print("Goodbye!")
        break

    if not user_input:
        continue

    # Add the user's message to the conversation history.
    messages.append({"role": "user", "content": user_input})

    # Send the complete conversation history to the model.
    response = client.chat.completions.create(
        model=os.getenv("LLM_MODEL"),
        max_tokens=1024,
        temperature=0.7,
        messages=messages
    )

    reply = response.choices[0].message.content

    # Keep the assistant reply so the next turn has the full context.
    messages.append({"role": "assistant", "content": reply})

    print(f"AI: {reply}")
    print(f"(Tokens this turn: {response.usage.total_tokens}, messages in history: {len(messages)})")
    print("-" * 40)
