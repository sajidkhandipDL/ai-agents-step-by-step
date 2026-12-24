# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""One call to the model with no tools: it can only answer from training."""
from ch03_client import chat

question = "Who won the 2026 FIFA World Cup?"
reply, usage = chat([{"role": "user", "content": question}])
print("Question:", question)
print("Answer:", reply["content"])
print(f"Read {usage['prompt_tokens']} tokens, wrote {usage['output_tokens']},"
      f" took {usage['seconds']:.1f} s")
