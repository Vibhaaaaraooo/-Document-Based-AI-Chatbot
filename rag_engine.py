import os
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.chains import ConversationalRetrievalChain
from langchain.memory import ConversationBufferWindowMemory
from langchain_community.document_loaders import PyPDFLoader, Docx2txtLoader, TextLoader


CHROMA_DIR = os.path.join(os.path.dirname(__file__), "chroma_db")
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}

# Text splitter config
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200


def get_embeddings():
    return GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")


def get_llm():
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    return ChatGoogleGenerativeAI(model=model, temperature=0.3)


def get_vectorstore():
    return Chroma(
        collection_name="documents",
        embedding_function=get_embeddings(),
        persist_directory=CHROMA_DIR,
    )


def load_document(file_path: str):
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".pdf":
        loader = PyPDFLoader(file_path)
    elif ext == ".docx":
        loader = Docx2txtLoader(file_path)
    elif ext == ".txt":
        loader = TextLoader(file_path, encoding="utf-8")
    else:
        raise ValueError(f"Unsupported file type: {ext}")
    return loader.load()


def ingest_document(file_path: str):
    """Load a document, split it into chunks, and store in ChromaDB."""
    documents = load_document(file_path)

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_documents(documents)

    if not chunks:
        return 0

    vectorstore = get_vectorstore()
    vectorstore.add_documents(chunks)
    return len(chunks)


def build_chain(chat_history_memory: ConversationBufferWindowMemory):
    """Build a conversational retrieval chain."""
    vectorstore = get_vectorstore()
    retriever = vectorstore.as_retriever(
        search_type="similarity",
        search_kwargs={"k": 4},
    )

    chain = ConversationalRetrievalChain.from_llm(
        llm=get_llm(),
        retriever=retriever,
        memory=chat_history_memory,
        return_source_documents=True,
        verbose=False,
    )
    return chain


def create_memory():
    """Create a conversation memory that keeps the last 5 exchanges."""
    return ConversationBufferWindowMemory(
        memory_key="chat_history",
        return_messages=True,
        output_key="answer",
        k=5,
    )


def ask(question: str, memory: ConversationBufferWindowMemory):
    """Ask a question against the ingested documents."""
    chain = build_chain(memory)
    result = chain.invoke({"question": question})

    source_docs = result.get("source_documents", [])
    sources = []
    seen = set()
    for doc in source_docs:
        src = doc.metadata.get("source", "Unknown")
        src = os.path.basename(src)
        if src not in seen:
            seen.add(src)
            sources.append(src)

    return {
        "answer": result["answer"],
        "sources": sources,
    }


def get_document_count():
    """Return how many document chunks are stored."""
    try:
        vectorstore = get_vectorstore()
        collection = vectorstore._collection
        return collection.count()
    except Exception:
        return 0


def clear_vectorstore():
    """Delete all documents from the vector store."""
    import shutil
    if os.path.exists(CHROMA_DIR):
        shutil.rmtree(CHROMA_DIR)
