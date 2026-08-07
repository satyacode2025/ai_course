import sys
import traceback
from contextlib import asynccontextmanager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from pipeline import RAGPipeline

# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------

class QueryRequest(BaseModel):
    question: str

class SourceRef(BaseModel):
    file: str
    chunk_index: int
    preview: str  # first 120 chars of the chunk

class QueryResponse(BaseModel):
    answer: str
    sources: list[SourceRef]

class ReindexResponse(BaseModel):
    status: str
    chunk_count: int

# ---------------------------------------------------------------------------
# App lifecycle
# ---------------------------------------------------------------------------

pipeline: RAGPipeline | None = None

def check_gpu_available() -> bool:
    """Check if CUDA GPU acceleration is available on system."""
    try:
        import subprocess
        res = subprocess.run(["nvidia-smi"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return res.returncode == 0
    except Exception:
        return False

@asynccontextmanager
async def lifespan(app: FastAPI):
    global pipeline
    gpu_available = check_gpu_available()
    num_gpu = None if gpu_available else 0
    print(f"🖥️ RAG Backend hardware mode: {'GPU (CUDA)' if gpu_available else 'CPU (Fallback)'}")
    
    # Try initializing pipeline with installed model, fallback to lightweight model if needed
    chat_model = "gemma3:1b"  # lightweight default matching installed Ollama models
    
    docs_dir = Path(__file__).parent.parent / "docs"
    db_dir = Path(__file__).parent.parent / "chroma_db"

    pipeline = RAGPipeline(
        embed_model="nomic-embed-text",
        chat_model=chat_model,
        persist_directory=str(db_dir),
        num_gpu=num_gpu,
    )

    if pipeline._vector_store.count == 0 and docs_dir.exists():
        print("💡 Vector store is empty. Performing initial document ingestion...")
        pipeline.ingest(sorted(docs_dir.glob("**/*.*")))

    yield
    pipeline = None

app = FastAPI(title="Hippo RAG API", lifespan=lifespan)

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    print("\n" + "="*50)
    print(f"❌ Backend Exception caught on {request.method} {request.url}:")
    traceback.print_exc()
    print("="*50 + "\n", flush=True)
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc)}
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5001",
        "http://localhost",
        "https://localhost",
        "file://",                    # Electron file:// protocol
        "*"
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/health")
async def health():
    return {"status": "ok", "chunk_count": pipeline._vector_store.count if pipeline else 0}

@app.post("/query", response_model=QueryResponse)
async def query(req: QueryRequest):
    try:
        if not pipeline:
            raise RuntimeError("RAG Pipeline is not initialized")
        answer = pipeline.query(req.question)
        retrieved = pipeline._retriever.retrieve(req.question)
        sources = [
            SourceRef(
                file=Path(doc.metadata.get("source", "unknown")).name,
                chunk_index=doc.metadata.get("chunk_index", 0),
                preview=doc.page_content[:120],
            )
            for doc in retrieved
        ]
        return QueryResponse(answer=answer, sources=sources)
    except Exception as e:
        print(f"\n❌ Error in /query: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/reindex", response_model=ReindexResponse)
async def reindex():
    try:
        if not pipeline:
            raise RuntimeError("RAG Pipeline is not initialized")
        docs_dir = Path(__file__).parent.parent / "docs"
        pipeline.ingest(sorted(docs_dir.glob("**/*.*")))
        return ReindexResponse(status="ok", chunk_count=pipeline._vector_store.count)
    except Exception as e:
        print(f"\n❌ Error in /reindex: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False)
