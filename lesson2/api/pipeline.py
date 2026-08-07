from __future__ import annotations

import io
import re
import sys
import textwrap
from pathlib import Path
from typing import Generator

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.messages import HumanMessage, SystemMessage


class DocumentLoader:
    """Load text or PDF files and split them into overlapping chunks."""

    def __init__(self, chunk_size: int = 1000, overlap: int = 200):
        self.chunk_size = chunk_size
        self.overlap = overlap

    def load(self, path: str | Path) -> list[Document]:
        """Return a list of LangChain Documents for the given file."""
        path = Path(path)
        print(f"\n📄 [DocumentLoader] Reading file: {path}")
        text = self._read(path)
        raw_char_count = len(text)
        print(f"   Total raw character count: {raw_char_count}")
        chunks = list(self._chunk(text))
        print(f"   Total chunks created: {len(chunks)}")
        
        docs = []
        for i, chunk in enumerate(chunks):
            doc = Document(
                page_content=chunk,
                metadata={"source": str(path), "chunk_index": i},
            )
            docs.append(doc)
            preview = chunk[:100].replace("\n", " ")
            print(f"     - Chunk {i} ({len(chunk)} chars): {preview}...")
            
        return docs

    def load_directory(self, directory: str | Path, glob: str = "**/*.txt") -> list[Document]:
        """Recursively load all matching files in a directory."""
        dir_path = Path(directory)
        print(f"\n📂 [DocumentLoader] Scanning directory: {dir_path} (glob: '{glob}')")
        docs: list[Document] = []
        matching_files = list(dir_path.glob(glob))
        print(f"   Found {len(matching_files)} file(s) matching '{glob}'")
        for file in matching_files:
            docs.extend(self.load(file))
        return docs

    def _read(self, path: Path) -> str:
        if path.suffix.lower() == ".pdf":
            return self._read_pdf(path)
        return path.read_text(encoding="utf-8", errors="ignore")

    def _read_pdf(self, path: Path) -> str:
        from pypdf import PdfReader  # lazy import — optional dependency
        reader = PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    def _chunk(self, text: str) -> Generator[str, None, None]:
        # Normalise whitespace without destroying paragraph breaks
        text = re.sub(r" {2,}", " ", text)
        start = 0
        while start < len(text):
            end = start + self.chunk_size
            yield text[start:end].strip()
            start += self.chunk_size - self.overlap


class EmbeddingService:
    """Thin wrapper around OllamaEmbeddings to keep the pipeline model-agnostic."""

    def __init__(self, model: str = "nomic-embed-text", base_url: str = "http://localhost:11434", num_gpu: int | None = None):
        self.model = model
        kwargs = {"model": model, "base_url": base_url}
        if num_gpu is not None:
            kwargs["num_gpu"] = num_gpu
        self._embedder = OllamaEmbeddings(**kwargs)

    @property
    def embedder(self) -> OllamaEmbeddings:
        """Return the underlying LangChain-compatible embeddings object."""
        return self._embedder

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Embed a list of strings and return their vectors."""
        return self._embedder.embed_documents(texts)


class VectorStore:
    """ChromaDB-backed persistent vector store for document chunks."""

    def __init__(
        self,
        embedding_service: EmbeddingService,
        persist_directory: str = "./chroma_db",
        collection_name: str = "rag_documents",
    ):
        self._store = Chroma(
            collection_name=collection_name,
            embedding_function=embedding_service.embedder,
            persist_directory=persist_directory,
        )

    def ingest(self, documents: list[Document]) -> None:
        """Embed and store a list of document chunks. Safe to call incrementally."""
        print(f"\n📥 [VectorStore] Ingesting {len(documents)} document chunk(s)...")
        count_before = self.count
        print(f"   Collection chunk count before: {count_before}")
        self._store.add_documents(documents)
        count_after = self.count
        print(f"   Collection chunk count after: {count_after}")

    def similarity_search(self, query: str, k: int = 4) -> list[Document]:
        """Return the k most relevant chunks for a query string."""
        print(f"\n🔍 [VectorStore] Similarity search query: '{query}' (top_k={k})")
        results = self._store.similarity_search(query, k=k)
        print(f"   Retrieved {len(results)} matching chunk(s):")
        for idx, doc in enumerate(results, 1):
            source = Path(doc.metadata.get("source", "unknown")).name
            chunk_idx = doc.metadata.get("chunk_index", "N/A")
            snippet = doc.page_content[:120].replace("\n", " ")
            print(f"     Match {idx}: [Source: {source} | Chunk: {chunk_idx}]")
            print(f"     Snippet: {snippet}...")
        return results

    @property
    def count(self) -> int:
        """Total number of stored chunks."""
        return self._store._collection.count()


class Retriever:
    """Fetches the most relevant document chunks for a given query."""

    def __init__(self, vector_store: VectorStore, k: int = 4):
        self._store = vector_store
        self.k = k

    def retrieve(self, query: str) -> list[Document]:
        """Return top-k chunks most relevant to *query*."""
        return self._store.similarity_search(query, k=self.k)

    def format_context(self, documents: list[Document]) -> str:
        """Join retrieved chunks into a single context string for the prompt."""
        sections = []
        for i, doc in enumerate(documents, 1):
            source = Path(doc.metadata.get("source", "unknown")).name
            sections.append(f"[Source {i}: {source}]\n{doc.page_content}")
        context = "\n\n".join(sections)
        print(f"\n📝 [Retriever] Formatted Combined Context Block ({len(documents)} chunks):")
        print("-" * 50)
        print(context if context else "(Empty Context)")
        print("-" * 50)
        return context


SYSTEM_PROMPT_TEMPLATE = textwrap.dedent("""\
    You are a helpful assistant. Answer the user's question or explain the query/topic using ONLY the information
    provided in the context below. Be informative and concise.

    If the provided context does not contain relevant information about the question or topic, respond with:
    "I don't have enough information in the provided documents to answer that."

    Context:
    {context}
""")


class Generator:
    """Wraps a local Ollama chat model to produce answers from retrieved context."""

    def __init__(self, model: str = "gemma3:4b", base_url: str = "http://localhost:11434", num_gpu: int | None = None):
        kwargs = {"model": model, "base_url": base_url, "temperature": 0.1}
        if num_gpu is not None:
            kwargs["num_gpu"] = num_gpu
        self._llm = ChatOllama(**kwargs)

    def generate(self, query: str, context: str) -> str:
        """Return a grounded answer for *query* using the supplied *context*."""
        system_prompt = SYSTEM_PROMPT_TEMPLATE.format(context=context)
        print(f"\n🤖 [Generator] System Prompt sent to LLM:\n{'-'*50}\n{system_prompt}{'-'*50}")
        print(f"❓ [Generator] User Question sent to LLM: '{query}'")
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=query),
        ]
        response = self._llm.invoke(messages)
        print(f"💬 [Generator] LLM Response received:\n{'-'*50}\n{response.content}\n{'-'*50}")
        return response.content


class RAGPipeline:
    """Orchestrates the full Retrieval-Augmented Generation workflow."""

    def __init__(
        self,
        embed_model: str = "nomic-embed-text",
        chat_model: str = "gemma3:4b",
        persist_directory: str = "../chroma_db",
        chunk_size: int = 1000,
        overlap: int = 200,
        top_k: int = 4,
        num_gpu: int | None = None,
    ):
        persist_path = Path(persist_directory)
        if not persist_path.is_absolute():
            persist_directory = str((Path(__file__).parent.parent / persist_directory).resolve())

        self._loader = DocumentLoader(chunk_size=chunk_size, overlap=overlap)
        self._embedding_service = EmbeddingService(model=embed_model, num_gpu=num_gpu)
        self._vector_store = VectorStore(
            embedding_service=self._embedding_service,
            persist_directory=persist_directory,
        )
        self._retriever = Retriever(vector_store=self._vector_store, k=top_k)
        self._generator = Generator(model=chat_model, num_gpu=num_gpu)

    def ingest(self, paths: list[str | Path]) -> None:
        """Load, chunk, embed, and store all files in *paths*."""
        all_docs: list[Document] = []
        for path in paths:
            path_obj = Path(path)
            if path_obj.is_dir():
                docs = self._loader.load_directory(path_obj)
            else:
                docs = self._loader.load(path_obj)
            all_docs.extend(docs)
        self._vector_store.ingest(all_docs)
        print(f"\n✅ Total chunks in store: {self._vector_store.count}")

    def query(self, question: str, verbose: bool = True) -> str:
        """Retrieve relevant context and generate a grounded answer."""
        if verbose:
            print("\n" + "=" * 60)
            print("=== [1/3] RETRIEVAL ===")
            print("=" * 60)
        retrieved = self._retriever.retrieve(question)

        if verbose:
            print("\n" + "=" * 60)
            print("=== [2/3] CONTEXT FORMATTING ===")
            print("=" * 60)
        context = self._retriever.format_context(retrieved)

        if verbose:
            print("\n" + "=" * 60)
            print("=== [3/3] LLM GENERATION ===")
            print("=" * 60)
        answer = self._generator.generate(question, context)

        if verbose:
            print("\n" + "=" * 60)
            print("=== PIPELINE EXECUTION COMPLETE ===")
            print("=" * 60 + "\n")
        return answer

