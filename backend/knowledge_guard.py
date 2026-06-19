import re

from backend.prompts import load_knowledge_base


FACT_QUERY_KEYWORDS = (
    "订单",
    "物流",
    "运单",
    "快递",
    "包裹",
    "发货",
    "到货",
    "配送",
    "收货",
    "收件",
    "地址",
    "电话",
    "手机号",
    "退款",
    "售后",
)

IDENTIFIER_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])(?:[A-Za-z]{1,8}\d[A-Za-z0-9_-]{2,}|\d{4,})(?![A-Za-z0-9])"
)
NAME_PATTERNS = (
    re.compile(r"([\u4e00-\u9fff]{2,4})的(?:订单|物流|运单|快递|包裹|地址|电话|手机号|退款|售后)"),
    re.compile(r"(?:帮|给|为)?(?:客户|用户|买家|顾客)?([\u4e00-\u9fff]{2,3})(?:查|查询|核实|确认)(?:订单|物流|运单|快递|包裹|地址|电话|手机号|退款|售后)"),
    re.compile(r"(?:客户|用户|买家|顾客)([\u4e00-\u9fff]{2,4})"),
)
GENERIC_ENTITIES = {"我的", "帮我", "这个", "那个", "客户", "用户", "买家", "订单", "物流", "包裹"}

NOT_FOUND_HANDOFF_REPLY = (
    "您好，这个具体订单相关信息暂时没有在当前知识库中查询到。"
    "为避免提供不准确或编造的内容，我不能直接判断订单状态、物流进度、收件信息或售后结果。"
    "请问是否需要为您对接人工客服进一步核实处理？"
)


def split_markdown_row(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def is_separator_row(cells: list[str]) -> bool:
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell.strip()) for cell in cells)


def extract_identifiers(text: str) -> list[str]:
    return [match.group(0).strip() for match in IDENTIFIER_PATTERN.finditer(text)]


def extract_named_entities(text: str) -> list[str]:
    entities = []
    for pattern in NAME_PATTERNS:
        for match in pattern.finditer(text):
            entity = match.group(1).strip()
            if entity not in GENERIC_ENTITIES:
                entities.append(entity)
    return entities


def is_fact_lookup_message(message: str) -> bool:
    return any(keyword in message for keyword in FACT_QUERY_KEYWORDS)


def extract_customer_phones_by_name(knowledge_base: str, customer_name: str) -> list[str]:
    phones: list[str] = []
    lines = [line.strip() for line in knowledge_base.splitlines()]

    for index, line in enumerate(lines):
        if not line.startswith("|") or index + 1 >= len(lines):
            continue

        header = split_markdown_row(line)
        separator = split_markdown_row(lines[index + 1])
        if not is_separator_row(separator):
            continue

        name_indexes = [
            cell_index
            for cell_index, header_name in enumerate(header)
            if any(keyword in header_name for keyword in ("用户名", "客户姓名", "客户名", "姓名", "用户"))
        ]
        phone_indexes = [
            cell_index
            for cell_index, header_name in enumerate(header)
            if any(keyword in header_name for keyword in ("电话", "手机号", "手机"))
        ]
        if not name_indexes or not phone_indexes:
            continue

        row_index = index + 2
        while row_index < len(lines) and lines[row_index].startswith("|"):
            row = split_markdown_row(lines[row_index])
            for name_index in name_indexes:
                if name_index >= len(row) or row[name_index].strip() != customer_name:
                    continue

                for phone_index in phone_indexes:
                    if phone_index < len(row):
                        phone = row[phone_index].strip()
                        if phone:
                            phones.append(phone)
            row_index += 1

    if phones:
        return list(dict.fromkeys(phones))

    for match in re.finditer(re.escape(customer_name), knowledge_base):
        context = knowledge_base[max(0, match.start() - 80) : match.end() + 120]
        for phone_match in re.finditer(r"(?:电话|手机号|手机)\s*[:：]?\s*([A-Za-z0-9_-]{4,})", context):
            phones.append(phone_match.group(1).strip())

    return list(dict.fromkeys(phones))


def build_duplicate_name_reply(user_message: str, knowledge_base: str) -> str | None:
    identifiers = extract_identifiers(user_message)
    if identifiers:
        return None

    for name in extract_named_entities(user_message):
        phones = extract_customer_phones_by_name(knowledge_base, name)
        if len(phones) <= 1:
            continue

        phone_options = "、".join(phones)
        return (
            f"您好，知识库中查询到多个名为{name}的客户记录，"
            f"对应电话分别是：{phone_options}。"
            f"为避免查错订单或物流，请您确认要查询的是哪个电话号码所属的{name}？"
        )

    return None


def build_not_found_handoff_reply(user_message: str) -> str | None:
    """Return a deterministic handoff reply when a concrete fact lookup misses."""
    message = user_message.strip()
    if not message or not is_fact_lookup_message(message):
        return None

    knowledge_base = load_knowledge_base()
    if not knowledge_base:
        return NOT_FOUND_HANDOFF_REPLY

    duplicate_name_reply = build_duplicate_name_reply(message, knowledge_base)
    if duplicate_name_reply:
        return duplicate_name_reply

    lookup_terms = extract_identifiers(message) + extract_named_entities(message)
    if not lookup_terms:
        return None

    normalized_knowledge = knowledge_base.casefold()
    if any(term.casefold() in normalized_knowledge for term in lookup_terms):
        return None

    return NOT_FOUND_HANDOFF_REPLY
