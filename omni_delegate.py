import asyncio
import aiohttp
import json

# Configuration for your specific local endpoints
OLLAMA_URL = "http://localhost:11434/api/generate"

# Specialty Mapping
SPECIALISTS = {
    "coding": "deepseek-coder:6.7b",
    "logic": "llama3:8b",
    "creative": "mistral-openorca:latest",
    "unrestricted": "llama2-uncensored:latest",
    "extraction": "nexusraven:latest"
}

async def call_ollama(model, prompt):
    payload = {"model": model, "prompt": prompt, "stream": False}
    async with aiohttp.ClientSession() as session:
        async with session.post(OLLAMA_URL, json=payload) as resp:
            data = await resp.json()
            return data['response']

async def main():
    user_input = input("Enter Task: ")

    # Step 1: Use the Unrestricted Orchestrator to delegate
    print(f"🧠 Orchestrating via llama2-uncensored...")
    routing_prompt = f"""
    Analyze this task: "{user_input}"
    Which specialty does this fall into: coding, logic, creative, or extraction?
    Respond with ONLY the category name.
    """
    category = await call_ollama("llama2-uncensored:latest", routing_prompt)
    category = category.strip().lower()

    # Fallback to unrestricted if it fails to categorize
    target_model = SPECIALISTS.get(category, SPECIALISTS["unrestricted"])
    
    print(f"🎯 Delegation: Sending task to {target_model}")

    # Step 2: Run the specific specialist
    final_output = await call_ollama(target_model, user_input)
    print(f"\n--- FINAL OUTPUT ({target_model}) ---\n")
    print(final_output)

if __name__ == "__main__":
    asyncio.run(main())
