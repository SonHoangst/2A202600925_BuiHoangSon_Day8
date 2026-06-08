# Sơ đồ Pipeline Hệ thống RAG (Day 08)

Tài liệu này chứa sơ đồ Mermaid trực quan hóa toàn bộ luồng hoạt động của dự án RAG cá nhân từ Task 1 đến Task 10.

## 📊 Sơ đồ Pipeline

<img src="file:///C:/Users/buiho/.gemini/antigravity-ide/brain/863de730-309c-4b58-93bc-7605a1b19ebc/rag_pipeline_flowchart_1780907081098.png" alt="Sơ đồ Pipeline RAG" width="100%">

## 📊 Sơ đồ Pipeline (Dạng văn bản trực quan ASCII)

```text
=========================================================================================
                               Luồng 1: CHUẨN BỊ & CHỈ MỤC DỮ LIỆU
=========================================================================================

 [Task 1: PDF/DOCX Luật] ------+
                               |
                               v
 [Task 2: JSON Tin tức] ------> [Task 3: Microsoft MarkItDown]
                                           |
                                           v
                                [Standardized Markdown (.md)]
                                           |
                                           v
                                [Task 4: Phân mảnh Chunks]
                                           |
                                           v
                                [Vector Store / JSON File]


=========================================================================================
                             Luồng 2: TRUY VẤN & SINH CÂU TRẢ LỜI
=========================================================================================

                              [ Người dùng gửi câu hỏi ]
                                     |           |
                   +-----------------+           +-----------------+
                   |                                               |
                   v                                               v
       [Task 5: Semantic Search]                       [Task 6: Lexical Search]
            (Tìm theo ý nghĩa)                               (Tìm từ khóa)
                   |                                               |
                   +-----------------+           +-----------------+
                                     |           |
                                     v           v
                               [Reciprocal Rank Fusion (RRF)]
                                             |
                                             v
                               [Task 7: Reranking / Sắp xếp]
                                             |
                                             v
                                  /---------------------\
                                 /  Điểm số cao nhất     \
                                <   có nhỏ hơn 0.3?       >
                                 \                       /
                                  \---------------------/
                                     |               |
                               (Sai) |               | (Đúng)
                                     v               v
                               [Tài liệu Hybrid]   [Task 8: PageIndex Fallback]
                                     |               |
                                     +-------+-------+
                                             |
                                             v
                              [Task 10: Tránh Lost in the middle]
                              (Đảo ngược thứ tự chunks xen kẽ)
                                             |
                                             v
                                 [Định dạng nhãn nguồn]
                                             |
                                             v
                              [Task 10: LLM (OpenAI / Gemini)]
                                             |
                                             v
                              [Trả về câu trả lời có Citation]
```

---

## 🔍 Giải thích nhanh các module:

1.  **Thu thập dữ liệu (Task 1-3)**: PDF Luật ma túy và tin tức nghệ sĩ được chuẩn hóa sang định dạng `.md` nhờ Microsoft MarkItDown.
2.  **Phân mảnh & Lưu trữ (Task 4)**: Dữ liệu được chia nhỏ thành các chunks (kích thước ~1000 kí tự, overlap ~200 kí tự), sau đó sinh vector embeddings 384 chiều bằng `all-MiniLM-L6-v2` và lưu trữ cục bộ tại `data/vector_store.json` (fallback cho Weaviate).
3.  **Hybrid Search (Task 5-6)**: Tìm kiếm đồng thời bằng ngữ nghĩa (Semantic) và từ khóa (Lexical BM25).
4.  **RRF & Rerank (Task 7 & 9)**: Hợp nhất kết quả bằng Reciprocal Rank Fusion (RRF), sau đó xếp hạng lại bằng SentenceTransformer hoặc Jina API.
5.  **Fallback PageIndex (Task 8)**: Nếu kết quả hybrid có điểm số quá thấp (< 0.3), hệ thống tự động kích hoạt tìm kiếm PageIndex để lấy tài liệu chính xác hơn mà không dùng vector.
6.  **Reordering & LLM (Task 10)**: Chuyển đổi vị trí chunks để đưa thông tin quan trọng nhất lên đầu và cuối context (chống hiện tượng "Lost in the middle") trước khi gửi cho OpenAI/Gemini sinh câu trả lời kèm citation.
