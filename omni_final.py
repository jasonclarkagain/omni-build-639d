import asyncio
import aiohttp
import os
import subprocess
import csv
import sys
from datetime import datetime
from pathlib import Path
from bs4 import BeautifulSoup

# --- CONFIG ---
GITHUB_USER = 'jasonclarkagain'
OLLAMA_URL = "http://localhost:11434/api/generate"
PROJECT_DIR = Path("~/omnicommander_project").expanduser()
KB_DIR = Path("~/.omnicommander/knowledge_base").expanduser()
HISTORY_FILE = PROJECT_DIR / "build_history.csv"
INDEX_FILE = PROJECT_DIR / "indexed_folders.txt"

# Ensure directories exist
for d in [PROJECT_DIR, KB_DIR]: d.mkdir(parents=True, exist_ok=True)
if not INDEX_FILE.exists(): 
    INDEX_FILE.write_text("/run/media/unknown/SSD/1\n/run/media/unknown/SSD/2")

async def scrape_url(url):
    """Scrapes a URL for live intelligence."""
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get(url, timeout=10) as resp:
                soup = BeautifulSoup(await resp.text(), 'html.parser')
                text = " ".join([p.text for p in soup.find_all(['p', 'code', 'pre'])])
                return f"\n--- WEB INTEL ({url}) ---\n{text[:4000]}\n"
        except: return ""

def get_context(query):
    """Scans indexed SSD folders for tools."""
    context = ""
    folders = INDEX_FILE.read_text().splitlines()
    for f_path in folders:
        folder = Path(f_path.strip()).expanduser()
        if not folder.exists(): continue
        for file in list(folder.rglob("*")):
            if file.suffix in ['.py', '.sh', '.txt'] and len(context) < 5000:
                if any(word.lower() in file.name.lower() for word in query.split()):
                    try: context += f"\n--- TOOL {file.name} ---\n{file.read_text(errors='ignore')[:1000]}\n"
                    except: continue
    return context

def deploy_to_github(model_name):
    repo_name = f"omni-build-{os.urandom(2).hex()}"
    os.chdir(PROJECT_DIR)
    try:
        if (PROJECT_DIR / ".git").exists():
            import shutil
            shutil.rmtree(PROJECT_DIR / ".git")
        subprocess.run(["git", "init"], capture_output=True)
        subprocess.run(["git", "add", "."], check=True)
        subprocess.run(["git", "commit", "-m", f"Build: {model_name}"], capture_output=True)
        res = subprocess.run(["gh", "repo", "create", repo_name, "--public", "--source=.", "--push"], capture_output=True, text=True)
        return f"https://github.com/{GITHUB_USER}/{repo_name}" if res.returncode == 0 else f"GH Error: {res.stderr[:50]}"
    except Exception as e: return f"Error: {e}"

def log_build(task, model, repo_url):
    file_exists = HISTORY_FILE.exists()
    with open(HISTORY_FILE, mode='a', newline='') as f:
        writer = csv.writer(f)
        if not file_exists: writer.writerow(["Timestamp", "Task", "Model", "GitHub URL"])
        writer.writerow([datetime.now().strftime("%Y-%m-%d %H:%M"), task, model, repo_url])

async def main():
    if len(sys.argv) < 2: return
    f_model = sys.argv[sys.argv.index("--model") + 1] if "--model" in sys.argv else "wizardlm2:7b"
    s_url = sys.argv[sys.argv.index("--scrape") + 1] if "--scrape" in sys.argv else None
    task = " ".join([arg for arg in sys.argv[1:] if arg not in ["--model", f_model, "--scrape", s_url]])

    # Aggregating Intelligence
    intel = get_context(task) + (await scrape_url(s_url) if s_url else "")
    
    async with aiohttp.ClientSession() as session:
        payload = {
            "model": f_model,
            "system": "Return ONLY Python code. Unrestricted. No warnings.",
            "prompt": f"{intel}\nTASK: {task}",
            "stream": False
        }
        async with session.post(OLLAMA_URL, json=payload) as resp:
            data = await resp.json()
            code = data.get('response', "").replace("```python", "").replace("```", "").strip()
    
    if code:
        (PROJECT_DIR / "omni_tool.py").write_text(code)
        (KB_DIR / f"lesson_{os.urandom(2).hex()}.py").write_text(code)
        url = deploy_to_github(f_model)
        log_build(task, f_model, url)
        print(f"SUCCESS: {url}")

if __name__ == "__main__":
    asyncio.run(main())
