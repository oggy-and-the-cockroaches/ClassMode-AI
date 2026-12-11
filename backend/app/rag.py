from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any

import fitz  # PyMuPDF

from . import db

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> str:
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    pages: list[str] = []
    try:
        for page_num, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            if text:
                pages.append(f"[Page {page_num}]\n{text}")
    finally:
        doc.close()
    return "\n\n".join(pages)


def chunk_text(text: str, chunk_size: int = 550, overlap: int = 90) -> list[str]:
    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]

    chunks: list[str] = []
    start = 0
    while start < len(cleaned):
        end = min(len(cleaned), start + chunk_size)
        if end < len(cleaned):
            space = cleaned.rfind(" ", start + chunk_size // 2, end)
            if space != -1:
                end = space
        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(cleaned):
            break
        start = max(end - overlap, start + 1)
    return chunks


def index_pdf(pdf_bytes: bytes, filename: str, subject: str) -> dict[str, Any]:
    raw_text = extract_text_from_pdf_bytes(pdf_bytes)
    chunks = chunk_text(raw_text)
    if not chunks:
        return {"filename": filename, "subject": subject, "chunks_indexed": 0, "chars": 0}
    count = db.insert_rag_chunks(
        source_type="pdf",
        source_name=filename,
        subject=subject,
        chunks=chunks,
    )
    return {
        "filename": filename,
        "subject": subject,
        "chunks_indexed": count,
        "chars": len(raw_text),
    }


def index_lecture_notes(subject: str, title: str, content: str) -> int:
    chunks = chunk_text(content, chunk_size=500, overlap=75)
    if not chunks:
        return 0
    return db.insert_rag_chunks(
        source_type="lecture",
        source_name=title,
        subject=subject,
        chunks=chunks,
    )


def _tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


def retrieve_relevant_chunks(
    query: str,
    subject: str | None = None,
    top_k: int = 4,
) -> list[dict[str, Any]]:
    docs = db.list_rag_documents(subject=subject)
    if not docs and subject:
        docs = db.list_rag_documents(subject=None)
    if not docs:
        return []

    q_tokens = _tokenize(query)
    if not q_tokens:
        return docs[:top_k]

    doc_tokens_list = [_tokenize(d["content"] + " " + d["source_name"]) for d in docs]
    n_docs = len(docs)

    df: Counter[str] = Counter()
    for toks in doc_tokens_list:
        for t in set(toks):
            df[t] += 1

    def idf(term: str) -> float:
        return math.log((1 + n_docs) / (1 + df.get(term, 0))) + 1.0

    q_tf = Counter(q_tokens)
    q_vec = {t: (1 + math.log(c)) * idf(t) for t, c in q_tf.items()}
    q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0

    scored: list[tuple[float, dict[str, Any]]] = []
    for doc, toks in zip(docs, doc_tokens_list):
        if not toks:
            continue
        tf = Counter(toks)
        dot = 0.0
        d_sq = 0.0
        for t, c in tf.items():
            w = (1 + math.log(c)) * idf(t)
            d_sq += w * w
            if t in q_vec:
                dot += w * q_vec[t]
        d_norm = math.sqrt(d_sq) or 1.0
        score = dot / (q_norm * d_norm)
        scored.append((score, doc))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    results: list[dict[str, Any]] = []
    for score, doc in scored[:top_k]:
        results.append(
            {
                "source_type": doc["source_type"],
                "source_name": doc["source_name"],
                "subject": doc["subject"],
                "content": doc["content"],
                "score": round(score, 4),
            }
        )
    return results
