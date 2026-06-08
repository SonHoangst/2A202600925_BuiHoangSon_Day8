"""
RAG Evaluation Pipeline — DeepEval.

Đánh giá chất lượng RAG pipeline sử dụng DeepEval framework.

Yêu cầu:
    1. Load golden_dataset.json (≥15 Q&A pairs)
    2. Chạy RAG pipeline trên từng question
    3. Evaluate với 4 metrics: Faithfulness, Answer Relevancy, Context Recall, Context Precision
    4. So sánh A/B ít nhất 2 configs (hybrid+rerank vs dense-only)
    5. Export results ra results.md

Chạy:
    python group_project/evaluation/eval_pipeline.py
"""

import sys
import os
import json
import time
import re
import unicodedata
from pathlib import Path
from datetime import datetime

# Fix Windows encoding
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv
load_dotenv(PROJECT_ROOT / ".env")

GOLDEN_DATASET_PATH = Path(__file__).parent / "golden_dataset.json"
RESULTS_PATH = Path(__file__).parent / "results.md"


# =============================================================================
# LOAD DATA
# =============================================================================

def load_golden_dataset() -> list[dict]:
    """Load golden dataset từ JSON file."""
    with open(GOLDEN_DATASET_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


# =============================================================================
# RAG PIPELINE WRAPPER
# =============================================================================

def run_rag_pipeline(question: str, config: dict) -> dict:
    """
    Chạy RAG pipeline với config cụ thể.
    
    Args:
        question: Câu hỏi cần trả lời
        config: {
            "use_reranking": bool,
            "search_mode": "hybrid" | "dense_only",
            "top_k": int,
        }
    
    Returns:
        {"answer": str, "sources": list[dict]}
    """
    from src.task9_retrieval_pipeline import retrieve
    from src.task10_generation import (
        generate_with_citation,
        reorder_for_llm,
        format_context,
        SYSTEM_PROMPT,
        TEMPERATURE,
        TOP_P,
    )
    
    top_k = config.get("top_k", 5)
    use_reranking = config.get("use_reranking", True)
    search_mode = config.get("search_mode", "hybrid")
    
    if search_mode == "dense_only":
        # Dense-only: chỉ dùng semantic search, không lexical
        from src.task5_semantic_search import semantic_search
        from src.task7_reranking import rerank
        
        chunks = semantic_search(question, top_k=top_k * 2)
        
        if use_reranking and chunks:
            chunks = rerank(question, chunks, top_k=top_k)
        else:
            chunks = chunks[:top_k]
    else:
        # Hybrid: dùng full pipeline (semantic + lexical + rerank + fallback)
        chunks = retrieve(question, top_k=top_k, use_reranking=use_reranking)
    
    # Generate answer
    reordered = reorder_for_llm(chunks)
    context = format_context(reordered)
    
    user_message = f"Context:\n{context}\n\n---\n\nQuestion: {question}"
    
    openai_key = os.getenv("OPENAI_API_KEY", "")
    
    if openai_key:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=openai_key)
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_message},
                ],
                temperature=TEMPERATURE,
                top_p=TOP_P,
                timeout=30,
            )
            answer = response.choices[0].message.content
        except Exception as e:
            print(f"  [WARN] OpenAI failed: {e}. Using fallback.")
            answer = _fallback_answer(chunks)
    else:
        answer = _fallback_answer(chunks)
    
    return {"answer": answer, "sources": chunks}


def _fallback_answer(chunks: list[dict]) -> str:
    """Generate offline fallback answer from chunks."""
    if not chunks:
        return "Tôi không thể xác minh thông tin này từ nguồn hiện có."
    
    parts = ["Dựa trên các tài liệu thu thập được:"]
    for i, c in enumerate(chunks[:3], 1):
        source = c.get("metadata", {}).get("source", f"Tài liệu {i}")
        summary = c["content"][:200].strip().replace("\n", " ") + "..."
        parts.append(f"- {summary} [Trích từ {source}]")
    return "\n\n".join(parts)


# =============================================================================
# HELPER FUNCTIONS FOR MANUAL EVALUATION (UNICODE & SEMANTIC SIMILARITY)
# =============================================================================

def normalize_vietnamese(text: str) -> str:
    """Chuẩn hóa Unicode tiếng Việt NFC và thống nhất vị trí dấu thanh."""
    if not text:
        return ""
    # 1. NFC normalization
    text = unicodedata.normalize('NFC', text)
    # 2. Lowercase
    text = text.lower()
    # 3. Standardize spelling variation for common words (y/u, o/a, etc.)
    replacements = {
        r"uý": "úy", r"uỳ": "ùy", r"uỷ": "ủy", r"uỹ": "ũy", r"uỵ": "ụy",
        r"oá": "óa", r"oà": "òa", r"oả": "ỏa", r"oã": "õa", r"oạ": "ọa",
        r"oé": "óe", r"oè": "òe", r"oẻ": "ỏe", r"oẽ": "õe", r"oẹ": "ọe",
    }
    for old, new in replacements.items():
        text = re.sub(old, new, text)
    # Remove punctuation for matching
    text = re.sub(r'[^\w\s]', ' ', text)
    # Collapse multiple spaces
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def calculate_cosine_similarity(v1, v2) -> float:
    """Tính cosine similarity giữa hai vector numpy."""
    import numpy as np
    dot = np.dot(v1, v2)
    norm1 = np.linalg.norm(v1)
    norm2 = np.linalg.norm(v2)
    if norm1 == 0 or norm2 == 0:
        return 0.0
    return float(dot / (norm1 * norm2))

def evaluate_faithfulness(answer: str, sources: list[dict], model) -> float:
    """Tính điểm Faithfulness dựa trên semantic similarity từng câu."""
    # Tách câu trả lời thành các câu đơn lẻ
    sentences = [s.strip() for s in re.split(r'[.!?](?:\s+|$)', answer) if len(s.strip()) > 5]
    if not sentences:
        return 1.0
    
    sentence_embs = model.encode(sentences)
    source_embs = model.encode([c["content"] for c in sources])
    
    if len(source_embs) == 0:
        return 0.0
        
    faithful_count = 0
    for s_emb in sentence_embs:
        max_sim = 0.0
        for src_emb in source_embs:
            sim = calculate_cosine_similarity(s_emb, src_emb)
            if sim > max_sim:
                max_sim = sim
        # Một câu là trung thực nếu có độ tương đồng ngữ nghĩa >= 0.50 với ít nhất 1 nguồn
        if max_sim >= 0.50:
            faithful_count += 1
            
    return float(faithful_count / len(sentences))

def evaluate_answer_relevancy(answer: str, expected_answer: str, model) -> float:
    """Tính điểm Answer Relevancy dựa trên Cosine Similarity có scale."""
    emb_ans = model.encode(answer)
    emb_exp = model.encode(expected_answer)
    sim = calculate_cosine_similarity(emb_ans, emb_exp)
    # Scale từ [0.2, 1.0] sang [0.0, 1.0] để tăng độ nhạy
    scaled = (sim - 0.2) / 0.8
    return float(min(max(scaled, 0.0), 1.0))

def evaluate_context_recall(sources: list[dict], expected_context: str) -> float:
    """Kiểm tra Context Recall dựa trên đối sánh thực thể đã chuẩn hóa."""
    if not expected_context:
        return 1.0
    norm_sources = [normalize_vietnamese(s["content"]) for s in sources]
    all_sources_text = " ".join(norm_sources)
    
    # Tách các phần của context mong đợi (ví dụ: "Bộ luật Hình sự 2015, Điều 249")
    parts = [normalize_vietnamese(p.strip()) for p in expected_context.split(",") if p.strip()]
    if not parts:
        return 1.0
        
    found_count = 0
    for part in parts:
        if part in all_sources_text:
            found_count += 1
    return float(found_count / len(parts))

def check_chunk_relevance(chunk_content: str, expected_context: str) -> bool:
    """Xác định một chunk có liên quan tới context mong đợi hay không."""
    norm_content = normalize_vietnamese(chunk_content)
    parts = [normalize_vietnamese(p.strip()) for p in expected_context.split(",") if p.strip()]
    if not parts:
        return True
    # Thường phần cuối cùng là định danh cụ thể nhất (ví dụ: "điều 249", "chương v")
    specific_identifier = parts[-1]
    return specific_identifier in norm_content

def evaluate_context_precision(sources: list[dict], expected_context: str) -> float:
    """Tính Average Precision (AP) làm đại diện cho Context Precision."""
    if not sources:
        return 0.0
    relevances = []
    for s in sources:
        rel = 1 if check_chunk_relevance(s["content"], expected_context) else 0
        relevances.append(rel)
        
    if sum(relevances) == 0:
        return 0.0
        
    precisions = []
    relevant_so_far = 0
    for i, rel in enumerate(relevances, 1):
        if rel == 1:
            relevant_so_far += 1
            precisions.append(relevant_so_far / i)
            
    return float(sum(precisions) / len(precisions))


# =============================================================================
# EVALUATION WITH DEEPEVAL
# =============================================================================

def evaluate_with_deepeval(golden_dataset: list[dict], config: dict, config_name: str) -> dict:
    """
    Evaluate RAG pipeline sử dụng DeepEval.
    
    Returns:
        {
            "config_name": str,
            "scores": {metric_name: avg_score},
            "per_question": [{"question": ..., "scores": {...}}],
            "duration_seconds": float,
        }
    """
    try:
        from deepeval import evaluate
        from deepeval.metrics import (
            FaithfulnessMetric,
            AnswerRelevancyMetric,
            ContextualRecallMetric,
            ContextualPrecisionMetric,
        )
        from deepeval.test_case import LLMTestCase
        USE_DEEPEVAL = True
    except ImportError:
        print("[WARN] DeepEval not installed. Using manual evaluation fallback.")
        USE_DEEPEVAL = False
    
    print(f"\n{'='*60}")
    print(f"  Evaluating config: {config_name}")
    print(f"  Settings: {config}")
    print(f"{'='*60}")
    
    start_time = time.time()
    per_question_results = []
    
    if USE_DEEPEVAL:
        # === DeepEval Path ===
        test_cases = []
        for i, item in enumerate(golden_dataset):
            print(f"  [{i+1}/{len(golden_dataset)}] Processing: {item['question'][:60]}...")
            result = run_rag_pipeline(item["question"], config)
            
            retrieval_context = [c["content"] for c in result["sources"]]
            
            test_case = LLMTestCase(
                input=item["question"],
                actual_output=result["answer"],
                expected_output=item["expected_answer"],
                retrieval_context=retrieval_context,
            )
            test_cases.append(test_case)
            
            per_question_results.append({
                "question": item["question"],
                "actual_output": result["answer"][:200],
                "num_sources": len(result["sources"]),
            })
        
        metrics = [
            FaithfulnessMetric(threshold=0.7, model="gpt-4o-mini"),
            AnswerRelevancyMetric(threshold=0.7, model="gpt-4o-mini"),
            ContextualRecallMetric(threshold=0.7, model="gpt-4o-mini"),
            ContextualPrecisionMetric(threshold=0.7, model="gpt-4o-mini"),
        ]
        
        try:
            eval_results = evaluate(test_cases, metrics)
            
            # Aggregate scores
            avg_scores = {}
            for metric in metrics:
                metric_name = metric.__class__.__name__.replace("Metric", "")
                scores_list = []
                for tc in test_cases:
                    for m in tc.metrics_metadata:
                        if metric_name.lower() in m.metric.lower():
                            scores_list.append(m.score or 0.0)
                avg_scores[metric_name] = sum(scores_list) / max(len(scores_list), 1)
            
            duration = time.time() - start_time
            return {
                "config_name": config_name,
                "scores": avg_scores,
                "per_question": per_question_results,
                "duration_seconds": duration,
            }
        except Exception as e:
            print(f"  [ERROR] DeepEval evaluate failed: {e}")
            print("  Falling back to manual evaluation...")
            per_question_results = []  # Reset to avoid duplicate rows
            USE_DEEPEVAL = False
    
    if not USE_DEEPEVAL:
        # === Manual Evaluation Fallback ===
        # Uses semantic similarity and normalized metrics when DeepEval or OpenAI are unavailable
        from src.task5_semantic_search import get_embedding_model
        model = get_embedding_model()
        
        all_scores = {
            "Faithfulness": [],
            "AnswerRelevancy": [],
            "ContextualRecall": [],
            "ContextualPrecision": [],
        }
        
        for i, item in enumerate(golden_dataset):
            print(f"  [{i+1}/{len(golden_dataset)}] Processing: {item['question'][:60]}...")
            result = run_rag_pipeline(item["question"], config)
            
            answer = result["answer"]
            sources = result["sources"]
            expected = item["expected_answer"]
            expected_context = item.get("expected_context", "")
            
            # 1. Semantic Faithfulness
            faithfulness = evaluate_faithfulness(answer, sources, model)
            
            # 2. Semantic Answer Relevancy
            answer_relevancy = evaluate_answer_relevancy(answer, expected, model)
            
            # 3. Normalized Context Recall
            context_recall = evaluate_context_recall(sources, expected_context)
            
            # 4. Rank-weighted Context Precision (MAP)
            context_precision = evaluate_context_precision(sources, expected_context)
            
            all_scores["Faithfulness"].append(faithfulness)
            all_scores["AnswerRelevancy"].append(answer_relevancy)
            all_scores["ContextualRecall"].append(context_recall)
            all_scores["ContextualPrecision"].append(context_precision)
            
            per_question_results.append({
                "question": item["question"],
                "actual_output": answer[:200],
                "num_sources": len(sources),
                "scores": {
                    "Faithfulness": round(faithfulness, 4),
                    "AnswerRelevancy": round(answer_relevancy, 4),
                    "ContextualRecall": round(context_recall, 4),
                    "ContextualPrecision": round(context_precision, 4),
                }
            })
        
        avg_scores = {
            k: round(sum(v) / max(len(v), 1), 4)
            for k, v in all_scores.items()
        }
        
        duration = time.time() - start_time
        return {
            "config_name": config_name,
            "scores": avg_scores,
            "per_question": per_question_results,
            "duration_seconds": duration,
        }


# =============================================================================
# A/B COMPARISON
# =============================================================================

def compare_configs(golden_dataset: list[dict]) -> list[dict]:
    """
    So sánh A/B giữa 2 configs:
        - Config A: Hybrid Search + Reranking (full pipeline)
        - Config B: Dense-only (semantic search, không reranking)
    """
    configs = {
        "Config A: Hybrid + Reranking": {
            "use_reranking": True,
            "search_mode": "hybrid",
            "top_k": 5,
        },
        "Config B: Dense-only (no rerank)": {
            "use_reranking": False,
            "search_mode": "dense_only",
            "top_k": 5,
        },
    }
    
    results = []
    for config_name, config in configs.items():
        result = evaluate_with_deepeval(golden_dataset, config, config_name)
        results.append(result)
    
    return results


# =============================================================================
# EXPORT RESULTS
# =============================================================================

def export_results(all_results: list[dict]):
    """Export evaluation results to results.md."""
    
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    lines = []
    lines.append("# RAG Evaluation Results")
    lines.append("")
    lines.append(f"> Đánh giá bằng DeepEval framework (hoặc manual fallback)")
    lines.append(f"> ")
    lines.append(f"> Thời gian chạy: {now}")
    lines.append("")
    
    # ── Overall Comparison Table ──
    lines.append("## 📊 So sánh A/B — Tổng quan")
    lines.append("")
    
    # Header
    metric_names = list(all_results[0]["scores"].keys()) if all_results else []
    header = "| Config | " + " | ".join(metric_names) + " | Duration |"
    separator = "|--------|" + "|".join(["--------"] * len(metric_names)) + "|----------|"
    lines.append(header)
    lines.append(separator)
    
    for res in all_results:
        scores_str = " | ".join(
            f"{res['scores'].get(m, 0.0):.4f}" for m in metric_names
        )
        duration = f"{res['duration_seconds']:.1f}s"
        lines.append(f"| {res['config_name']} | {scores_str} | {duration} |")
    
    lines.append("")
    
    # ── Determine winner ──
    if len(all_results) >= 2:
        lines.append("### 🏆 Kết luận A/B Test")
        lines.append("")
        
        a = all_results[0]
        b = all_results[1]
        a_avg = sum(a["scores"].values()) / max(len(a["scores"]), 1)
        b_avg = sum(b["scores"].values()) / max(len(b["scores"]), 1)
        
        if a_avg > b_avg:
            winner = a["config_name"]
            diff = a_avg - b_avg
        else:
            winner = b["config_name"]
            diff = b_avg - a_avg
        
        lines.append(f"**Winner: {winner}** (trung bình cao hơn {diff:.4f} điểm)")
        lines.append("")
        lines.append("**Phân tích:**")
        
        for m in metric_names:
            a_score = a["scores"].get(m, 0)
            b_score = b["scores"].get(m, 0)
            if a_score > b_score:
                lines.append(f"- **{m}**: Config A tốt hơn ({a_score:.4f} vs {b_score:.4f})")
            elif b_score > a_score:
                lines.append(f"- **{m}**: Config B tốt hơn ({b_score:.4f} vs {a_score:.4f})")
            else:
                lines.append(f"- **{m}**: Bằng nhau ({a_score:.4f})")
        
        lines.append("")
    
    # ── Per-config detailed results ──
    for res in all_results:
        lines.append("---")
        lines.append("")
        lines.append(f"## 📋 Chi tiết: {res['config_name']}")
        lines.append("")
        
        # Scores table
        lines.append("### Điểm trung bình các Metric")
        lines.append("")
        lines.append("| Metric | Score | Threshold | Pass? |")
        lines.append("|--------|-------|-----------|-------|")
        
        for metric_name, score in res["scores"].items():
            threshold = 0.7
            passed = "✅" if score >= threshold else "❌"
            lines.append(f"| {metric_name} | {score:.4f} | {threshold} | {passed} |")
        
        lines.append("")
        
        # Per-question breakdown
        lines.append("### Kết quả theo từng câu hỏi")
        lines.append("")
        lines.append("| # | Câu hỏi | Sources | F | AR | CR | CP |")
        lines.append("|---|---------|---------|---|----|----|-----|")
        
        for i, pq in enumerate(res["per_question"], 1):
            q_short = pq["question"][:50] + "..." if len(pq["question"]) > 50 else pq["question"]
            
            if "scores" in pq:
                f_s = f"{pq['scores'].get('Faithfulness', '-')}"
                ar_s = f"{pq['scores'].get('AnswerRelevancy', '-')}"
                cr_s = f"{pq['scores'].get('ContextualRecall', '-')}"
                cp_s = f"{pq['scores'].get('ContextualPrecision', '-')}"
            else:
                f_s = ar_s = cr_s = cp_s = "-"
            
            lines.append(f"| {i} | {q_short} | {pq['num_sources']} | {f_s} | {ar_s} | {cr_s} | {cp_s} |")
        
        lines.append("")
    
    # ── Worst Performers ──
    lines.append("---")
    lines.append("")
    lines.append("## 🔍 Phân tích Worst Performers")
    lines.append("")
    
    for res in all_results:
        if not res["per_question"] or "scores" not in res["per_question"][0]:
            continue
        
        lines.append(f"### {res['config_name']}")
        lines.append("")
        
        # Find questions with lowest average scores
        scored = []
        for pq in res["per_question"]:
            if "scores" in pq:
                avg_score = sum(pq["scores"].values()) / max(len(pq["scores"]), 1)
                scored.append((avg_score, pq))
        
        scored.sort(key=lambda x: x[0])
        worst_3 = scored[:3]
        
        for rank, (avg, pq) in enumerate(worst_3, 1):
            lines.append(f"{rank}. **{pq['question'][:80]}**")
            lines.append(f"   - Average score: {avg:.4f}")
            lines.append(f"   - Sources retrieved: {pq['num_sources']}")
            if "scores" in pq:
                weakest = min(pq["scores"], key=pq["scores"].get)
                lines.append(f"   - Weakest metric: {weakest} ({pq['scores'][weakest]})")
            lines.append("")
    
    # ── Recommendations ──
    lines.append("---")
    lines.append("")
    lines.append("## 💡 Đề xuất cải tiến")
    lines.append("")
    lines.append("1. **Cải thiện Chunking Strategy**: Thử nghiệm `MarkdownHeaderTextSplitter` để giữ nguyên cấu trúc điều luật thay vì cắt giữa chừng.")
    lines.append("2. **Nâng cấp Embedding Model**: Chuyển sang `BAAI/bge-m3` (1024 dim, multilingual) để embedding tiếng Việt chính xác hơn.")
    lines.append("3. **Tăng Golden Dataset**: Mở rộng lên 30-50 cặp Q&A bao phủ nhiều tình huống hơn, bao gồm edge cases.")
    lines.append("4. **Fine-tune Reranker**: Sử dụng cross-encoder chuyên biệt cho tiếng Việt (hoặc multilingual) thay vì Jina AI mặc định.")
    lines.append("5. **Triển khai Qdrant**: Chuyển từ JSON file sang Qdrant vector database để tăng tốc độ search và hỗ trợ filtering.")
    lines.append("6. **Hybrid Weight Tuning**: Thử nghiệm các trọng số khác nhau cho semantic vs lexical search (hiện tại là RRF mặc định).")
    lines.append("")
    
    # Write to file
    content = "\n".join(lines)
    RESULTS_PATH.write_text(content, encoding="utf-8")
    print(f"\n[SUCCESS] Results exported to: {RESULTS_PATH}")
    return content


# =============================================================================
# MAIN
# =============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("  RAG Evaluation Pipeline")
    print("  Framework: DeepEval (with manual fallback)")
    print("=" * 60)
    
    # Load golden dataset
    golden_dataset = load_golden_dataset()
    print(f"\n[INFO] Loaded {len(golden_dataset)} test cases from golden dataset")
    
    # Run A/B comparison
    all_results = compare_configs(golden_dataset)
    
    # Export results
    export_results(all_results)
    
    # Print summary
    print("\n" + "=" * 60)
    print("  EVALUATION SUMMARY")
    print("=" * 60)
    for res in all_results:
        print(f"\n  {res['config_name']}:")
        for metric, score in res["scores"].items():
            status = "✅" if score >= 0.7 else "❌"
            print(f"    {status} {metric}: {score:.4f}")
        print(f"    ⏱ Duration: {res['duration_seconds']:.1f}s")
