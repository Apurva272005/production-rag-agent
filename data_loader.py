import os
from pathlib import Path
from functools import lru_cache
from importlib.metadata import version
from threading import Lock
from time import monotonic
from typing import List, Dict, Any, Optional
from PIL import Image
import io

try:
    import pymupdf
    _HAS_PYMUPDF = True
except Exception:
    try:
        import fitz as pymupdf
        _HAS_PYMUPDF = True
    except Exception:
        _HAS_PYMUPDF = False

try:
    import pytesseract
    _HAS_PYTESSERACT = True
except Exception:
    _HAS_PYTESSERACT = False

try:
    from fastembed import TextEmbedding
    _HAS_FASTEMBED = True
except Exception:
    _HAS_FASTEMBED = False

EMBEDDING_NAME = "BAAI/bge-small-en-v1.5"
FASTEMBED_VERSION = "0.8.0"
EMBEDDING_REPOSITORY = "Qdrant/bge-small-en-v1.5-onnx-Q"
EMBEDDING_REVISION = "aa8f8b060edb00e03bfdd08813a2949946c8ba55"
EMBEDDING_VERSION = f"{EMBEDDING_NAME}@{EMBEDDING_REVISION}:fastembed-{FASTEMBED_VERSION}"
_embedding_model = None
_model_init_lock = Lock()
_model_retry_at = 0.0


class EmbeddingUnavailable(RuntimeError):
    pass


def get_embedding_model(*, allow_download: bool = True):
    global _embedding_model, _model_retry_at
    if _embedding_model is not None:
        return _embedding_model
    if not _HAS_FASTEMBED or monotonic() < _model_retry_at or not _model_init_lock.acquire(blocking=False):
        raise EmbeddingUnavailable("Pinned semantic model is unavailable")
    try:
        from huggingface_hub import snapshot_download

        if version("fastembed") != FASTEMBED_VERSION:
            raise ValueError("Unexpected FastEmbed version")
        path = snapshot_download(
            repo_id=EMBEDDING_REPOSITORY, revision=EMBEDDING_REVISION, token=False,
            local_files_only=not allow_download,
            cache_dir=Path(__file__).resolve().parent / ".cache" / "embeddings",
            allow_patterns=["*.json", "vocab.txt", "model_optimized.onnx"],
            etag_timeout=5,
        )
        _embedding_model = TextEmbedding(model_name=EMBEDDING_NAME, specific_model_path=path, local_files_only=True)
        return _embedding_model
    except Exception as exc:
        if allow_download:
            _model_retry_at = monotonic() + 60
        raise EmbeddingUnavailable("Could not load pinned semantic model") from exc
    finally:
        _model_init_lock.release()


def embed_texts(texts: List[str], *, allow_download: bool = True) -> List[List[float]]:
    if not texts:
        return []
    try:
        model = get_embedding_model(allow_download=allow_download)
        vectors = [vector.tolist() for vector in model.embed(texts, batch_size=64)]
        if len(vectors) != len(texts) or any(len(vector) != 384 for vector in vectors):
            raise ValueError("Unexpected embedding shape")
        return vectors
    except Exception as exc:
        raise EmbeddingUnavailable("Pinned semantic model could not embed the inputs") from exc


@lru_cache(maxsize=256)
def _cached_query(question: str) -> tuple[float, ...]:
    return tuple(embed_texts([question], allow_download=False)[0])


def embed_query(question: str) -> List[float]:
    return (list(_cached_query(question)) if len(question) <= 4096
            else embed_texts([question], allow_download=False)[0])


def _try_ocr_page_image(pil_img: Image.Image) -> str:
    """Run pytesseract on a PIL Image if available."""
    if not _HAS_PYTESSERACT:
        return ""
    try:
        text = pytesseract.image_to_string(pil_img)
        return text.strip()
    except Exception:
        return ""


def load_and_chunk_pdf_structured(
    pdf_path: str,
    chunk_size: int = 500,
    chunk_overlap: int = 50,
) -> List[Dict[str, Any]]:
    """Load PDF and split into structured chunks with page numbers and OCR tagging."""
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF file not found at path: {pdf_path}")
    if not 0 <= chunk_overlap < chunk_size:
        raise ValueError("Chunk overlap must be smaller than the chunk size")

    chunks_data: List[Dict[str, Any]] = []

    # 1. Primary Engine: PyMuPDF with per-page text & OCR fallback
    if _HAS_PYMUPDF:
        try:
            doc = pymupdf.open(pdf_path)
            for page_index in range(len(doc)):
                page_num = page_index + 1
                page = doc[page_index]
                text = page.get_text() or ""
                ocr_used = False

                # If text is nearly empty, try OCR on this page
                if len(text.strip()) < 40 and _HAS_PYTESSERACT:
                    try:
                        pix = page.get_pixmap(dpi=150)
                        pil_img = Image.open(io.BytesIO(pix.tobytes("png")))
                        ocr_text = _try_ocr_page_image(pil_img)
                        if len(ocr_text.strip()) > len(text.strip()):
                            text = ocr_text
                            ocr_used = True
                    except Exception:
                        pass

                # Clean UTF-8 surrogates
                clean_text = text.encode("utf-8", "ignore").decode("utf-8").strip()
                if not clean_text:
                    continue

                # Sliding window chunking per page
                start = 0
                while start < len(clean_text):
                    end = start + chunk_size
                    chunk = clean_text[start:end].strip()
                    if chunk:
                        chunks_data.append({
                            "text": chunk,
                            "page_number": page_num,
                            "ocr_used": ocr_used,
                        })
                    start = max(0, end - chunk_overlap)
                    if start >= len(clean_text) or end >= len(clean_text):
                        break

            doc.close()
            if chunks_data:
                return chunks_data
        except Exception:
            chunks_data.clear()

    # 2. PyPDF fallback
    try:
        from pypdf import PdfReader
        reader = PdfReader(pdf_path)
        for page_index, page in enumerate(reader.pages):
            page_num = page_index + 1
            txt = (page.extract_text() or "").encode("utf-8", "ignore").decode("utf-8").strip()
            if not txt:
                continue

            start = 0
            while start < len(txt):
                end = start + chunk_size
                chunk = txt[start:end].strip()
                if chunk:
                    chunks_data.append({
                        "text": chunk,
                        "page_number": page_num,
                        "ocr_used": False,
                    })
                start = max(0, end - chunk_overlap)
                if start >= len(txt) or end >= len(txt):
                    break
        return chunks_data
    except Exception:
        pass

    return []


def load_and_chunk_pdf(
    pdf_path: str,
    chunk_size: int = 500,
    chunk_overlap: int = 50,
) -> List[str]:
    """Backwards-compatible wrapper returning plain text chunks."""
    structured = load_and_chunk_pdf_structured(pdf_path, chunk_size, chunk_overlap)
    return [c["text"] for c in structured]
