"""
Task 4 — Chunking & Indexing vào Vector Store.

Hướng dẫn:
    1. Đọc toàn bộ markdown files từ data/standardized/
    2. Chọn 1 chunking strategy (giải thích lý do)
    3. Chọn 1 embedding model (giải thích lý do)
    4. Index vào vector store (Weaviate khuyến cáo)
"""

import json
from pathlib import Path
from langchain_text_splitters import RecursiveCharacterTextSplitter
from sentence_transformers import SentenceTransformer
import weaviate

STANDARDIZED_DIR = Path(__file__).parent.parent / "data" / "standardized"
VECTOR_STORE_FILE = Path(__file__).parent.parent / "data" / "vector_store.json"

# =============================================================================
# CONFIGURATION — Giải thích lựa chọn của bạn trong comment
# =============================================================================

# Lựa chọn Chunking Strategy:
# Sử dụng RecursiveCharacterTextSplitter vì đây là phương pháp phân tách văn bản an toàn nhất,
# giữ nguyên ngữ cảnh bằng cách phân tách theo cấp độ đoạn (\n\n), dòng (\n) rồi đến câu.
# CHUNK_SIZE được đặt là 500 ký tự (khoảng 100-120 từ tiếng Việt), giúp chunks vừa đủ ngắn để
# mô hình embedding nắm bắt ngữ nghĩa tốt nhất và vừa đủ dài để giữ ngữ cảnh.
# CHUNK_OVERLAP là 50 ký tự (10% của chunk size) để bảo toàn thông tin chuyển giao giữa các chunks.
CHUNK_SIZE = 500        
CHUNK_OVERLAP = 50      
CHUNKING_METHOD = "recursive"  

# Lựa chọn Embedding Model:
# Sử dụng 'sentence-transformers/all-MiniLM-L6-v2' vì đây là mô hình cực kỳ nhẹ (384 chiều, ~120MB),
# chạy local nhanh, ổn định trên CPU/GPU mà không phụ thuộc vào kết nối API bên ngoài.
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_DIM = 384

# Lựa chọn Vector Store:
# Sử dụng Weaviate. Nếu không kết nối được local Weaviate, sẽ tự động lưu và truy xuất qua file JSON
# (data/vector_store.json) làm cơ chế fallback đáng tin cậy.
VECTOR_STORE = "weaviate"  


# =============================================================================
# IMPLEMENTATION
# =============================================================================

def load_documents() -> list[dict]:
    """
    Đọc toàn bộ markdown files từ data/standardized/.

    Returns:
        List of {'content': str, 'metadata': {'source': str, 'type': str}}
    """
    documents = []
    if not STANDARDIZED_DIR.exists():
        print(f"Warning: Standardized directory {STANDARDIZED_DIR} does not exist.")
        return documents

    for md_file in STANDARDIZED_DIR.rglob("*.md"):
        if md_file.name.startswith("."):
            continue
        try:
            content = md_file.read_text(encoding="utf-8")
            doc_type = "legal" if "legal" in str(md_file.parent) else "news"
            documents.append({
                "content": content,
                "metadata": {"source": md_file.name, "type": doc_type}
            })
        except Exception as e:
            print(f"Error loading {md_file.name}: {e}")
            
    return documents


def chunk_documents(documents: list[dict]) -> list[dict]:
    """
    Chunk documents theo strategy đã chọn.

    Returns:
        List of {'content': str, 'metadata': dict} — mỗi item là 1 chunk
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""]
    )
    
    chunks = []
    for doc in documents:
        splits = splitter.split_text(doc["content"])
        for i, chunk_text in enumerate(splits):
            if not chunk_text.strip():
                continue
            chunks.append({
                "content": chunk_text,
                "metadata": {
                    "source": doc["metadata"]["source"],
                    "type": doc["metadata"]["type"],
                    "chunk_index": i
                }
            })
    return chunks


def embed_chunks(chunks: list[dict]) -> list[dict]:
    """
    Embed toàn bộ chunks bằng model đã chọn.

    Returns:
        Mỗi chunk dict được thêm key 'embedding': list[float]
    """
    if not chunks:
        return chunks
        
    print(f"Loading embedding model: {EMBEDDING_MODEL}")
    model = SentenceTransformer(EMBEDDING_MODEL)
    texts = [c["content"] for c in chunks]
    embeddings = model.encode(texts, show_progress_bar=True)
    
    for chunk, emb in zip(chunks, embeddings):
        chunk["embedding"] = emb.tolist()
        
    return chunks


def index_to_vectorstore(chunks: list[dict]):
    """
    Lưu chunks vào vector store đã chọn.
    Ghi dữ liệu ra file JSON fallback trước, sau đó thử đẩy vào Weaviate.
    """
    # 1. Lưu ra file JSON fallback
    VECTOR_STORE_FILE.parent.mkdir(parents=True, exist_ok=True)
    VECTOR_STORE_FILE.write_text(json.dumps(chunks, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  OK Saved fallback JSON vector store to: {VECTOR_STORE_FILE}")

    # 2. Thử kết nối Weaviate local
    try:
        # Trong weaviate v4, sử dụng client kết nối local
        client = weaviate.connect_to_local()
        print("Connected to local Weaviate.")
        
        # Xóa collection cũ nếu tồn tại
        if client.collections.exists("DrugLawDocs"):
            client.collections.delete("DrugLawDocs")
            
        from weaviate.classes.config import Property, DataType, Configure
        
        collection = client.collections.create(
            name="DrugLawDocs",
            vectorizer_config=Configure.Vectorizer.none(),  # Tự truyền vector embedding
            properties=[
                Property(name="content", data_type=DataType.TEXT),
                Property(name="source", data_type=DataType.TEXT),
                Property(name="doc_type", data_type=DataType.TEXT),
            ]
        )
        
        # Nạp dữ liệu dạng batch
        with collection.batch.dynamic() as batch:
            for chunk in chunks:
                batch.add_object(
                    properties={
                        "content": chunk["content"],
                        "source": chunk["metadata"]["source"],
                        "doc_type": chunk["metadata"]["type"]
                    },
                    vector=chunk["embedding"]
                )
        print("Successfully indexed chunks to Weaviate.")
        client.close()
    except Exception as e:
        print(f"Weaviate local is not available ({e}). Fallback to JSON store is active.")


def run_pipeline():
    """Chạy toàn bộ pipeline: load → chunk → embed → index."""
    print("=" * 50)
    print("Task 4: Chunking & Indexing")
    print(f"  Chunking: {CHUNKING_METHOD} (size={CHUNK_SIZE}, overlap={CHUNK_OVERLAP})")
    print(f"  Embedding: {EMBEDDING_MODEL} (dim={EMBEDDING_DIM})")
    print(f"  Vector Store: {VECTOR_STORE}")
    print("=" * 50)

    docs = load_documents()
    print(f"\nOK Loaded {len(docs)} documents")

    chunks = chunk_documents(docs)
    print(f"OK Created {len(chunks)} chunks")

    chunks = embed_chunks(chunks)
    print(f"OK Embedded {len(chunks)} chunks")

    index_to_vectorstore(chunks)
    print("OK Indexed to vector store")


if __name__ == "__main__":
    run_pipeline()
