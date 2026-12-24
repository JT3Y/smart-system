"""智能客服系统后端（FastAPI + LangChain + DeepSeek + 流式输出）

启动命令（项目根目录执行）：
    uvicorn main:app --reload --port 8000
也支持直接运行本文件：
    python main.py
"""
import json
import uuid

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse, HTMLResponse
from pydantic import BaseModel, Field

from core.conversation import ConversationManager
from services.langchain_service import LangChainChatService
from config import config

# 验证配置（检查 API Key 是否设置）
config.validate()

# 创建 FastAPI 应用
app = FastAPI(
    title="智能客服系统",
    description="LangChain + 流式输出 + 浏览器聊天页",
    version="1.0.0",
)

# 跨域中间件：允许浏览器页面 / 其他前端直接调用
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 对话历史管理器：按 session_id 隔离，最多保留 MAX_HISTORY 轮
conversation_manager = ConversationManager(max_history=config.MAX_HISTORY)

if config.DEEPSEEK_API_KEY:
    langchain_service = LangChainChatService(
        api_key=config.DEEPSEEK_API_KEY,
        base_url=config.DEEPSEEK_BASE_URL,
        model=config.DEEPSEEK_MODEL,
        conversation_manager=conversation_manager,
    )
else:
    langchain_service = None


class ChatRequest(BaseModel):
    """对话请求体"""
    message: str = Field(..., min_length=1, max_length=1000, description="用户消息")
    session_id: str | None = Field(None, description="会话ID，可选")
    temperature: float = Field(0.7, ge=0, le=2, description="温度参数")


def success_response(data=None, msg="success"):
    return {"code": 0, "msg": msg, "data": data}


def error_response(code: int, msg: str, data=None):
    return {"code": code, "msg": msg, "data": data}


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = [
        {"field": ".".join(str(x) for x in e["loc"]), "msg": e["msg"]}
        for e in exc.errors()
    ]
    return JSONResponse(
        status_code=400,
        content=error_response(400, "请求参数校验失败", errors),
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response(exc.status_code, str(exc.detail)),
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content=error_response(500, f"服务器内部错误: {str(exc)}"),
    )


@app.get("/info")
def info():
    return success_response(data={
        "service": "智能客服系统",
        "version": "1.0.0",
        "status": "running",
    })


@app.get("/health")
def health():
    return success_response(data={"status": "healthy"})


@app.get("/", response_class=HTMLResponse)
def chat_page():
    """浏览器聊天页：自动分配 session_id，打字即聊，流式逐字显示"""
    return """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>智能客服 · 小秋秋</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: "Microsoft YaHei", sans-serif; background: #f0f2f5; height: 100vh; display: flex; flex-direction: column; align-items: center; }
  .header { width: 100%; max-width: 720px; padding: 16px; background: #fff; border-bottom: 1px solid #e5e7eb; }
  .header h1 { font-size: 18px; color: #1f2937; }
  .header .sid { font-size: 12px; color: #6b7280; margin-top: 4px; word-break: break-all; }
  #chat { width: 100%; max-width: 720px; flex: 1; overflow-y: auto; padding: 20px 16px; display: flex; flex-direction: column; gap: 12px; }
  .msg { max-width: 80%; padding: 10px 14px; border-radius: 10px; line-height: 1.6; white-space: pre-wrap; }
  .user { align-self: flex-end; background: #10b981; color: #fff; }
  .bot { align-self: flex-start; background: #fff; color: #1f2937; border: 1px solid #e5e7eb; }
  .input-bar { width: 100%; max-width: 720px; padding: 12px; background: #fff; border-top: 1px solid #e5e7eb; display: flex; gap: 8px; }
  #input { flex: 1; padding: 10px 12px; border: 1px solid #d1d5db; border-radius: 8px; font-size: 14px; outline: none; }
  #input:focus { border-color: #10b981; }
  button { padding: 10px 18px; background: #10b981; color: #fff; border: none; border-radius: 8px; cursor: pointer; font-size: 14px; }
  button:disabled { background: #9ca3af; cursor: not-allowed; }
  .cursor { color: #10b981; animation: blink 0.8s infinite; }
  @keyframes blink { 50% { opacity: 0; } }
</style>
</head>
<body>
  <div class="header">
    <h1>🤖 智能客服 · 小秋秋</h1>
    <div class="sid">会话 ID：<span id="sid">生成中…</span></div>
  </div>
  <div id="chat"></div>
  <div class="input-bar">
    <input id="input" placeholder="请输入您的问题，回车发送…" autocomplete="off">
    <button id="send">发送</button>
  </div>

<script>
  let sessionId = localStorage.getItem("chat_session_id");
  if (!sessionId) {
    sessionId = crypto.randomUUID();
    localStorage.setItem("chat_session_id", sessionId);
  }
  document.getElementById("sid").textContent = sessionId;

  const chat = document.getElementById("chat");
  const input = document.getElementById("input");
  const sendBtn = document.getElementById("send");

  function addMsg(text, cls) {
    const div = document.createElement("div");
    div.className = "msg " + cls;
    div.textContent = text;
    chat.appendChild(div);
    chat.scrollTop = chat.scrollHeight;
    return div;
  }

  async function send() {
    const text = input.value.trim();
    if (!text) return;
    input.value = "";
    sendBtn.disabled = true;
    addMsg(text, "user");

    const botDiv = addMsg("", "bot");
    botDiv.textContent = "正在输入…";

    try {
      const resp = await fetch("/api/chat/stream", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text, session_id: sessionId })
      });
      const reader = resp.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let full = "";
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const blocks = buffer.split("\\n\\n");
        buffer = blocks.pop();
        for (const block of blocks) {
          const line = block.trim();
          if (!line.startsWith("data:")) continue;
          const data = line.slice(5).trim();
          try {
            const obj = JSON.parse(data);
            if (obj.done === true) {
              if (obj.session_id) {
                sessionId = obj.session_id;
                localStorage.setItem("chat_session_id", sessionId);
                document.getElementById("sid").textContent = sessionId;
              }
              continue;
            }
            if (obj.content) {
              full += obj.content;
              botDiv.innerHTML = full.replace(/</g, "&lt;") + '<span class="cursor">▍</span>';
              chat.scrollTop = chat.scrollHeight;
            } else if (obj.error) {
              botDiv.textContent = "出错了：" + obj.error;
            }
          } catch (e) {}
        }
      }
      if (!full) botDiv.textContent = "(空回复)";
      else botDiv.textContent = full;
    } catch (e) {
      botDiv.textContent = "请求失败：" + e;
    } finally {
      sendBtn.disabled = false;
      input.focus();
    }
  }

  sendBtn.onclick = send;
  input.addEventListener("keydown", e => { if (e.key === "Enter") send(); });
</script>
</body>
</html>
"""


@app.post("/api/chat")
def chat_api(request: ChatRequest):
    """对话接口（流式输出）：SSE 逐块推送"""
    if langchain_service is None:
        raise HTTPException(status_code=500, detail="LangChain 服务未初始化")

    session_id = request.session_id or str(uuid.uuid4())

    def generate():
        try:
            for chunk in langchain_service.stream_chat(
                session_id=session_id,
                message=request.message,
                temperature=request.temperature,
            ):
                payload = {"content": chunk, "done": False}
                yield f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"

            done_payload = {"content": "[DONE]", "done": True, "session_id": session_id}
            yield f"data: {json.dumps(done_payload, ensure_ascii=False)}\n\n"
        except Exception as e:
            err_payload = {"content": f"❌ 对话异常: {str(e)}", "done": True, "session_id": session_id}
            yield f"data: {json.dumps(err_payload, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.post("/api/chat/stream")
def chat_stream(request: ChatRequest):
    """流式对话接口：SSE 逐块返回"""
    if langchain_service is None:
        raise HTTPException(status_code=500, detail="LangChain 服务未初始化")

    session_id = request.session_id or str(uuid.uuid4())

    def generate():
        try:
            for chunk in langchain_service.stream_chat(
                session_id=session_id,
                message=request.message,
                temperature=request.temperature,
            ):
                payload = {"content": chunk, "done": False}
                yield f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"

            done_payload = {"content": "[DONE]", "done": True, "session_id": session_id}
            yield f"data: {json.dumps(done_payload, ensure_ascii=False)}\n\n"
        except Exception as e:
            err_payload = {"content": f"❌ 流式对话异常: {str(e)}", "done": True, "session_id": session_id}
            yield f"data: {json.dumps(err_payload, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.post("/api/chat/reset")
def reset_chat(session_id: str = "default"):
    """清空指定 session 的对话历史"""
    conversation_manager.clear_session(session_id)
    return success_response(
        data={"session_id": session_id},
        msg="会话历史已重置",
    )


if __name__ == "__main__":
    if langchain_service is None:
        print("⚠️ 请先在 .env 中配置 DEEPSEEK_API_KEY")
    else:
        print("✅ DeepSeek + LangChain 配置成功")
        print("🚀 启动：uvicorn main:app --reload --port 8000")
        uvicorn.run(app, host="127.0.0.1", port=8000)
