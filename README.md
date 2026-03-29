# 📄 Document-Based AI Chatbot — RAG-Powered Assistant

A **Retrieval-Augmented Generation (RAG)** chatbot built with **Python** and **Flask**. Upload documents (PDF, DOCX, TXT) and ask natural-language questions — the chatbot retrieves relevant passages using vector similarity search and generates accurate, context-aware answers using Google's Gemini LLM.

---

## Tech Stack

| Component | Technology |
|---|---|
| **Backend** | Python 3.11+, Flask |
| **LLM** | Google Gemini API (`gemini-2.5-flash`) |
| **Embeddings** | Google Gemini Embedding (`gemini-embedding-001`) |
| **Vector Store** | ChromaDB (local, no server needed) |
| **Orchestration** | LangChain |
| **Document Parsing** | PyPDF, python-docx |
| **Frontend** | HTML, CSS, JavaScript |

---

## Architecture

```
┌──────────┐    ┌──────────────┐    ┌───────────────┐
│  User    │───▶│  Flask API   │───▶│  LangChain    │
│  Browser │◀───│  (app.py)    │◀───│  RAG Chain    │
└──────────┘    └──────┬───────┘    └───────┬───────┘
                       │                    │
                ┌──────▼───────┐    ┌───────▼───────┐
                │   ChromaDB   │    │ Google Gemini │
                │ Vector Store │    │  LLM + Embed  │
                └──────────────┘    └───────────────┘
```

**How RAG Works:**
1. **Upload** — Documents are split into chunks (1000 chars, 200 overlap) and converted to vector embeddings using Gemini Embedding API
2. **Store** — Embeddings are stored in ChromaDB (local vector database)
3. **Query** — User's question is embedded and matched against stored chunks via cosine similarity
4. **Generate** — Top 4 matching chunks are sent as context to Gemini LLM, which generates a natural-language answer

---

## Prerequisites

- **Python 3.11+** — [Download](https://www.python.org/downloads/)
- **Google Gemini API Key** (free) — [Get it here](https://aistudio.google.com/apikey)
- **pip** (comes with Python)
- **Git** (for cloning)

---

## Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/Vibhaaaaraooo/-Document-Based-AI-Chatbot.git
cd -Document-Based-AI-Chatbot
```

### 2. Create Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

This installs: Flask, LangChain, ChromaDB, Google Gemini SDK, PyPDF, python-docx, and all sub-dependencies.

### 4. Configure API Key

```bash
# Windows
copy .env.example .env

# macOS / Linux
cp .env.example .env
```

Open `.env` and replace the placeholder with your actual Gemini API key:

```env
GOOGLE_API_KEY=your-actual-gemini-api-key
GEMINI_MODEL=gemini-2.5-flash
```

> **How to get a free API key:**  
> 1. Go to [Google AI Studio](https://aistudio.google.com/apikey)  
> 2. Click **"Create API Key"**  
> 3. Select the default project  
> 4. Copy the key  

### 5. Run the Application

```bash
python app.py
```

Open **http://localhost:5000** in your browser.

---

## Usage

1. **Upload** — Click "Upload Document" in the sidebar and select a PDF, DOCX, or TXT file
2. **Wait** — The document is chunked, embedded, and indexed (status shown in sidebar)
3. **Ask** — Type any question about the document in the chat input
4. **Read** — The chatbot responds with an answer and lists the source file(s)
5. **Continue** — Ask follow-up questions; the chatbot remembers the last 5 exchanges
6. **Reset** — Use "Reset Chat" to clear history, or "Clear All Documents" to start over

---

## API Endpoints

| Method | Route | Description |
|---|---|---|
| `GET` | `/` | Serves the chat UI |
| `POST` | `/api/upload` | Upload and index a document (multipart form, field: `file`) |
| `POST` | `/api/ask` | Ask a question — body: `{"question": "..."}` |
| `GET` | `/api/documents` | List uploaded files and total chunk count |
| `POST` | `/api/clear` | Delete all documents, vectors, and chat history |
| `POST` | `/api/reset-chat` | Clear conversation history only (documents remain) |

---

## Project Structure

```
├── app.py              # Flask application — routes, session management
├── rag_engine.py       # RAG pipeline — document loading, chunking, embedding, retrieval, LLM
├── requirements.txt    # Python dependencies (pinned versions)
├── .env.example        # Environment variable template
├── .gitignore          # Git ignore rules
├── README.md           # Project documentation
├── templates/
│   └── index.html      # Chat UI (Jinja2 template)
├── static/
│   ├── style.css       # Dark-themed responsive styling
│   └── script.js       # Frontend logic (upload, chat, API calls)
├── uploads/            # Uploaded documents (auto-created, gitignored)
└── chroma_db/          # ChromaDB vector store persistence (auto-created, gitignored)
```

---

## Configuration

| Variable | Default | Description |
|---|---|---|
| `GOOGLE_API_KEY` | *(required)* | Your Google Gemini API key — [get free](https://aistudio.google.com/apikey) |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model for answer generation |
| `FLASK_SECRET_KEY` | auto-generated | Flask session secret key |

---

## Supported File Types

| Format | Extension | Parser |
|---|---|---|
| PDF | `.pdf` | PyPDF |
| Word Document | `.docx` | python-docx |
| Plain Text | `.txt` | Built-in (UTF-8) |

---

## Key Design Decisions

- **ChromaDB** instead of Milvus — runs entirely in-process with zero server setup; data persists to disk automatically
- **Google Gemini** instead of OpenAI GPT-4 — free API tier with generous limits; `gemini-2.5-flash` provides fast, high-quality responses
- **LangChain ConversationalRetrievalChain** — handles the full RAG workflow: question condensing, retrieval, and answer generation with chat history
- **Conversation memory** — keeps the last 5 exchanges so follow-up questions work naturally
- **Chunking strategy** — 1000-character chunks with 200-character overlap ensures context isn't lost at boundaries

---

## Troubleshooting

| Issue | Solution |
|---|---|
| `GOOGLE_API_KEY` not found | Make sure `.env` file exists and contains your key |
| 429 quota error | Wait 1 minute and retry; or switch `GEMINI_MODEL` to `gemini-2.5-flash-lite` in `.env` |
| Embedding model not found | Ensure `langchain-google-genai` is up to date: `pip install --upgrade langchain-google-genai` |
| Port 5000 in use | Kill the other process or change the port in `app.py` |
| Import errors | Activate your venv first: `venv\Scripts\activate` (Windows) |
| Empty responses | Make sure you uploaded a document before asking questions |
