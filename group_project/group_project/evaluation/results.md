# RAG Evaluation Results

> Đánh giá bằng DeepEval framework (hoặc manual fallback)
> 
> Thời gian chạy: 2026-06-08 17:29:13

## 📊 So sánh A/B — Tổng quan

| Config | Faithfulness | AnswerRelevancy | ContextualRecall | ContextualPrecision | Duration |
|--------|--------|--------|--------|--------|----------|
| Config A: Hybrid + Reranking | 1.0000 | 0.5948 | 0.1944 | 0.0926 | 334.3s |
| Config B: Dense-only (no rerank) | 1.0000 | 0.5909 | 0.1944 | 0.0926 | 209.3s |

### 🏆 Kết luận A/B Test

**Winner: Config A: Hybrid + Reranking** (trung bình cao hơn 0.0010 điểm)

**Phân tích:**
- **Faithfulness**: Bằng nhau (1.0000)
- **AnswerRelevancy**: Config A tốt hơn (0.5948 vs 0.5909)
- **ContextualRecall**: Bằng nhau (0.1944)
- **ContextualPrecision**: Bằng nhau (0.0926)

---

## 📋 Chi tiết: Config A: Hybrid + Reranking

### Điểm trung bình các Metric

| Metric | Score | Threshold | Pass? |
|--------|-------|-----------|-------|
| Faithfulness | 1.0000 | 0.7 | ✅ |
| AnswerRelevancy | 0.5948 | 0.7 | ❌ |
| ContextualRecall | 0.1944 | 0.7 | ❌ |
| ContextualPrecision | 0.0926 | 0.7 | ❌ |

### Kết quả theo từng câu hỏi

| # | Câu hỏi | Sources | F | AR | CR | CP |
|---|---------|---------|---|----|----|-----|
| 1 | Hình phạt cho tội tàng trữ trái phép chất ma tuý t... | 5 | 1.0 | 0.4354 | 0.5 | 0.3333 |
| 2 | Luật Phòng chống ma tuý 2021 quy định những hình t... | 5 | 1.0 | 0.3629 | 0.0 | 0.0 |
| 3 | Danh mục các chất ma tuý thuộc nhóm I theo Nghị đị... | 5 | 1.0 | 0.3912 | 0.0 | 0.0 |
| 4 | Nghị định 105/2021/NĐ-CP hướng dẫn chi tiết những ... | 5 | 1.0 | 0.7692 | 1.0 | 0.4167 |
| 5 | Tội vận chuyển trái phép chất ma tuý bị xử phạt nh... | 5 | 1.0 | 0.8054 | 0.5 | 0.3333 |
| 6 | Quy trình xác định người nghiện ma tuý được quy đị... | 5 | 1.0 | 0.7296 | 0.0 | 0.0 |
| 7 | Trách nhiệm của gia đình trong phòng chống ma tuý ... | 5 | 1.0 | 0.4196 | 0.0 | 0.0 |
| 8 | Tội mua bán trái phép chất ma tuý có khung hình ph... | 5 | 1.0 | 0.7873 | 0.5 | 0.3333 |
| 9 | Chất ma tuý thuộc danh mục II có đặc điểm gì khác ... | 5 | 1.0 | 0.3455 | 0.0 | 0.0 |
| 10 | Điều kiện để áp dụng biện pháp cai nghiện bắt buộc... | 5 | 1.0 | 0.8024 | 0.0 | 0.0 |
| 11 | Pháp luật Việt Nam xử lý người sử dụng trái phép c... | 5 | 1.0 | 0.7708 | 0.0 | 0.0 |
| 12 | Tội chiếm đoạt chất ma tuý được quy định trong điề... | 5 | 1.0 | 0.9024 | 0.5 | 0.25 |
| 13 | Luật Phòng chống ma tuý 2021 có hiệu lực từ ngày n... | 5 | 1.0 | 0.832 | 0.5 | 0.0 |
| 14 | Tội sản xuất trái phép chất ma tuý bị phạt như thế... | 5 | 1.0 | 0.436 | 0.0 | 0.0 |
| 15 | Quyền của người cai nghiện ma tuý tại cơ sở cai ng... | 5 | 1.0 | 0.7025 | 0.0 | 0.0 |
| 16 | Những nghệ sĩ Việt Nam nào đã bị bắt vì liên quan ... | 5 | 1.0 | 0.4016 | 0.0 | 0.0 |
| 17 | Tội tổ chức sử dụng trái phép chất ma tuý bị phạt ... | 5 | 1.0 | 0.4019 | 0.0 | 0.0 |
| 18 | Chế độ quản lý sau cai nghiện ma tuý được quy định... | 5 | 1.0 | 0.4116 | 0.0 | 0.0 |

---

## 📋 Chi tiết: Config B: Dense-only (no rerank)

### Điểm trung bình các Metric

| Metric | Score | Threshold | Pass? |
|--------|-------|-----------|-------|
| Faithfulness | 1.0000 | 0.7 | ✅ |
| AnswerRelevancy | 0.5909 | 0.7 | ❌ |
| ContextualRecall | 0.1944 | 0.7 | ❌ |
| ContextualPrecision | 0.0926 | 0.7 | ❌ |

### Kết quả theo từng câu hỏi

| # | Câu hỏi | Sources | F | AR | CR | CP |
|---|---------|---------|---|----|----|-----|
| 1 | Hình phạt cho tội tàng trữ trái phép chất ma tuý t... | 5 | 1.0 | 0.4354 | 0.5 | 0.3333 |
| 2 | Luật Phòng chống ma tuý 2021 quy định những hình t... | 5 | 1.0 | 0.3629 | 0.0 | 0.0 |
| 3 | Danh mục các chất ma tuý thuộc nhóm I theo Nghị đị... | 5 | 1.0 | 0.3912 | 0.0 | 0.0 |
| 4 | Nghị định 105/2021/NĐ-CP hướng dẫn chi tiết những ... | 5 | 1.0 | 0.7577 | 1.0 | 0.4167 |
| 5 | Tội vận chuyển trái phép chất ma tuý bị xử phạt nh... | 5 | 1.0 | 0.7797 | 0.5 | 0.3333 |
| 6 | Quy trình xác định người nghiện ma tuý được quy đị... | 5 | 1.0 | 0.7459 | 0.0 | 0.0 |
| 7 | Trách nhiệm của gia đình trong phòng chống ma tuý ... | 5 | 1.0 | 0.4196 | 0.0 | 0.0 |
| 8 | Tội mua bán trái phép chất ma tuý có khung hình ph... | 5 | 1.0 | 0.7797 | 0.5 | 0.3333 |
| 9 | Chất ma tuý thuộc danh mục II có đặc điểm gì khác ... | 5 | 1.0 | 0.3455 | 0.0 | 0.0 |
| 10 | Điều kiện để áp dụng biện pháp cai nghiện bắt buộc... | 5 | 1.0 | 0.8015 | 0.0 | 0.0 |
| 11 | Pháp luật Việt Nam xử lý người sử dụng trái phép c... | 5 | 1.0 | 0.7711 | 0.0 | 0.0 |
| 12 | Tội chiếm đoạt chất ma tuý được quy định trong điề... | 5 | 1.0 | 0.9057 | 0.5 | 0.25 |
| 13 | Luật Phòng chống ma tuý 2021 có hiệu lực từ ngày n... | 5 | 1.0 | 0.832 | 0.5 | 0.0 |
| 14 | Tội sản xuất trái phép chất ma tuý bị phạt như thế... | 5 | 1.0 | 0.436 | 0.0 | 0.0 |
| 15 | Quyền của người cai nghiện ma tuý tại cơ sở cai ng... | 5 | 1.0 | 0.6566 | 0.0 | 0.0 |
| 16 | Những nghệ sĩ Việt Nam nào đã bị bắt vì liên quan ... | 5 | 1.0 | 0.4016 | 0.0 | 0.0 |
| 17 | Tội tổ chức sử dụng trái phép chất ma tuý bị phạt ... | 5 | 1.0 | 0.4019 | 0.0 | 0.0 |
| 18 | Chế độ quản lý sau cai nghiện ma tuý được quy định... | 5 | 1.0 | 0.4116 | 0.0 | 0.0 |

---

## 🔍 Phân tích Worst Performers

### Config A: Hybrid + Reranking

1. **Chất ma tuý thuộc danh mục II có đặc điểm gì khác biệt so với danh mục I?**
   - Average score: 0.3364
   - Sources retrieved: 5
   - Weakest metric: ContextualRecall (0.0)

2. **Luật Phòng chống ma tuý 2021 quy định những hình thức cai nghiện nào?**
   - Average score: 0.3407
   - Sources retrieved: 5
   - Weakest metric: ContextualRecall (0.0)

3. **Danh mục các chất ma tuý thuộc nhóm I theo Nghị định 57/2022 gồm những chất nào?**
   - Average score: 0.3478
   - Sources retrieved: 5
   - Weakest metric: ContextualRecall (0.0)

### Config B: Dense-only (no rerank)

1. **Chất ma tuý thuộc danh mục II có đặc điểm gì khác biệt so với danh mục I?**
   - Average score: 0.3364
   - Sources retrieved: 5
   - Weakest metric: ContextualRecall (0.0)

2. **Luật Phòng chống ma tuý 2021 quy định những hình thức cai nghiện nào?**
   - Average score: 0.3407
   - Sources retrieved: 5
   - Weakest metric: ContextualRecall (0.0)

3. **Danh mục các chất ma tuý thuộc nhóm I theo Nghị định 57/2022 gồm những chất nào?**
   - Average score: 0.3478
   - Sources retrieved: 5
   - Weakest metric: ContextualRecall (0.0)

---

## 💡 Đề xuất cải tiến

1. **Cải thiện Chunking Strategy**: Thử nghiệm `MarkdownHeaderTextSplitter` để giữ nguyên cấu trúc điều luật thay vì cắt giữa chừng.
2. **Nâng cấp Embedding Model**: Chuyển sang `BAAI/bge-m3` (1024 dim, multilingual) để embedding tiếng Việt chính xác hơn.
3. **Tăng Golden Dataset**: Mở rộng lên 30-50 cặp Q&A bao phủ nhiều tình huống hơn, bao gồm edge cases.
4. **Fine-tune Reranker**: Sử dụng cross-encoder chuyên biệt cho tiếng Việt (hoặc multilingual) thay vì Jina AI mặc định.
5. **Triển khai Qdrant**: Chuyển từ JSON file sang Qdrant vector database để tăng tốc độ search và hỗ trợ filtering.
6. **Hybrid Weight Tuning**: Thử nghiệm các trọng số khác nhau cho semantic vs lexical search (hiện tại là RRF mặc định).
