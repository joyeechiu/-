import os
from pathlib import Path

import requests
from dotenv import load_dotenv

from backend.knowledge_guard import build_not_found_handoff_reply
from backend.prompts import build_customer_service_prompt


ROOT_DIR = Path(os.getenv("APP_ROOT", Path(__file__).resolve().parents[1]))
ENV_PATH = ROOT_DIR / ".env"


def load_runtime_config() -> tuple[str, str, str]:
    load_dotenv(ENV_PATH, override=True)

    api_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
    base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")
    model = os.getenv("DEEPSEEK_MODEL", "deepseek-chat").strip() or "deepseek-chat"

    if not api_key or api_key in {"你的真实key", "你的key"}:
        raise RuntimeError("请先在页面侧边栏或 .env 中配置真实的 DEEPSEEK_API_KEY")

    return api_key, base_url, model


def get_customer_service_reply(user_message: str) -> str:
    """Call the configured LLM and return a customer-service reply."""
    handoff_reply = build_not_found_handoff_reply(user_message)
    if handoff_reply:
        return handoff_reply

    api_key, base_url, model = load_runtime_config()

    response = requests.post(
        f"{base_url}/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": model,
            "messages": [
                {"role": "system", "content": build_customer_service_prompt()},
                {"role": "user", "content": user_message},
            ],
            "temperature": 0.3,
        },
        timeout=30,
    )
    response.raise_for_status()

    data = response.json()
    return data["choices"][0]["message"]["content"].strip()
