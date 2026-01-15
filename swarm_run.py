import asyncio
import aiohttp
import yaml
from pathlib import Path

async def call_model(session, config, prompt):
    url = f"{config['endpoint']}/api/generate"
    payload = {"model": config['model_name'], "prompt": prompt, "stream": False}
    try:
        async with session.post(url, json=payload, timeout=90) as resp:
            data = await resp.json()
            return f"✅ [{config['name']}]: {data['response'].strip()}"
    except Exception as e:
        return f"❌ [{config['name']}]: Error -> {str(e)}"

async def main():
    config_path = Path("~/.omnicommander/llms.yaml").expanduser()
    if not config_path.exists():
        print("❌ Error: llms.yaml not found. Run the setup commands first.")
        return

    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    prompt = input("Enter command for the Swarm: ")
    
    async with aiohttp.ClientSession() as session:
        tasks = [call_model(session, cfg, prompt) for cfg in config['llms']]
        print(f"\n📡 Broadcasting to {len(tasks)} local models simultaneously...\n")
        results = await asyncio.gather(*tasks)
        
        for res in results:
            print(res)
            print("-" * 40)

if __name__ == "__main__":
    asyncio.run(main())
