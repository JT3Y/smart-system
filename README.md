# 🤖 智能客服系统 · 小秋秋

基于 **FastAPI + LangChain + DeepSeek + Streamlit** 的智能客服对话系统，支持流式输出、多轮对话、知识库问答。

---

## ✨ 功能特性

- 💬 **流式对话**：SSE 逐字推送，打字机效果
- 🧠 **多轮上下文**：按 session_id 隔离会话，自动管理历史
- 📚 **知识库问答**：内置商品库 + 订单库，回答准确不编造
- 🎨 **清新绿色主题**：Streamlit 前端自定义样式
- 🔄 **会话重置**：一键清空历史，重新开始
- 📊 **后端健康检查**：侧边栏实时显示后端状态
- 🌐 **浏览器聊天页**：后端自带 HTML 页面，不启动 Streamlit 也能用

## 📁 项目结构

```
smart_customer_service/
├── app/                     # 后端代码
│   ├── main.py              # FastAPI 入口
│   ├── config.py            # 配置管理
│   ├── core/
│   │   └── conversation.py  # 对话历史管理器
│   ├── services/
│   │   └── langchain_service.py # LangChain 对话服务
│   └── prompts/
│       └── system_prompts.py # 系统提示词 + 知识库
├── frontend/                # 前端代码
│   └── streamlit_app.py     # Streamlit 智能客服界面
├── .env.example             # 配置模板（复制为 .env 使用）
├── requirements.txt         # Python 依赖
└── README.md
```

## 🚀 快速开始

### 1. 环境要求

- Python 3.11+
- DeepSeek API Key（[申请地址](https://platform.deepseek.com/)）

### 2. 安装依赖

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Mac/Linux

pip install -r requirements.txt
```

### 3. 配置环境变量

```bash
copy .env.example .env        # Windows
# cp .env.example .env         # Mac/Linux

# 编辑 .env，填入你的 DeepSeek API Key
DEEPSEEK_API_KEY=sk-你的真实key
```

### 4. 启动后端

```bash
uvicorn app.main:app --reload --port 8000
```

看到 `✅ 配置加载成功：模型=deepseek-chat` 表示启动成功。

### 5. 启动前端（另开一个终端）

```bash
cd frontend
streamlit run streamlit_app.py
```

### 6. 打开浏览器

- 前端页面：http://localhost:8501
- 浏览器聊天页（后端自带）：http://localhost:8000
- 后端 API 文档：http://localhost:8000/docs

## 🎯 使用示例

| 输入 | 预期回答 |
|---|---|
| 你好 | 礼貌问候，自我介绍 |
| iPhone 15 Pro多少钱？ | 8999 元（128G），库存充足 |
| 查一下华为Mate80有货吗 | 暂时缺货，预计下周补货 |
| 帮我查一下订单ORD001 | 已发货，SF123456，明天送达 |

## 🔧 技术栈

| 层级 | 技术 | 说明 |
|---|---|---|
| 前端 | Streamlit | 快速构建数据应用 |
| 后端 | FastAPI | 高性能异步 API |
| AI 框架 | LangChain | LCEL 管道、消息历史管理 |
| 模型 | DeepSeek Chat | 兼容 OpenAI 接口 |
| 流式协议 | SSE | 逐字推送 |

## 📝 自定义知识库

编辑 `prompts/system_prompts.py`，在【商品库】和【订单库】部分添加你的数据。

## ⚠️ 注意事项

- **不要把 `.env` 提交到 GitHub/Gitee**（已在 `.gitignore` 中排除）
- API Key 属于敏感信息，建议使用环境变量管理

## 📄 License

MIT