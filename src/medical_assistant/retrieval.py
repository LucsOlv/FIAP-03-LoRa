from __future__ import annotations

import json
import re
import warnings
from contextlib import redirect_stderr
from functools import lru_cache
from io import StringIO
from pathlib import Path
from typing import Any

from medical_assistant.schemas import Source

VECTOR_STORE_MANIFEST = "protocol_index_manifest.json"


def _terms(value: str) -> set[str]:
    return {term for term in re.findall(r"\w+", value.lower()) if len(term) > 3}


def _score(query: str, title: str, text: str) -> int:
    terms = _terms(query)
    title_terms = _terms(title)
    haystack = text.lower()
    title_score = sum(3 for term in terms if term in title_terms)
    body_score = sum(1 for term in terms if term in haystack)
    phrase_score = 5 if query.lower() in haystack else 0
    return title_score + body_score + phrase_score


def _excerpt(text: str, limit: int = 500) -> str:
    return " ".join(text.strip().split())[:limit]


@lru_cache(maxsize=4)
def _protocol_documents_cached(protocols_path: str) -> tuple[tuple[str, str, str], ...]:
    documents: list[dict[str, Any]] = []
    for path in sorted(Path(protocols_path).glob("*.md")):
        text = path.read_text(encoding="utf-8")
        title = path.stem.replace("_", " ").title()
        documents.append({"title": title, "path": str(path), "text": text})
    return tuple((doc["title"], doc["path"], doc["text"]) for doc in documents)


def _protocol_documents(protocols_path: Path) -> list[dict[str, Any]]:
    documents = []
    for title, path, text in _protocol_documents_cached(str(protocols_path)):
        documents.append({"title": title, "path": path, "text": text})
    return documents


def retrieve_sources_lexical(protocols_path: Path, query: str, limit: int = 900) -> list[Source]:
    docs: list[tuple[int, Source]] = []
    for doc in _protocol_documents(protocols_path):
        score = _score(query, doc["title"], doc["text"])
        docs.append(
            (
                score,
                Source(
                    title=doc["title"],
                    path=doc["path"],
                    excerpt=_excerpt(doc["text"]),
                    score=float(score),
                ),
            )
        )
    docs.sort(key=lambda item: item[0], reverse=True)
    ranked = [source for score, source in docs[:limit] if score > 0] or [
        source for _, source in docs[:1]
    ]
    for rank, source in enumerate(ranked, start=1):
        source.rank = rank
    return ranked


@lru_cache(maxsize=2)
def _load_chroma_store(vector_store_path: str, embedding_model: str):  # type: ignore[no-untyped-def]
    try:
        from langchain_chroma import Chroma
    except Exception:
        try:
            from langchain_community.vectorstores import Chroma
        except Exception:
            return None

    try:
        from langchain_huggingface import HuggingFaceEmbeddings
    except Exception:
        try:
            from langchain_community.embeddings import HuggingFaceEmbeddings
        except Exception:
            return None

    manifest_path = Path(vector_store_path) / VECTOR_STORE_MANIFEST
    if not manifest_path.exists():
        return None

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        with redirect_stderr(StringIO()):
            embeddings = HuggingFaceEmbeddings(
                model_name=embedding_model,
                model_kwargs={"local_files_only": True},
            )
            return Chroma(
                collection_name="medical_protocols",
                embedding_function=embeddings,
                persist_directory=vector_store_path,
            )


def _retrieve_sources_chroma(
    vector_store_path: Path,
    query: str,
    embedding_model: str,
    limit: int,
) -> list[Source]:
    try:
        store = _load_chroma_store(str(vector_store_path), embedding_model)
        if store is None:
            return []
        results = store.similarity_search_with_relevance_scores(query, k=max(limit * 4, limit))
    except Exception:
        return []

    sources: list[Source] = []
    seen_paths: set[str] = set()
    for document, score in results:
        metadata = document.metadata or {}
        path = str(metadata.get("path") or "")
        if path in seen_paths:
            continue
        seen_paths.add(path)
        sources.append(
            Source(
                title=str(metadata.get("title") or "Protocolo"),
                path=path,
                excerpt=_excerpt(document.page_content),
                score=float(score),
                rank=len(sources) + 1,
            )
        )
        if len(sources) >= limit:
            break
    return sources


def retrieve_sources(
    protocols_path: Path,
    query: str,
    limit: int = 3,
    vector_store_path: Path | None = None,
    embedding_model: str | None = None,
) -> list[Source]:
    if vector_store_path and embedding_model:
        sources = _retrieve_sources_chroma(vector_store_path, query, embedding_model, limit)
        if sources:
            return sources
    return retrieve_sources_lexical(protocols_path, query, limit=limit)


def index_protocols(
    protocols_path: Path,
    vector_store_path: Path,
    embedding_model: str,
) -> dict[str, Any]:
    documents = _protocol_documents(protocols_path)
    vector_store_path.mkdir(parents=True, exist_ok=True)
    manifest = {
        "embedding_model": embedding_model,
        "document_count": len(documents),
        "documents": [{"title": doc["title"], "path": doc["path"]} for doc in documents],
        "backend": "lexical-marker",
    }

    try:
        from langchain_core.documents import Document
    except Exception:
        Document = None  # type: ignore[assignment]

    try:
        from langchain_huggingface import HuggingFaceEmbeddings
    except Exception:
        try:
            from langchain_community.embeddings import HuggingFaceEmbeddings
        except Exception:
            HuggingFaceEmbeddings = None  # type: ignore[assignment]

    try:
        from langchain_chroma import Chroma
    except Exception:
        try:
            from langchain_community.vectorstores import Chroma
        except Exception:
            Chroma = None  # type: ignore[assignment]

    if Document and HuggingFaceEmbeddings and Chroma and documents:
        try:
            langchain_docs = [
                Document(
                    page_content=doc["text"],
                    metadata={"title": doc["title"], "path": doc["path"]},
                )
                for doc in documents
            ]
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                embeddings = HuggingFaceEmbeddings(model_name=embedding_model)
                Chroma.from_documents(
                    langchain_docs,
                    embeddings,
                    collection_name="medical_protocols",
                    persist_directory=str(vector_store_path),
                )
            manifest["backend"] = "chroma"
        except Exception as exc:
            manifest["backend"] = "lexical-marker"
            manifest["index_error"] = str(exc)

    manifest_path = vector_store_path / VECTOR_STORE_MANIFEST
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest
