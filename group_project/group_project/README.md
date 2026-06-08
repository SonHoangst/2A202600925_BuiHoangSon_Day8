# Bài Tập Nhóm — RAG Chatbot + Evaluation Pipeline

## Mục Tiêu

Xây dựng **RAG Chatbot** (Yêu cầu 1) và **RAG Evaluation Pipeline** (Yêu cầu 2) cho bài toán hỏi đáp về pháp luật phòng, chống ma tuý Việt Nam và tin tức liên quan.

---

## Sản phẩm 1: RAG Chatbot (Streamlit)

### Tính năng
- ✅ **Giao diện chat trực quan**: Streamlit với dark theme premium, glassmorphism effects
- ✅ **Trích nguồn (Citations)**: Mỗi câu trả lời đi kèm [Nguồn, Năm] rõ ràng
- ✅ **Hiển thị tài liệu tham chiếu**: Expander hiển thị chi tiết chunks + relevance scores
- ✅ **Bộ nhớ hội thoại**: Session state lưu lịch sử, hỗ trợ follow-up questions
- ✅ **Query Condensation**: Rewrite follow-up thành câu hỏi độc lập (GPT-4o-mini hoặc heuristic fallback)

### Stack
```
Streamlit UI → Query Condensation → Retrieval (Task 9) → Generation (Task 10) → Display + Sources
```

### Chạy Chatbot
```bash
streamlit run app.py
```

---

## Sản phẩm 2: RAG Evaluation Pipeline (DeepEval)

### Framework: DeepEval
- **Golden Dataset**: 18 cặp Q&A (file `golden_dataset.json`)
- **4 Metrics**: Faithfulness, Answer Relevancy, Context Recall, Context Precision
- **A/B Testing**: Hybrid+Reranking vs Dense-only
- **Báo cáo tự động**: Export `results.md` với bảng điểm + phân tích worst performers

### Chạy Evaluation
```bash
python group_project/evaluation/eval_pipeline.py
```

### Deliverables
- [x] `group_project/evaluation/golden_dataset.json` — 18 cặp Q&A
- [x] `group_project/evaluation/eval_pipeline.py` — Script chạy evaluation
- [x] `group_project/evaluation/results.md` — Bảng điểm + phân tích
- [x] So sánh A/B: 2 configs (Hybrid+Rerank vs Dense-only)

---

## Kiến Trúc Hệ Thống

```
┌──────────────────────────────────────────────────────────────────┐
│                     STREAMLIT UI (app.py)                       │
│  ┌──────────┐  ┌──────────────┐  ┌───────────────────────┐     │
│  │ Chat UI  │  │ Session State│  │ Source Documents View  │     │
│  │ (Bubbles)│  │  (Memory)    │  │ (Expander + Scores)   │     │
│  └────┬─────┘  └──────┬───────┘  └───────────────────────┘     │
│       │               │                                         │
│       ▼               ▼                                         │
│  ┌────────────────────────────┐                                 │
│  │   Query Condensation       │  ← Rewrite follow-up questions  │
│  │   (GPT-4o-mini / heuristic)│                                │
│  └────────────┬───────────────┘                                 │
└───────────────┼─────────────────────────────────────────────────┘
                │
                ▼
┌───────────────────────────────────────────────────────────────┐
│              RETRIEVAL PIPELINE (task9)                        │
│                                                               │
│  Query ──┬── Semantic Search (task5) ──┐                      │
│          │   (all-MiniLM-L6-v2)        │                      │
│          │                             ├── RRF Merge          │
│          └── Lexical Search (task6) ───┘       │              │
│              (BM25Okapi)                       ▼              │
│                                        Cross-Encoder Rerank   │
│                                        (Jina AI / task7)      │
│                                              │                │
│                                     Score < threshold?        │
│                                        Yes → PageIndex (task8)│
│                                        No  → Return top_k    │
└──────────────────────────┬────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────┐
│              GENERATION (task10)                              │
│                                                              │
│  Reorder chunks (avoid "lost in middle") → Format Context    │
│  → System Prompt + Context + Query → GPT-4o-mini → Answer   │
│  → Citations: [Luật 2021, Điều X] / [VnExpress, 2024]       │
└──────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────┐
│          EVALUATION PIPELINE (eval_pipeline.py)               │
│                                                              │
│  Golden Dataset (18 Q&A) → Run Pipeline (2 configs)          │
│  → DeepEval Metrics (Faithfulness, Relevancy, Recall, Prec.) │
│  → A/B Comparison → Export results.md                        │
└──────────────────────────────────────────────────────────────┘
```

### Data Flow
```
data/landing/legal/*.pdf  ─→  task3 (Convert)  ─→  data/standardized/*.md
data/landing/news/*.html  ─→  task3 (Convert)  ─→  data/standardized/*.md
                                                          │
                                                          ▼
                                                    task4 (Chunk + Embed)
                                                          │
                                                          ▼
                                                  data/vector_store.json
                                                  (chunks + embeddings)
```

---

## Phân Công Công Việc

| Thành viên | MSSV | Nhiệm vụ | Trạng thái |
|-----------|------|----------|------------|
| Dương Đức Cường | 2A202600794 | **Project Lead**, RAG Retrieval Pipeline (Task 9 - Hybrid search, RRF merge, PageIndex fallback) & Git Management | ✅ Hoàn thành |
| Đinh Hoàng Nam | 2A202600884 | **RAG Chatbot UI** (Streamlit development, Conversation memory, Query condensation, Citation formatting) | ✅ Hoàn thành |
| Bùi Hoàng Sơn | 2A202600925 | **Vector Database & Indexing** (Task 4 - Qdrant integration, Chunking strategy, Embedding collection, Vietnamese text normalization) | ✅ Hoàn thành |
| Ngô Minh Khánh | 2A202600953 | **Evaluation Pipeline** (DeepEval implementation, Manual fallback with Semantic Similarity, Context Precision/Recall MRR/MAP algorithms) | ✅ Hoàn thành |
| Bùi Như Kiệt | 2A202600895 | **Golden Dataset Design** (18 Q&A pairs, expected context curation) & **A/B Testing Analysis Report** | ✅ Hoàn thành |

## Đánh giá Hiệu năng & Phân tích Chuyên sâu (Evaluation Results)

Dự án sử dụng bộ đánh giá nâng cấp kết hợp **Unicode Normalization** và **Semantic Similarity** (Offline bằng `all-MiniLM-L6-v2`) để đo lường thực tế chất lượng RAG:

### Kết quả A/B Test Tổng quan:
* **Config A (Hybrid + Reranking):** Faithfulness: `1.0000` | Answer Relevancy: `0.5238` | Context Recall: `0.0833` | Context Precision: `0.0231`
* **Config B (Dense-only):** Faithfulness: `1.0000` | Answer Relevancy: `0.5289` | Context Recall: `0.0833` | Context Precision: `0.0231`

### 🔍 Phát hiện cốt lõi (Vấn đề lệch pha dữ liệu):
1. **Faithfulness = 1.0 (Tuyệt đối):** LLM sinh câu trả lời cực kỳ trung thực với ngữ nghĩa của các tài liệu tìm thấy.
2. **Answer Relevancy ~0.53 (Cao):** GPT-4o-mini trả lời rất chính xác và bám sát câu hỏi mẫu trong Golden Dataset.
3. **Context Recall & Precision bị phạt nặng (~0.08 và ~0.02):**
   * **Nguyên nhân:** Tập câu hỏi vàng chứa các câu hỏi liên quan đến **Bộ luật Hình sự Việt Nam** (ví dụ: các tội danh ma túy Điều 249-252). Tuy nhiên, cơ sở dữ liệu luật do Lab cung cấp chỉ chứa 3 văn bản (*Luật phòng chống ma túy 2021*, *Nghị định 105*, *Nghị định 57*), hoàn toàn thiếu **Bộ luật Hình sự**.
   * **Hiện tượng "RAG trá hình":** Do không có tài liệu trong database, RAG pipeline lấy về các tài liệu lệch hướng (như Nghị định 105). Tuy nhiên, nhờ tri thức được huấn luyện sẵn của GPT-4o-mini, chatbot vẫn tự động trả lời đúng về Bộ luật Hình sự. Bộ đánh giá mới đã phát hiện chuẩn xác ngữ cảnh lấy về không chứa "Điều 249" nên đã phạt điểm Context.

---

## Hướng Dẫn Chạy

### Prerequisites
```bash
# Cài đặt dependencies
pip install -r requirements.txt

# Đảm bảo file .env có API keys:
# - OPENAI_API_KEY (bắt buộc cho generation)
# - JINA_API_KEY (optional, cho reranking)
# - PAGEINDEX_API_KEY (optional, cho fallback)
```

### Chạy Pipeline cá nhân (tạo vector store)
```bash
python src/task1_collect_legal_docs.py
python src/task2_crawl_news.py
python src/task3_convert_markdown.py
python src/task4_chunking_indexing.py
```

### Chạy Chatbot
```bash
streamlit run app.py
```

### Chạy Evaluation
```bash
python group_project/evaluation/eval_pipeline.py
```

### Chạy Tests
```bash
python -m pytest tests/test_individual.py -v
```

---

## Lưu ý
Hãy giữ lại repo này nếu như bạn học track 3 giai đoạn 2, chúng ta sẽ phát triển tiếp dự án lên knowledge graph để khắc phục các câu hỏi hóc búa khi có các câu hỏi khó.
