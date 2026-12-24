"""智能客服系统前端（Streamlit）

启动命令（项目根目录执行）：
    streamlit run streamlit_app.py
"""
import streamlit as st
import requests
import json
import uuid

# ---------- 页面配置 ----------
st.set_page_config(
    page_title="🤖 智能客服系统",
    page_icon="💬",
    layout="centered"
)

# ---------- 清新绿色主题 ----------
st.markdown("""
<style>
    .stApp {
        background: linear-gradient(135deg, #f0fdf4 0%, #ecfdf5 50%, #d1fae5 100%);
    }

    h1 {
        color: #065f46 !important;
        font-weight: 700;
        letter-spacing: 1px;
    }

    .stCaption {
        color: #059669 !important;
    }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #d1fae5 0%, #a7f3d0 100%);
    }
    [data-testid="stSidebar"] h3 {
        color: #064e3b !important;
        border-bottom: 2px solid #10b981;
        padding-bottom: 6px;
    }

    .stButton > button {
        background: linear-gradient(135deg, #10b981, #059669);
        color: white;
        border: none;
        border-radius: 10px;
        font-weight: 600;
        transition: all 0.3s;
    }
    .stButton > button:hover {
        background: linear-gradient(135deg, #059669, #047857);
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(16, 185, 129, 0.3);
    }

    [data-testid="stChatMessage"][data-role="user"] {
        background: linear-gradient(135deg, #34d399, #10b981);
        border-radius: 14px;
        padding: 12px 16px;
        color: white;
        box-shadow: 0 2px 8px rgba(16, 185, 129, 0.25);
    }
    [data-testid="stChatMessage"][data-role="user"] p {
        color: white !important;
    }

    [data-testid="stChatMessage"][data-role="assistant"] {
        background: #ffffff;
        border: 1px solid #a7f3d0;
        border-radius: 14px;
        padding: 12px 16px;
        box-shadow: 0 2px 6px rgba(16, 185, 129, 0.1);
    }

    .stChatInputContainer input {
        border: 2px solid #a7f3d0 !important;
        border-radius: 12px !important;
        background: #ffffff;
    }
    .stChatInputContainer input:focus {
        border-color: #10b981 !important;
        box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.15);
    }

    .stSuccess {
        background: #d1fae5;
        color: #065f46;
        border-left: 4px solid #10b981;
        border-radius: 8px;
    }

    .stError {
        background: #fef2f2;
        color: #991b1b;
        border-left: 4px solid #ef4444;
        border-radius: 8px;
    }

    hr {
        border-color: #a7f3d0 !important;
    }

    code {
        background: #d1fae5 !important;
        color: #065f46 !important;
        padding: 2px 6px;
        border-radius: 4px;
    }
</style>
""", unsafe_allow_html=True)

# ---------- 标题 ----------
st.title("🤖 智能客服系统")
st.caption("💡 基于 DeepSeek + LangChain 的智能客服助手小秋秋")

# ---------- 初始化会话状态 ----------
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "👋 您好！我是智能客服小秋秋，很高兴为您服务！\n\n我可以帮您：\n📦 查询订单状态\n📱 查询产品信息\n🔧 处理退换货\n📞 转接人工客服"}
    ]

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())[:8]

if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None

# ---------- 侧边栏 ----------
with st.sidebar:
    st.markdown("### 🔧 设置")
    st.markdown(f"**会话ID**: `{st.session_state.session_id}`")

    if st.button("🔄 重置对话"):
        try:
            response = requests.post(
                f"http://localhost:8000/api/chat/reset",
                params={"session_id": st.session_state.session_id}
            )
            if response.status_code == 200:
                st.session_state.messages = [
                    {"role": "assistant", "content": "👋 对话已重置，有什么可以帮您的？"}
                ]
                st.rerun()
        except Exception as e:
            st.error(f"重置失败: {str(e)}")

    st.markdown("---")
    st.markdown("### 💡 示例提问")
    examples = [
        "帮我查一下订单ORD001",
        "iPhone 15 Pro多少钱？",
        "查一下华为Mate80有货吗"
    ]
    for ex in examples:
        if st.button(ex, key=ex):
            st.session_state.pending_prompt = ex
            st.rerun()

    st.markdown("---")
    st.markdown("### 📊 系统状态")
    try:
        resp = requests.get("http://localhost:8000/health", timeout=2)
        if resp.status_code == 200:
            st.success("✅ 后端服务正常")
    except:
        st.error("❌ 后端服务未启动")

# ---------- 显示历史消息 ----------
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# ---------- 聊天输入 ----------
prompt = st.chat_input("请输入您的问题...")
if prompt:
    st.session_state.pending_prompt = None
elif st.session_state.pending_prompt:
    prompt = st.session_state.pending_prompt
    st.session_state.pending_prompt = None

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        response_container = st.empty()
        full_response = ""

        try:
            response = requests.post(
                "http://localhost:8000/api/chat/stream",
                json={
                    "message": prompt,
                    "session_id": st.session_state.session_id,
                    "temperature": 0.7
                },
                stream=True,
                timeout=60
            )

            if response.status_code == 200:
                for line in response.iter_lines(decode_unicode=True):
                    if not line:
                        continue
                    if not line.startswith('data:'):
                        continue
                    data_str = line[5:].strip()
                    try:
                        data = json.loads(data_str)
                        if data.get('done') is True:
                            break
                        content = data.get('content', '')
                        if not content:
                            continue
                        full_response += content
                        response_container.markdown(full_response + "▌")
                    except (json.JSONDecodeError, ValueError):
                        pass
                response_container.markdown(full_response)
            else:
                st.error(f"请求失败: {response.status_code}")
                full_response = "服务暂时不可用"
                response_container.markdown(full_response)

        except Exception as e:
            st.error(f"连接失败: {str(e)}")
            full_response = f"连接失败: {str(e)}"
            response_container.markdown(full_response)

        if full_response:
            st.session_state.messages.append({"role": "assistant", "content": full_response})

        st.rerun()
