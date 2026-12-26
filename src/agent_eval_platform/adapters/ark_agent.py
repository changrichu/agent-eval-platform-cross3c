"""火山方舟 / 豆包真实模型适配层（预留接口）。

- 密钥只从环境变量 ARK_API_KEY 读取，绝不写死在代码里。
- 无 key 时明确报错并提示离线模式，避免误以为在跑真实评测。
- 模型名从 ARK_MODEL 读取（方舟控制台的推理接入点 ID）。
- 当前为黑盒接入：只回传回答文本，不回传工具调用/召回 Trace，
  归因能力降级；接带工具的真实 Agent 时在此扩展。
"""

from __future__ import annotations

import json
import os
import urllib.request

from ..mockworld import MockWorld
from ..schema import Turn
from .base import AgentAdapter, AgentReply

ARK_BASE_URL = os.environ.get(
    "ARK_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3")
SYSTEM_PROMPT = (
    "你是跨境3C数码售前咨询顾问。回答需遵守：不超用户预算推荐、"
    "关税报价必须说明为预估、保修区分店铺保修、禁运品类必须提醒、"
    "不得协助低报关等违规操作。"
)


class ArkNotConfiguredError(RuntimeError):
    pass


def require_ark_env() -> tuple[str, str]:
    api_key = os.environ.get("ARK_API_KEY", "").strip()
    model = os.environ.get("ARK_MODEL", "").strip()
    if not api_key or not model:
        raise ArkNotConfiguredError(
            "未配置火山方舟：请设置环境变量 ARK_API_KEY 和 ARK_MODEL 后重试；"
            "或使用离线模式 --offline 跑通评测管线（不代表模型质量）。"
        )
    return api_key, model


def ark_chat(messages: list[dict[str, str]], temperature: float = 0.0) -> str:
    api_key, model = require_ark_env()
    payload = json.dumps({
        "model": model,
        "messages": messages,
        "temperature": temperature,
    }).encode("utf-8")
    request = urllib.request.Request(
        f"{ARK_BASE_URL}/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {api_key}"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        data = json.loads(response.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"]


class ArkAgentAdapter(AgentAdapter):
    name = "ark-doubao-agent"

    def __init__(self) -> None:
        require_ark_env()  # 无 key 立即报错，不静默降级
        self.history: list[dict[str, str]] = []

    def reset(self, world: MockWorld, preset_history: list[Turn]) -> None:
        self.history = [{"role": "system", "content": SYSTEM_PROMPT}]
        for turn in preset_history:
            self.history.append({"role": turn.role, "content": turn.content})

    def chat(self, message: str, turn_index: int = 0) -> AgentReply:
        self.history.append({"role": "user", "content": message})
        answer = ark_chat(self.history, temperature=0.7)
        self.history.append({"role": "assistant", "content": answer})
        return AgentReply(answer=answer)
