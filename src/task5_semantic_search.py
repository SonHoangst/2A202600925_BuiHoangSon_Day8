"""
Task 5 — Semantic Search Module.

Viết module tìm kiếm ngữ nghĩa (dense retrieval) trên vector store.

Yêu cầu:
    - Input: query string + top_k
    - Output: danh sách chunks có score, sorted descending
    - Phải tương thích với embedding model và vector store ở Task 4
"""

import json
from pathlib import Path
import numpy as np
from sentence_transformers import SentenceTransformer
import weaviate

from src.task4_chunking_indexing import EMBEDDING_MODEL, VECTOR_STORE_FILE


def semantic_search(query: str, top_k: int = 10) -> list[dict]:
    """
    Tìm kiếm ngữ nghĩa sử dụng vector similarity.
    Có cơ chế fallback dùng cosine similarity trên JSON file nếu Weaviate không hoạt động.

    Args:
        query: Câu truy vấn
        top_k: Số lượng kết quả tối đa

    Returns:
        List of {
            'content': str,      # Nội dung chunk
            'score': float,      # Cosine similarity score
            'metadata': dict     # source, doc_type, chunk_index
        }
        Sorted by score descending.
    """
    # 1. Embed query
    model = SentenceTransformer(EMBEDDING_MODEL)
    query_embedding = model.encode(query).tolist()

    # 2. Thử tìm kiếm bằng Weaviate
    try:
        client = weaviate.connect_to_local()
        collection = client.collections.get("DrugLawDocs")
        
        # weaviate v4 query
        results = collection.query.near_vector(
            near_vector=query_embedding,
            limit=top_k,
            return_metadata=weaviate.classes.query.MetadataQuery(distance=True)
        )
        
        output = []
        for obj in results.objects:
            # Weaviate distance có thể là cosine distance (1 - similarity) hoặc distance khác tùy config
            # Ta quy về similarity score [0, 1]
            score = 1.0 - (obj.metadata.distance if obj.metadata.distance is not None else 0.0)
            output.append({
                "content": obj.properties["content"],
                "score": float(score),
                "metadata": {
                    "source": obj.properties["source"],
                    "type": obj.properties["doc_type"]
                }
            })
            
        client.close()
        # Sort descending
        output.sort(key=lambda x: x["score"], reverse=True)
        return output[:top_k]
        
    except Exception as e:
        print(f"Weaviate search unavailable ({e}). Falling back to local JSON search...")

    # 3. Fallback: Local JSON search bằng numpy
    if not VECTOR_STORE_FILE.exists():
        print(f"Error: Fallback JSON vector store file {VECTOR_STORE_FILE} does not exist.")
        return []

    try:
        chunks = json.loads(VECTOR_STORE_FILE.read_text(encoding="utf-8"))
        q_vec = np.array(query_embedding)
        
        results = []
        for chunk in chunks:
            if "embedding" not in chunk:
                continue
            c_vec = np.array(chunk["embedding"])
            
            # Tính Cosine Similarity
            dot_product = np.dot(q_vec, c_vec)
            norm_q = np.linalg.norm(q_vec)
            norm_c = np.linalg.norm(c_vec)
            
            if norm_q > 0 and norm_c > 0:
                score = dot_product / (norm_q * norm_c)
            else:
                score = 0.0
                
            results.append({
                "content": chunk["content"],
                "score": float(score),
                "metadata": chunk["metadata"]
            })
            
        # Sắp xếp giảm dần theo score
        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:top_k]
        
    except Exception as local_err:
        print(f"Local semantic search failed: {local_err}")
        return []


if __name__ == "__main__":
    # Test
    results = semantic_search("hình phạt cho tội tàng trữ ma tuý", top_k=5)
    for r in results:
         print(f"[{r['score']:.3f}] Source: {r['metadata']['source']} | {r['content'][:100]}...")
