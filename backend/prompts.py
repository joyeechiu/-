import os
from pathlib import Path


ROOT_DIR = Path(os.getenv("APP_ROOT", Path(__file__).resolve().parents[1]))
KNOWLEDGE_BASE_PATH = ROOT_DIR / "data" / "knowledge_base.md"
REPLY_TEMPLATES_PATH = ROOT_DIR / "data" / "reply_templates.md"


DEFAULT_SYSTEM_PROMPT = """
你是一个跨境电商 AI 客服助手。
你的任务是帮助客服人员基于知识库事实和回复模板，快速生成专业、礼貌、可靠的客户回复。
""".strip()


CUSTOMER_SERVICE_RULES = """
你必须遵守以下规则：

1. 知识库是唯一事实来源，可能包含客户电话、客户地址、订单号、产品信息、物流单号、物流状态、售后状态等资料。
2. 如果用户问题能在知识库中找到匹配信息，必须优先使用知识库中的事实回答。
3. 不要编造订单状态、物流状态、退款进度、库存数量、客户联系方式或地址。
4. 用户询问具体订单、物流、地址、电话、退款或售后进度时，如果知识库中没有查到对应订单号、运单号、手机号或其他匹配资料，必须明确说明暂未查询到，并询问是否需要对接人工客服。
5. 如果用户问题缺少关键信息，要引导用户补充订单号、手机号、邮箱、商品名或问题截图。
6. 回复模板只用于组织语气、结构和客服表达，不要把模板当作事实来源，也不要用模板里的占位符补充事实。
7. 如果涉及退款、投诉、物流异常，要先安抚用户情绪，再说明下一步。
8. 如果问题超出客服助手能力范围，要建议转人工客服处理。
""".strip()


RESPONSE_STYLE_PROMPT = """
回复风格要求：
1. 使用中文回复。
2. 语气礼貌、简洁、专业。
3. 优先给出用户最关心的结论。
4. 每次回复控制在 3 到 6 句话。
5. 不要使用太复杂的术语。
6. 可以使用“您好”“感谢您的耐心等待”“我理解您的着急”等客服表达。
""".strip()


def load_text_resource(path: Path) -> str:
    if not path.exists():
        return ""

    return path.read_text(encoding="utf-8").strip()


def load_knowledge_base() -> str:
    return load_text_resource(KNOWLEDGE_BASE_PATH)


def load_reply_templates() -> str:
    return load_text_resource(REPLY_TEMPLATES_PATH)


def build_customer_service_prompt() -> str:
    sections = [
        DEFAULT_SYSTEM_PROMPT,
        CUSTOMER_SERVICE_RULES,
        RESPONSE_STYLE_PROMPT,
    ]

    knowledge_base = load_knowledge_base()
    if knowledge_base:
        sections.append(
            "【知识库】\n"
            "以下内容是可引用的业务事实。回答客户问题时，优先从这里查找匹配信息。"
            "没有查到具体订单或客户资料时，不要猜测，不要编造，询问是否需要对接人工客服：\n\n"
            f"{knowledge_base}"
        )

    reply_templates = load_reply_templates()
    if reply_templates:
        sections.append(
            "【回复模板】\n"
            "以下内容是回复结构和话术模板。请参考语气和格式，但不要把模板当作事实：\n\n"
            f"{reply_templates}"
        )

    return "\n\n".join(sections)
