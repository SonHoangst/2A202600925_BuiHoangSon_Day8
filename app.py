import streamlit as st
import os
from dotenv import load_dotenv

load_dotenv()

# Thiết lập cấu hình trang
st.set_page_config(
    page_title="RAG Drug Law Chatbot",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Import module RAG
try:
    from src.task10_generation import generate_with_citation
    import src.task9_retrieval_pipeline
except ImportError as e:
    st.error(f"Không thể import module RAG. Vui lòng đảm bảo các file code nằm đúng cấu trúc src/. Chi tiết: {e}")
    st.stop()

# Kiểm tra trạng thái API keys
gemini_key = os.getenv("GEMINI_API_KEY", "")
openai_key = os.getenv("OPENAI_API_KEY", "")
jina_key = os.getenv("JINA_API_KEY", "")
pageindex_key = os.getenv("PAGEINDEX_API_KEY", "")

has_gemini = gemini_key and not gemini_key.startswith("gemini_xxx")
has_openai = openai_key and not openai_key.startswith("sk-xxx")
has_jina = jina_key and not jina_key.startswith("jina_xxx")
has_pageindex = pageindex_key and not pageindex_key.startswith("pi_xxx")

# --- SIDEBAR CONFIGURATION ---
with st.sidebar:
    st.title("⚖️ RAG Drug Law")
    st.subheader("Cấu hình & Trạng thái")
    
    st.markdown("---")
    st.markdown("### 🔌 Trạng thái API Keys")
    
    # Hiển thị trạng thái API Keys
    if has_gemini:
        st.success("🟢 Gemini API Key: OK")
    else:
        st.error("🔴 Gemini API Key: Trống")
        
    if has_openai:
        st.success("🟢 OpenAI API Key: OK")
    else:
        st.warning("🟡 OpenAI API Key: Trống/Mặc định")
        
    if has_jina:
        st.success("🟢 Jina Reranker: OK")
    else:
        st.warning("🟡 Jina Reranker: Trống/Mặc định")
        
    if has_pageindex:
        st.success("🟢 PageIndex Key: OK")
    else:
        st.warning("🟡 PageIndex Key: Trống/Mặc định")
        
    st.markdown("---")
    st.markdown("### ⚙️ Tham số truy vấn")
    
    # Thanh trượt cấu hình
    top_k = st.slider("Số lượng tài liệu (top_k)", min_value=1, max_value=10, value=5)
    score_threshold = st.slider("Ngưỡng điểm (score_threshold)", min_value=0.0, max_value=1.0, value=0.3, step=0.05)
    
    st.markdown("---")
    if st.button("🧹 Xóa lịch sử chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()
        
    st.markdown("---")
    st.info("💡 **Gợi ý câu hỏi:**\n"
            "- Hình phạt cho tội tàng trữ ma tuý\n"
            "- Nghệ sĩ nào bị bắt vì ma tuý năm 2024\n"
            "- Quy trình cai nghiện bắt buộc")

# --- MAIN CHAT INTERFACE ---
st.title("⚖️ Trợ Lý Luật Phòng Chống Ma Tuý & Nghệ Sĩ")
st.write("Tra cứu luật phòng chống ma túy Việt Nam và tin tức liên quan đến nghệ sĩ sử dụng trí tuệ nhân tạo (RAG Pipeline).")

# Khởi tạo session state cho chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Hiển thị lịch sử chat
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if "sources" in msg and msg["sources"]:
            with st.expander("📚 Tài liệu tham khảo của câu trả lời này"):
                for idx, src_item in enumerate(msg["sources"], 1):
                    source_name = src_item.get("metadata", {}).get("source", "Nguồn không xác định")
                    doc_type = src_item.get("metadata", {}).get("type", "unknown")
                    score = src_item.get("score", 0.0)
                    st.markdown(f"**[{idx}] {source_name}** (Loại: `{doc_type}`, Độ tương đồng: `{score:.3f}`)")
                    st.caption(src_item.get("content", ""))

# Chat input
if prompt := st.chat_input("Nhập câu hỏi của bạn tại đây..."):
    # Hiển thị tin nhắn của user
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
        
    # Gọi RAG pipeline
    with st.chat_message("assistant"):
        with st.spinner("Đang truy vấn dữ liệu và sinh câu trả lời..."):
            # Ghi đè cấu hình threshold động
            src.task9_retrieval_pipeline.SCORE_THRESHOLD = score_threshold
            
            try:
                result = generate_with_citation(prompt, top_k=top_k)
                answer = result["answer"]
                sources = result["sources"]
                ret_source = result["retrieval_source"]
                
                # Bổ sung thông tin nguồn truy xuất vào giao diện
                st.markdown(answer)
                st.markdown(f"*(Phương thức truy xuất được dùng: **{ret_source.upper()}**)*")
                
                # Hiển thị nguồn
                if sources:
                    with st.expander("📚 Tài liệu tham khảo của câu trả lời này"):
                        for idx, src_item in enumerate(sources, 1):
                            source_name = src_item.get("metadata", {}).get("source", "Nguồn không xác định")
                            doc_type = src_item.get("metadata", {}).get("type", "unknown")
                            score = src_item.get("score", 0.0)
                            st.markdown(f"**[{idx}] {source_name}** (Loại: `{doc_type}`, Độ tương đồng: `{score:.3f}`)")
                            st.caption(src_item.get("content", ""))
                            
                # Lưu vào lịch sử chat
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer,
                    "sources": sources,
                    "retrieval_source": ret_source
                })
            except Exception as e:
                st.error(f"Đã xảy ra lỗi trong quá trình xử lý: {e}")
