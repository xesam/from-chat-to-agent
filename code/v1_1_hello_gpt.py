import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    api_key=os.getenv("LLM_API_KEY"),
    base_url=os.getenv("LLM_BASE_URL")
)

response = client.chat.completions.create(
    model=os.getenv("LLM_MODEL"),
    max_tokens=1024,
    messages=[
        {"role": "user", "content": "Explain artificial intelligence in one sentence."}
    ]
)

print("GPT response:")
print(response.choices[0].message.content)
print(f"\nTokens used: {response.usage.total_tokens}")
