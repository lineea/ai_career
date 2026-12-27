"""大模型调用封装：超时、重试、JSON 模式统一在这里，换供应商只改 .env"""
import json
from typing import Any, Dict, List

from openai import OpenAI

from core.config import settings

_client = None


class AIError(Exception):
    """模型调用失败（网络 / 超时 / 返回非法 JSON），路由层转成 502"""


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(
            api_key=settings.LLM_API_KEY,
            base_url=settings.LLM_BASE_URL,
            timeout=40.0,
            max_retries=1,
        )
    return _client


def chat_json(system: str, user: str, temperature: float = 0.2) -> Dict[str, Any]:
    """要求模型返回 JSON 对象；失败抛 AIError"""
    try:
        resp = _get_client().chat.completions.create(
            model=settings.LLM_MODEL,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=temperature,
            response_format={"type": "json_object"},
        )
        content = resp.choices[0].message.content or ""
        return json.loads(content)
    except json.JSONDecodeError as e:
        raise AIError("模型返回的不是合法 JSON") from e
    except Exception as e:  # 网络 / 超时 / 鉴权等
        raise AIError(f"模型调用失败：{e}") from e


def chat_text(system: str, messages: List[Dict[str, str]], temperature: float = 0.6) -> str:
    """多轮对话，返回纯文本（面试官用 <reply>/<meta> 标签格式，不是 JSON）"""
    try:
        resp = _get_client().chat.completions.create(
            model=settings.LLM_MODEL,
            messages=[{"role": "system", "content": system}] + messages,
            temperature=temperature,
        )
        return resp.choices[0].message.content or ""
    except Exception as e:
        raise AIError(f"模型调用失败：{e}") from e
