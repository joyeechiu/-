from pathlib import Path

import requests
from dotenv import dotenv_values, set_key
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from backend.llm_client import ENV_PATH, get_customer_service_reply
from backend.prompts import KNOWLEDGE_BASE_PATH, REPLY_TEMPLATES_PATH


app = FastAPI(title="跨境电商 AI 客服助手")


APP_HTML = r"""
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>跨境电商 AI 客服助手</title>
  <style>
    :root { color-scheme: light; font-family: "Microsoft YaHei", "Segoe UI", sans-serif; }
    body { margin: 0; background: #f6f7f9; color: #1f2937; }
    .app { display: grid; grid-template-columns: 360px 1fr; min-height: 100vh; }
    aside { background: #ffffff; border-right: 1px solid #e5e7eb; padding: 20px; overflow: auto; }
    main { padding: 24px; overflow: auto; }
    h1 { margin: 0 0 18px; font-size: 28px; }
    h2 { margin: 22px 0 12px; font-size: 18px; }
    label { display: block; margin: 12px 0 6px; font-size: 14px; font-weight: 600; }
    input, textarea { width: 100%; box-sizing: border-box; border: 1px solid #d1d5db; border-radius: 6px; padding: 10px 12px; font: inherit; background: #fff; }
    textarea { min-height: 160px; resize: vertical; line-height: 1.55; }
    button { border: 0; border-radius: 6px; padding: 10px 14px; font: inherit; font-weight: 600; cursor: pointer; background: #1f6feb; color: white; }
    button.secondary { background: #374151; }
    button.ghost { background: #eef2f7; color: #1f2937; }
    .row { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }
    .status { display: grid; grid-template-columns: repeat(4, minmax(120px, 1fr)); gap: 12px; margin-bottom: 18px; }
    .metric { background: #fff; border: 1px solid #e5e7eb; border-radius: 8px; padding: 14px; }
    .metric strong { display: block; font-size: 22px; margin-top: 6px; }
    .panel { background: #fff; border: 1px solid #e5e7eb; border-radius: 8px; padding: 18px; margin-bottom: 18px; }
    .tabs { display: flex; gap: 8px; margin-bottom: 14px; }
    .tab { background: #eef2f7; color: #1f2937; }
    .tab.active { background: #1f6feb; color: #fff; }
    .hidden { display: none; }
    .chat { height: 440px; overflow: auto; border: 1px solid #e5e7eb; border-radius: 8px; padding: 14px; background: #fbfbfc; margin-bottom: 12px; }
    .msg { max-width: 80%; margin: 10px 0; padding: 10px 12px; border-radius: 8px; white-space: pre-wrap; line-height: 1.55; }
    .user { margin-left: auto; background: #dbeafe; }
    .assistant { background: #ffffff; border: 1px solid #e5e7eb; }
    .note { color: #6b7280; font-size: 13px; line-height: 1.5; }
    .toast { margin-top: 10px; color: #047857; min-height: 20px; }
    .examples { margin: 10px 0 0; padding-left: 18px; color: #4b5563; font-size: 13px; line-height: 1.6; }
    @media (max-width: 980px) { .app { grid-template-columns: 1fr; } aside { border-right: 0; border-bottom: 1px solid #e5e7eb; } .status { grid-template-columns: repeat(2, 1fr); } }
  </style>
</head>
<body>
  <div class="app">
    <aside>
      <h2>应用配置</h2>
      <label for="apiKey">DeepSeek API Key</label>
      <input id="apiKey" type="password" placeholder="填写后点击保存" />
      <label for="baseUrl">Base URL</label>
      <input id="baseUrl" />
      <label for="model">模型</label>
      <input id="model" />
      <div class="row" style="margin-top:14px">
        <button onclick="saveConfig()">保存 API 配置</button>
      </div>
      <div id="configToast" class="toast"></div>

      <h2>知识库</h2>
      <input id="kbFile" type="file" accept=".md,.txt,.csv,.json" multiple />
      <div class="row" style="margin-top:12px">
        <button class="secondary" onclick="importKnowledge()">导入知识库</button>
      </div>
      <p class="note">知识库支持批量导入多个文件，导入后会自动合并、替换并更新当前知识库。具体订单查不到时会建议对接人工客服，不编造回复内容。</p>
      <ul class="examples">
        <li>用户电话号码、邮箱、地址</li>
        <li>订单号、产品物流单号、物流状态</li>
        <li>商品规格、价格、售后规则</li>
      </ul>
      <div id="knowledgeToast" class="toast"></div>
    </aside>

    <main>
      <h1>跨境电商 AI 客服助手</h1>
      <section class="status">
        <div class="metric">API<strong id="apiStatus">未配置</strong></div>
        <div class="metric">知识库<strong id="kbSize">0 字</strong></div>
        <div class="metric">回复模板<strong id="templateSize">0 字</strong></div>
        <div class="metric">服务<strong>本地运行</strong></div>
      </section>

      <div class="tabs">
        <button id="chatTabBtn" class="tab active" onclick="showTab('chat')">客服工作台</button>
        <button id="templateTabBtn" class="tab" onclick="showTab('template')">回复模板编辑</button>
      </div>

      <section id="chatTab" class="panel">
        <div id="chat" class="chat"></div>
        <label for="message">客户问题</label>
        <textarea id="message" placeholder="例如：帮客户 A10001 查询物流，或者确认张三的收件电话和地址"></textarea>
        <div class="row" style="margin-top:12px">
          <button onclick="sendMessage()">发送</button>
          <button class="ghost" onclick="clearChat()">清空对话</button>
        </div>
      </section>

      <section id="templateTab" class="panel hidden">
        <label for="templateText">回复话术模板</label>
        <textarea id="templateText" style="min-height:520px"></textarea>
        <div class="row" style="margin-top:12px">
          <button onclick="saveTemplates()">保存回复模板</button>
        </div>
        <p class="note">这里编辑的是回复结构和表达方式，不是客户事实资料。客户电话、地址、物流单号等请从左侧导入知识库；具体订单资料查不到时不要编造，建议转人工。</p>
      </section>
    </main>
  </div>

  <script>
    const chatEl = document.getElementById("chat");

    function setToast(id, text) {
      const el = document.getElementById(id);
      el.textContent = text;
      setTimeout(() => { el.textContent = ""; }, 2600);
    }

    function showTab(name) {
      document.getElementById("chatTab").classList.toggle("hidden", name !== "chat");
      document.getElementById("templateTab").classList.toggle("hidden", name !== "template");
      document.getElementById("chatTabBtn").classList.toggle("active", name === "chat");
      document.getElementById("templateTabBtn").classList.toggle("active", name === "template");
    }

    function addMessage(role, text) {
      const item = document.createElement("div");
      item.className = `msg ${role}`;
      item.textContent = text;
      chatEl.appendChild(item);
      chatEl.scrollTop = chatEl.scrollHeight;
      return item;
    }

    async function loadConfig() {
      const res = await fetch("/api/config");
      const data = await res.json();
      document.getElementById("baseUrl").value = data.base_url;
      document.getElementById("model").value = data.model;
      document.getElementById("apiStatus").textContent = data.api_key_configured ? "已配置" : "未配置";
    }

    async function saveConfig() {
      const payload = {
        api_key: document.getElementById("apiKey").value,
        base_url: document.getElementById("baseUrl").value,
        model: document.getElementById("model").value
      };
      const res = await fetch("/api/config", { method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload) });
      if (!res.ok) throw new Error(await res.text());
      document.getElementById("apiKey").value = "";
      setToast("configToast", "API 配置已保存");
      await loadConfig();
    }

    async function loadKnowledge() {
      const res = await fetch("/api/knowledge");
      const data = await res.json();
      document.getElementById("kbSize").textContent = `${data.content.length} 字`;
    }

    async function saveKnowledge(content) {
      const res = await fetch("/api/knowledge", { method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({content}) });
      if (!res.ok) throw new Error(await res.text());
      await loadKnowledge();
    }

    async function importKnowledge() {
      const files = Array.from(document.getElementById("kbFile").files);
      if (!files.length) { setToast("knowledgeToast", "请先选择一个或多个本地知识库文件"); return; }
      const sections = await Promise.all(files.map(async (file, index) => {
        const content = (await file.text()).trim();
        return `## 导入文件 ${index + 1}：${file.name}\n\n${content}`;
      }));
      const content = `# 知识库\n\n${sections.join("\n\n")}`;
      await saveKnowledge(content);
      setToast("knowledgeToast", `已导入 ${files.length} 个知识库文件，并自动合并更新`);
    }

    async function loadTemplates() {
      const res = await fetch("/api/templates");
      const data = await res.json();
      document.getElementById("templateText").value = data.content;
      document.getElementById("templateSize").textContent = `${data.content.length} 字`;
    }

    async function saveTemplates() {
      const content = document.getElementById("templateText").value;
      const res = await fetch("/api/templates", { method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({content}) });
      if (!res.ok) throw new Error(await res.text());
      setToast("knowledgeToast", "回复模板已保存");
      await loadTemplates();
    }

    async function sendMessage() {
      const input = document.getElementById("message");
      const message = input.value.trim();
      if (!message) return;
      input.value = "";
      addMessage("user", message);
      const pending = addMessage("assistant", "AI 客服正在生成回复...");
      try {
        const res = await fetch("/chat", { method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({message}) });
        const data = await res.json();
        pending.textContent = res.ok ? data.reply : `请求后端失败：${data.detail || res.statusText}`;
      } catch (err) {
        pending.textContent = `请求后端失败：${err}`;
      }
    }

    function clearChat() {
      chatEl.innerHTML = "";
    }

    loadConfig();
    loadKnowledge();
    loadTemplates();
  </script>
</body>
</html>
"""


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)


class ChatResponse(BaseModel):
    reply: str


class ConfigRequest(BaseModel):
    api_key: str = ""
    base_url: str = "https://api.deepseek.com"
    model: str = "deepseek-chat"


class ConfigResponse(BaseModel):
    api_key_configured: bool
    base_url: str
    model: str


class TextResourceRequest(BaseModel):
    content: str = ""


class TextResourceResponse(BaseModel):
    content: str


def read_text_file(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8").strip()


def write_text_file(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.strip() + "\n", encoding="utf-8")


def read_config() -> dict[str, str]:
    if not ENV_PATH.exists():
        return {}
    return {key: value or "" for key, value in dotenv_values(ENV_PATH).items()}


@app.get("/", response_class=HTMLResponse)
def desktop_app() -> str:
    return APP_HTML


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/config", response_model=ConfigResponse)
def get_config() -> ConfigResponse:
    config = read_config()
    api_key = config.get("DEEPSEEK_API_KEY", "").strip()
    return ConfigResponse(
        api_key_configured=bool(api_key),
        base_url=config.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        model=config.get("DEEPSEEK_MODEL", "deepseek-chat"),
    )


@app.post("/api/config", response_model=ConfigResponse)
def save_config(request: ConfigRequest) -> ConfigResponse:
    ENV_PATH.touch(exist_ok=True)
    if request.api_key.strip():
        set_key(str(ENV_PATH), "DEEPSEEK_API_KEY", request.api_key.strip())
    set_key(str(ENV_PATH), "DEEPSEEK_BASE_URL", request.base_url.strip() or "https://api.deepseek.com")
    set_key(str(ENV_PATH), "DEEPSEEK_MODEL", request.model.strip() or "deepseek-chat")
    return get_config()


@app.get("/api/knowledge", response_model=TextResourceResponse)
def get_knowledge() -> TextResourceResponse:
    return TextResourceResponse(content=read_text_file(KNOWLEDGE_BASE_PATH))


@app.post("/api/knowledge", response_model=TextResourceResponse)
def save_knowledge(request: TextResourceRequest) -> TextResourceResponse:
    write_text_file(KNOWLEDGE_BASE_PATH, request.content)
    return get_knowledge()


@app.get("/api/templates", response_model=TextResourceResponse)
def get_templates() -> TextResourceResponse:
    return TextResourceResponse(content=read_text_file(REPLY_TEMPLATES_PATH))


@app.post("/api/templates", response_model=TextResourceResponse)
def save_templates(request: TextResourceRequest) -> TextResourceResponse:
    write_text_file(REPLY_TEMPLATES_PATH, request.content)
    return get_templates()


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    message = request.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="message 不能为空")

    try:
        reply = get_customer_service_reply(message)
    except requests.exceptions.RequestException as exc:
        raise HTTPException(status_code=502, detail=f"调用大模型失败：{exc}") from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except (KeyError, IndexError, TypeError) as exc:
        raise HTTPException(status_code=502, detail="大模型返回格式异常") from exc

    return ChatResponse(reply=reply)
