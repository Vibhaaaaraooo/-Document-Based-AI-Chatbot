import os
from flask import Flask, request, jsonify, render_template, session
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

import rag_engine

# Load .env from the same directory as this file
_env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
load_dotenv(_env_path, override=True)

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", os.urandom(32).hex())

UPLOAD_DIR = rag_engine.UPLOAD_DIR
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Store conversation memories per session (in-memory; resets on server restart)
_memories: dict = {}


def _get_memory():
    sid = session.get("sid")
    if not sid:
        sid = os.urandom(16).hex()
        session["sid"] = sid
    if sid not in _memories:
        _memories[sid] = rag_engine.create_memory()
    return _memories[sid]


# ── Pages ─────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


# ── API Endpoints ─────────────────────────────────────────────────────────────

@app.route("/api/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]
    if not file.filename:
        return jsonify({"error": "Empty filename"}), 400

    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in rag_engine.ALLOWED_EXTENSIONS:
        return jsonify({"error": f"Unsupported file type: {ext}. Allowed: {', '.join(rag_engine.ALLOWED_EXTENSIONS)}"}), 400

    filename = secure_filename(file.filename)
    filepath = os.path.join(UPLOAD_DIR, filename)
    file.save(filepath)

    try:
        chunk_count = rag_engine.ingest_document(filepath)
        return jsonify({
            "message": f"Uploaded and indexed '{filename}' ({chunk_count} chunks)",
            "filename": filename,
            "chunks": chunk_count,
        })
    except Exception as e:
        return jsonify({"error": f"Failed to process document: {str(e)}"}), 500


@app.route("/api/ask", methods=["POST"])
def ask():
    data = request.get_json(silent=True)
    if not data or not data.get("question"):
        return jsonify({"error": "No question provided"}), 400

    question = data["question"].strip()
    if not question:
        return jsonify({"error": "Question cannot be empty"}), 400

    doc_count = rag_engine.get_document_count()
    if doc_count == 0:
        return jsonify({"error": "No documents uploaded yet. Please upload a document first."}), 400

    try:
        memory = _get_memory()
        result = rag_engine.ask(question, memory)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": f"Failed to generate answer: {str(e)}"}), 500


@app.route("/api/documents", methods=["GET"])
def documents():
    files = []
    if os.path.exists(UPLOAD_DIR):
        files = [f for f in os.listdir(UPLOAD_DIR) if os.path.isfile(os.path.join(UPLOAD_DIR, f))]
    chunk_count = rag_engine.get_document_count()
    return jsonify({"files": files, "total_chunks": chunk_count})


@app.route("/api/clear", methods=["POST"])
def clear():
    rag_engine.clear_vectorstore()
    # Clear uploaded files
    if os.path.exists(UPLOAD_DIR):
        for f in os.listdir(UPLOAD_DIR):
            fpath = os.path.join(UPLOAD_DIR, f)
            if os.path.isfile(fpath):
                os.remove(fpath)
    # Reset session memory
    sid = session.get("sid")
    if sid and sid in _memories:
        del _memories[sid]
    return jsonify({"message": "All documents and chat history cleared."})


@app.route("/api/reset-chat", methods=["POST"])
def reset_chat():
    sid = session.get("sid")
    if sid and sid in _memories:
        del _memories[sid]
    return jsonify({"message": "Chat history cleared."})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
