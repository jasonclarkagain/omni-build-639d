import streamlit as st
import subprocess
import psutil
import os
import pandas as pd
from pathlib import Path

# --- CONFIG ---
PROJECT_DIR = Path("~/omnicommander_project").expanduser()
KB_DIR = Path("~/.omnicommander/knowledge_base").expanduser()
HISTORY_FILE = PROJECT_DIR / "build_history.csv"
INDEX_FILE = PROJECT_DIR / "indexed_folders.txt"
GEN_TOOL = PROJECT_DIR / "omni_tool.py"

st.set_page_config(page_title="OMNICOMMANDER IDAE", page_icon="🛡️", layout="wide")

# --- SIDEBAR (FIXED LOGIC) ---
with st.sidebar:
    st.title("🛡️ SWARM SYSTEM")
    
    st.subheader("Git Connectivity")
    try:
        res = subprocess.run(["gh", "auth", "status"], capture_output=True, text=True)
        if "Logged in to github.com" in res.stdout:
            st.success("GitHub: Connected")
        else:
            st.error("GitHub: Disconnected")
    except: st.error("GH CLI Missing")

    st.divider()
    
    st.subheader("Brain Selection")
    try:
        m_raw = subprocess.check_output(["ollama", "list"], text=True).split('\n')[1:]
        models = [line.split()[0] for line in m_raw if line.strip()]
    except: models = ["wizardlm2:7b"]
    
    model_a = st.selectbox("Primary Model:", models)
    model_b = st.selectbox("Battle Opponent (Optional):", ["None"] + models)

    st.divider()
    if st.button("🗑️ PURGE VRAM", use_container_width=True):
        subprocess.run(["pkill", "-f", "ollama serve"], capture_output=True)
        subprocess.Popen(["ollama", "serve"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        st.toast("VRAM Cleared.")

# --- MAIN UI ---
st.title("🛰️ OMNICOMMANDER IDAE")
tabs = st.tabs(["🚀 Orchestrator", "🧠 KB", "💻 Terminal", "📜 History", "📂 Indexer", "📥 Models"])

with tabs[0]:
    st.subheader("Swarm Orchestrator")
    task = st.text_area("Research Objective:", height=100)
    url_target = st.text_input("Scrape Target (URL):")
    
    if st.button("🚀 EXECUTE SWARM", use_container_width=True):
        if model_b == "None":
            with st.status("Executing...") as s:
                log_box = st.empty()
                cmd = ["python3", "omni_final.py", task, "--model", model_a]
                if url_target: cmd += ["--scrape", url_target]
                p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                logs = ""
                for line in iter(p.stdout.readline, ""):
                    logs += line
                    log_box.code(logs, language="bash")
                p.wait()
            st.rerun()
        else:
            # Battle Mode Logic
            c1, c2 = st.columns(2)
            for m, col in zip([model_a, model_b], [c1, c2]):
                with col:
                    st.write(f"⚔️ **{m}**")
                    st.info("Code generation in progress...")
                    subprocess.Popen(["python3", "omni_final.py", task, "--model", m])
            st.warning("Battle Mode: Test both results in the Terminal tab.")

with tabs[1]:
    files = list(KB_DIR.glob("*.py"))
    if files:
        sel = st.selectbox("View Lesson", [f.name for f in files])
        st.code((KB_DIR / sel).read_text(), language='python')

with tabs[2]:
    cmd_in = st.text_input("Run Command:", value=f"python3 {GEN_TOOL}")
    if st.button("📟 RUN"):
        p = subprocess.Popen(cmd_in, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        out_area = st.empty()
        out = ""
        for line in iter(p.stdout.readline, ""):
            out += line
            out_area.code(out, language="bash")

with tabs[3]:
    if HISTORY_FILE.exists():
        df = pd.read_csv(HISTORY_FILE)
        st.dataframe(df[::-1], column_config={"GitHub URL": st.column_config.LinkColumn()}, hide_index=True, use_container_width=True)

with tabs[4]:
    st.subheader("Manage Swarm Intelligence Index")
    f_path = st.text_input("New SSD Folder Path:")
    if st.button("➕ Add Folder"):
        if os.path.exists(f_path):
            with open(INDEX_FILE, "a") as f: f.write(f"\n{f_path}")
            st.success("Folder Indexed.")
        else: st.error("Path Invalid.")

with tabs[5]:
    st.subheader("Model Manager")
    m_pull = st.text_input("New Model to Pull:")
    if st.button("📥 Download"):
        st.info(f"Pulling {m_pull}...")
        subprocess.run(["ollama", "pull", m_pull])
        st.success("Complete.")
        st.rerun()
