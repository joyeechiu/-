import os
from pathlib import Path

import requests
import streamlit as st
from dotenv import dotenv_values, set_key


ROOT_DIR = Path(os.getenv("APP_ROOT", Path(__file__).resolve().parents[1]))
ENV_PATH = ROOT_DIR / ".env"
DATA_DIR = ROOT_DIR / "data"
KNOWLEDGE_BASE_PATH = DATA_DIR / "knowledge_base.md"
REPLY_TEMPLATES_PATH = DATA_DIR / "reply_templates.md"
API_URL = os.getenv("API_URL", "http://127.0.0.1:8000/chat")


DEFAULT_KNOWLEDGE = """
# 知识库

## 客户资料示例

- 客户姓名：张三
- 电话：13800138000
- 地址：上海市浦东新区世纪大道 100 号
- 邮箱：zhangsan@example.com

## 订单与物流示例

- 订单号：A10001
- 商品：A 商品
- 金额：19 元
- 物流单号：YT123456789CN
- 当前物流状态：已从深圳仓发出，正在运输途中
- 预计到达：3 到 5 个工作日
""".strip()


DEFAULT_TEMPLATES = """
# 回复模板

## 物流查询

您好，已为您查询到相关物流信息：{物流状态或物流单号}。目前包裹处于 {当前状态}，建议您耐心等待物流继续更新。若长时间没有变化，我们可以继续帮您跟进承运商。

## 地址确认

您好，为避免配送错误，请您确认收件信息是否为：{收件人}，{电话}，{地址}。如果需要修改地址，请尽快告知我们新的完整地址。

## 未查询到订单资料

您好，这个具体订单相关信息暂时没有在当前知识库中查询到。为避免提供不准确或编造的内容，我不能直接判断订单状态、物流进度、收件信息或售后结果。请问是否需要为您对接人工客服进一步核实处理？
""".strip()


def read_text_file(path: Path) -> str:
    if not path.exists():
        return ""

    return path.read_text(encoding="utf-8").strip()


def write_text_file(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.strip() + "\n", encoding="utf-8")


def decode_uploaded_bytes(data: bytes) -> str:
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("gb18030", errors="replace")


def combine_uploaded_knowledge_files(uploaded_files: list) -> str:
    sections = ["# 知识库"]
    for index, uploaded_file in enumerate(uploaded_files, start=1):
        content = decode_uploaded_bytes(uploaded_file.read()).strip()
        sections.append(f"## 导入文件 {index}：{uploaded_file.name}\n\n{content}")
    return "\n\n".join(sections)


def seed_data_files() -> None:
    if not KNOWLEDGE_BASE_PATH.exists():
        write_text_file(KNOWLEDGE_BASE_PATH, DEFAULT_KNOWLEDGE)
    if not REPLY_TEMPLATES_PATH.exists():
        write_text_file(REPLY_TEMPLATES_PATH, DEFAULT_TEMPLATES)


def load_app_config() -> dict[str, str]:
    if not ENV_PATH.exists():
        return {}

    return {key: value or "" for key, value in dotenv_values(ENV_PATH).items()}


def save_app_config(api_key: str, base_url: str, model: str) -> None:
    ENV_PATH.touch(exist_ok=True)
    if api_key.strip():
        set_key(str(ENV_PATH), "DEEPSEEK_API_KEY", api_key.strip())
    set_key(str(ENV_PATH), "DEEPSEEK_BASE_URL", base_url.strip() or "https://api.deepseek.com")
    set_key(str(ENV_PATH), "DEEPSEEK_MODEL", model.strip() or "deepseek-chat")


def post_chat(message: str) -> str:
    response = requests.post(API_URL, json={"message": message}, timeout=60)
    data = response.json()
    response.raise_for_status()
    return data.get("reply", "")


st.set_page_config(page_title="跨境电商 AI 客服助手", layout="wide")
seed_data_files()

config = load_app_config()
knowledge_text = read_text_file(KNOWLEDGE_BASE_PATH)
template_text = read_text_file(REPLY_TEMPLATES_PATH)
api_key_configured = bool(config.get("DEEPSEEK_API_KEY", "").strip())

with st.sidebar:
    st.header("应用配置")

    with st.form("api_config_form"):
        api_key = st.text_input(
            "DeepSeek API Key",
            value="",
            type="password",
            placeholder="留空则不覆盖已保存的 Key",
        )
        base_url = st.text_input(
            "Base URL",
            value=config.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        )
        model = st.text_input(
            "模型",
            value=config.get("DEEPSEEK_MODEL", "deepseek-chat"),
        )
        if st.form_submit_button("保存 API 配置", type="primary"):
            save_app_config(api_key, base_url, model)
            st.success("API 配置已保存")
            st.rerun()

    st.divider()
    st.header("知识库")
    uploaded_files = st.file_uploader(
        "选择本地知识库",
        type=["md", "txt", "csv", "json"],
        accept_multiple_files=True,
        help="可一次选择多个文件，例如用户数据、产品数据、物流数据会自动合并为一个知识库。",
    )
    if st.button("导入知识库", type="primary"):
        if not uploaded_files:
            st.warning("请先选择一个或多个本地知识库文件")
        else:
            uploaded_text = combine_uploaded_knowledge_files(uploaded_files)
            write_text_file(KNOWLEDGE_BASE_PATH, uploaded_text)
            st.success(f"已导入 {len(uploaded_files)} 个知识库文件，并自动合并更新")
            st.rerun()

    st.caption("知识库可批量导入多个文件，可包含用户电话、用户地址、订单号、产品物流单号、商品信息等事实资料。具体订单查不到时会建议对接人工客服。")
    st.caption(f"当前知识库：{len(knowledge_text)} 字")

st.title("跨境电商 AI 客服助手")

status_cols = st.columns(4)
status_cols[0].metric("API", "已配置" if api_key_configured else "未配置")
status_cols[1].metric("知识库", f"{len(knowledge_text)} 字")
status_cols[2].metric("回复模板", f"{len(template_text)} 字")
status_cols[3].metric("后端", API_URL.replace("/chat", ""))

chat_tab, template_tab = st.tabs(["客服工作台", "回复模板编辑"])

with chat_tab:
    if "messages" not in st.session_state:
        st.session_state.messages = []

    for item in st.session_state.messages:
        with st.chat_message(item["role"]):
            st.write(item["content"])

    prompt = st.chat_input("输入客户问题，例如：帮客户 A10001 查询物流")
    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.write(prompt)

        with st.chat_message("assistant"):
            with st.spinner("AI 客服正在生成回复..."):
                try:
                    reply = post_chat(prompt)
                except requests.exceptions.RequestException as exc:
                    detail = ""
                    if getattr(exc, "response", None) is not None:
                        try:
                            detail = exc.response.json().get("detail", "")
                        except ValueError:
                            detail = exc.response.text
                    reply = f"请求后端失败：{detail or exc}"
                    st.error(reply)
                else:
                    st.write(reply)

        st.session_state.messages.append({"role": "assistant", "content": reply})

    if st.button("清空对话"):
        st.session_state.messages = []
        st.rerun()

with template_tab:
    with st.form("template_form"):
        edited_templates = st.text_area(
            "回复话术模板",
            value=template_text,
            height=520,
            help="这里只编辑回复结构和表达方式；客户电话、地址、物流单号等事实资料请从左侧导入知识库。具体订单资料查不到时不要编造，建议转人工。",
        )
        saved = st.form_submit_button("保存回复模板", type="primary")
        if saved:
            write_text_file(REPLY_TEMPLATES_PATH, edited_templates)
            st.success("回复模板已保存")
            st.rerun()
