"""
Task 6 — Lexical Search Module (BM25).

Mặc định sử dụng BM25. Nếu dùng phương pháp khác (TF-IDF, Elasticsearch,
Weaviate BM25 built-in), hãy giải thích cơ chế trong buổi demo → +5 bonus.

Cài đặt:
    pip install rank-bm25
"""

import json
from pathlib import Path
import numpy as np
from rank_bm25 import BM25Okapi

from src.task4_chunking_indexing import VECTOR_STORE_FILE

CORPUS: list[dict] = []
BM25_INDEX = None


def get_corpus_and_index():
    """Tải corpus từ file JSON và xây dựng index BM25 một lần duy nhất (lazy loading)."""
    global CORPUS, BM25_INDEX
    if not CORPUS:
        if VECTOR_STORE_FILE.exists():
            CORPUS = json.loads(VECTOR_STORE_FILE.read_text(encoding="utf-8"))
        else:
            # Fallback tự sinh corpus
            from src.task4_chunking_indexing import load_documents, chunk_documents
            CORPUS = chunk_documents(load_documents())
            
        tokenized_corpus = [doc["content"].lower().split() for doc in CORPUS]
        BM25_INDEX = BM25Okapi(tokenized_corpus)
        
    return CORPUS, BM25_INDEX


def build_bm25_index(corpus: list[dict]):
    """
    Xây dựng BM25 index từ corpus.

    Args:
        corpus: List of {'content': str, 'metadata': dict}
    """
    tokenized_corpus = [doc["content"].lower().split() for doc in corpus]
    return BM25Okapi(tokenized_corpus)


def lexical_search(query: str, top_k: int = 10) -> list[dict]:
    """
    Tìm kiếm từ khóa sử dụng BM25.

    Args:
        query: Câu truy vấn
        top_k: Số lượng kết quả tối đa

    Returns:
        List of {
            'content': str,
            'score': float,      # BM25 score
            'metadata': dict
        }
        Sorted by score descending.
    """
    corpus, bm25 = get_corpus_and_index()
    if not corpus:
        return []

    tokenized_query = query.lower().split()
    scores = bm25.get_scores(tokenized_query)
    
    # Lấy top_k kết quả có điểm cao nhất
    top_indices = np.argsort(scores)[::-1]
    
    results = []
    for idx in top_indices:
        if len(results) >= top_k:
            break
        # Chỉ trả về các kết quả có điểm số > 0 (có khớp từ khóa)
        if scores[idx] > 0:
            results.append({
                "content": corpus[idx]["content"],
                "score": float(scores[idx]),
                "metadata": corpus[idx]["metadata"]
            })
            
    # Nếu không có kết quả nào > 0, trả về danh sách trống
    return results


if __name__ == "__main__":
    # Test
    results = lexical_search("Điều 248 tàng trữ trái phép chất ma tuý", top_k=5)
    for r in results:
        print(f"[{r['score']:.3f}] {r['content'][:100]}...")
