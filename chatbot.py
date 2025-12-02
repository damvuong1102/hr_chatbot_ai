import streamlit as st
from openai import OpenAI
from pinecone import Pinecone

# ======================================================
# 1. CẤU HÌNH HỆ THỐNG
# ======================================================
st.set_page_config(page_title="HR Chatbot ", page_icon="🌊", layout="wide")
st.title("🌊 Trợ Lý Nhân Sự (Tra cứu kiến thức)")

# API KEY (Dùng bộ Key bạn đã cung cấp)
OPENAI_API_KEY = "tw9nukxDEvClOj8465uggbsvDWQySDt_pBu3iRfENuPoBdVg_lwzkVfMJl9QqJBUA"
PINECONE_API_KEY = "pcsk_3EbqcY_K7LgHZQ5STu3ooM1rGBn" 
PINECONE_INDEX = "hr-chatbot-data"

# ======================================================
# 2. KHỞI TẠO (KẾT NỐI OPENAI & PINECONE)
# ======================================================
@st.cache_resource
def init_system():
    try:
        # Kết nối OpenAI
        client = OpenAI(api_key=OPENAI_API_KEY)
        
        # Kết nối Pinecone
        pc = Pinecone(api_key=PINECONE_API_KEY)
        index = pc.Index(PINECONE_INDEX)
        
        return client, index
    except Exception as e:
        st.error(f"❌ Lỗi kết nối hệ thống: {e}")
        return None, None

client, index = init_system()

# ======================================================
# 3. LOGIC TÌM KIẾM VECTOR 
# ======================================================

def get_knowledge_from_vector(original_query):
    """
    Quy trình RAG:
    1. Dùng GPT viết lại câu hỏi (Query Rewrite) để tối ưu từ khóa.
    2. Embed câu hỏi mới.
    3. Search Pinecone.
    """
    if not client or not index: return None

    # =========================================================
    # BƯỚC 0: TĂNG CƯỜNG TRÍ THÔNG MINH (QUERY REWRITE)
    # =========================================================
    try:
    
        rewrite_prompt = f"""
        Bạn là chuyên gia tìm kiếm dữ liệu nhân sự (Search Expert).
        Nhiệm vụ: Viết lại câu hỏi của người dùng để tối ưu hóa việc tìm kiếm trong Vector Database.
        
        QUY TẮC VIẾT LẠI:
        1. Giữ nguyên các Thực thể chính (Tên người, Tên Team, Mã NV).
        2. Thay thế từ lóng bằng từ chuyên ngành (Ví dụ: "sếp" -> "người quản lý", "lương lậu" -> "chế độ lương thưởng").
        3. Làm rõ ý định câu hỏi (VD: "Bà Hiền?" -> "Thông tin chi tiết về bà Đàm Thị Thu Hiền").
        4. CHỈ TRẢ VỀ CÂU VĂN ĐÃ VIẾT LẠI, KHÔNG GIẢI THÍCH.
        
        Câu hỏi gốc: "{original_query}"
        """
        
        # Dùng gpt-3.5-turbo 
        rewrite_response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": rewrite_prompt}],
            temperature=0.3 # Thấp để bớt sáng tạo linh tinh
        )
        
        optimized_query = rewrite_response.choices[0].message.content.strip()
        
        # In ra terminal để bạn kiểm tra xem nó khôn lên thế nào (Debug)
        print(f"✨ Query Gốc: '{original_query}' \n➡️ Query Tối ưu: '{optimized_query}'")
        
    except Exception as e:
        print(f"⚠️ Lỗi rewrite, dùng query gốc: {e}")
        optimized_query = original_query # Fallback nếu lỗi

    # =========================================================
    # BƯỚC 1: EMBEDDING (DÙNG QUERY ĐÃ TỐI ƯU)
    # =========================================================
    try:
        res = client.embeddings.create(input=optimized_query, model="text-embedding-3-small")
        xq = res.data[0].embedding
        
        # =========================================================
        # BƯỚC 2: SEARCH PINECONE
        # =========================================================
        search_res = index.query(vector=xq, top_k=15, include_metadata=True)
        
        contexts = []
        for match in search_res['matches']:
            if match['score'] > 0.40: 
                contexts.append(match['metadata']['text'])
        
        if not contexts: return None
        return "\n---\n".join(contexts)

    except Exception as e:
        st.error(f"Lỗi tìm kiếm Vector: {e}")
        return None

# ======================================================
# 4. GIAO DIỆN CHAT (MAIN LOOP)
# ======================================================
if "messages" not in st.session_state: st.session_state.messages = []

# Hiển thị lịch sử chat
for msg in st.session_state.messages: 
    st.chat_message(msg["role"]).write(msg["content"])

# Xử lý câu hỏi mới
if prompt := st.chat_input("VD: Team Content làm những việc gì?"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    st.chat_message("user").write(prompt)

    with st.chat_message("assistant"):
        with st.status("Đang tra cứu tri thức (RAG)...", expanded=True) as status:
            
            # --- BƯỚC 1: RETRIEVAL (LẤY CONTEXT TỪ PINECONE) ---
            context_data = get_knowledge_from_vector(prompt)
            
            if not context_data:
                final_response = "Xin lỗi, tôi không tìm thấy thông tin phù hợp trong dữ liệu nhân sự."
                st.write("⚠️ Không tìm thấy dữ liệu vector phù hợp.")
                status.update(label="Hoàn tất (Không có dữ liệu)", state="error")
            else:
                st.write("✅ Đã tìm thấy thông tin liên quan.")
                
                # --- BƯỚC 2: GENERATION (GPT TRẢ LỜI DỰA TRÊN CONTEXT) ---
                system_instruction = f"""
                Bạn là Trợ lý Nhân sự thông minh (HR AI).
                Nhiệm vụ: Trả lời câu hỏi của người dùng CHỈ DỰA TRÊN thông tin được cung cấp dưới đây.
                
                === DỮ LIỆU TÌM ĐƯỢC (CONTEXT) ===
                {context_data}
                ==================================
                
                YÊU CẦU TRẢ LỜI:
                1. **Ngữ nghĩa:** Nếu User hỏi về chức năng/nhiệm vụ của Team/Khối, hãy đọc phần "(Mô tả: ...)" và "(Thuộc nhóm ...)" trong context để trả lời.
                2. **Tra cứu:** Nếu User hỏi thông tin cá nhân (Email, SĐT, Sếp), hãy trích xuất chính xác.
                3. **Trung thực:** Nếu thông tin không có trong Context, hãy nói "Tôi không tìm thấy thông tin này", ĐỪNG BỊA ĐẶT.
                4. **Văn phong:** Chuyên nghiệp, ngắn gọn. Dùng gạch đầu dòng nếu liệt kê danh sách.
                
                CÂU HỎI CỦA USER: "{prompt}"
                """
                
                stream = client.chat.completions.create(
                    model="gpt-4o", # Dùng model mạnh để đọc hiểu tốt
                    messages=[{"role": "user", "content": system_instruction}],
                    stream=True
                )
                final_response = st.write_stream(stream)
                status.update(label="Hoàn tất!", state="complete")
            
    st.session_state.messages.append({"role": "assistant", "content": final_response})