# 💜 Emotional Support Chatbot
### OpenAImer Track B — AI in Mental Health and Emotional Support

A conversational AI that detects **implicit emotional distress** and responds with hyper-personalized, non-generic replies. Built entirely through prompt engineering + dual RAG — no fine-tuning.

---

## ✨ What Makes This Different

Most chatbots respond to what you *say*. This one responds to what you *mean*.

- **Signal Detection** — a hidden Chain-of-Thought step identifies masked distress, avoidance, sarcasm, or emotional numbing *before* generating a response
- **Dual RAG** — retrieves from both a therapist knowledge base (CounselChat) and a personal memory store per session
- **Mirror & Probe** — mirrors your exact words, names the emotion you didn't say, ends with one precise question. Zero platitudes.
- **Safety First** — crisis keywords bypass the LLM entirely and return a hardcoded escalation with helplines

---

## 🗂️ Project Structure

```
TherapyBot/
├── app.py              # Streamlit UI — run this to start
├── pipeline.py         # Main orchestration: safety → RAG → LLM → memory
├── system_prompt.py    # System prompt with CoT rules + 6 gold examples
├── therapist_rag.py    # ChromaDB therapist knowledge base (read)
├── memory.py           # ChromaDB personal memory per session (read/write)
├── safety.py           # Crisis keyword detection (runs before everything)
├── ingest.py           # One-time setup: loads CounselChat → ChromaDB
├── requirements.txt    # Python dependencies
└── .env                # Your API key (not committed to git)
```

---

## ⚡ Quick Start

### 1. Clone & Enter the Project
```bash
git clone https://github.com/UNKNOWNAR/TherapyBot.git
cd TherapyBot
```

### 2. Create a Virtual Environment
```bash
py -m venv venv

# Windows
.\venv\Scripts\activate

# Mac/Linux
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Set Up Your API Key
Create a `.env` file in the project root:
```
GOOGLE_API_KEY=your_google_ai_studio_key_here
```
Get your key from [Google AI Studio](https://aistudio.google.com/app/apikey).

### 5. Run the One-Time Ingestion (builds the vector database)
> ⚠️ Only do this once. It downloads CounselChat from HuggingFace and embeds ~2,700 therapist responses into ChromaDB. Takes ~5–10 minutes.

```bash
py ingest.py
```

When done, you'll see:
```
Total chunks in therapist_kb: 4933
Saved 6 gold examples to gold_examples.json
```

### 6. Launch the App
```bash
streamlit run app.py
```

Open `http://localhost:8501` in your browser. That's it!

---

## 🏗️ How It Works

Every message goes through this pipeline:

```
User Message
     │
     ▼
┌─────────────┐
│ Safety Check │  ← Crisis keywords? → Return hardcoded helpline response
└─────────────┘
     │ (no crisis)
     ▼
┌──────────────────────────┐
│ Dual RAG Retrieval       │
│  • therapist_kb (static) │  ← top-3 real therapist responses by cosine similarity
│  • personal_memory       │  ← top-3 memories from this session
└──────────────────────────┘
     │
     ▼
┌─────────────────────────────────────────┐
│ System Prompt + Full Conversation History│
│  • Hidden CoT: [SIGNAL: type | reason]  │
│  • Mirror & Probe rules enforced        │
│  • 6 official gold examples as few-shot │
└─────────────────────────────────────────┘
     │
     ▼
┌──────────────────────┐
│ Gemini 2.5 Flash LLM │
└──────────────────────┘
     │
     ▼
┌──────────────────┐
│ Post-processing  │  ← Strip [SIGNAL] tag from visible response
└──────────────────┘
     │
     ▼
┌───────────────┐
│ Memory Store  │  ← Extract entities/emotions → save to personal_memory
└───────────────┘
     │
     ▼
  Response shown to user
```

---

## 🔧 Tech Stack

| Component | Technology |
|---|---|
| LLM | Gemini 2.5 Flash (Google AI Studio) |
| Orchestration | Python + LangChain |
| Vector DB | ChromaDB (local) |
| Embeddings | `all-MiniLM-L6-v2` (sentence-transformers) |
| Therapist Dataset | CounselChat (HuggingFace) |
| UI | Streamlit |

---

## 🛡️ Safety

Crisis keywords are detected **before** any LLM call. If triggered, the system skips RAG and Gemini entirely and returns a fixed response with helplines for India and international users.

Keywords monitored include: `"hurt myself"`, `"end it"`, `"suicide"`, `"want to die"`, and others. To view or extend the list, see `safety.py`.

---

## 🐛 Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: chromadb` | Run `pip install -r requirements.txt` inside the venv |
| `ModuleNotFoundError: langchain_text_splitters` | Run `pip install langchain-text-splitters` |
| `No module named 'langchain.text_splitter'` | Fixed in code — old import path, update LangChain |
| Gemini API error / auth failure | Check `.env` has `GOOGLE_API_KEY` set correctly |
| `chroma_db` folder missing | Run `py ingest.py` first before launching the app |
| `pip install .\requirements.txt` fails | Use `pip install -r .\requirements.txt` (note the `-r` flag) |

---

## 📝 Notes for Judges

- The **"Show Signal Detection"** toggle in the sidebar reveals the hidden `[SIGNAL]` CoT tag for each response — useful for evaluating emotional inference accuracy
- Each session gets its own isolated ChromaDB memory collection (by session ID)
- Click **"New Session"** in the sidebar to reset memory and start fresh
- The system prompt includes all 6 official Track B gold examples as few-shot context

---

*This is an AI companion, not a licensed therapist. If you are in crisis, please contact a mental health professional.*
