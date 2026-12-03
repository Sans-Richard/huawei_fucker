"""AgentArts 运行时标准化入口（零密钥入库：支持控制台环境变量或按请求临时传入）"""

import os
import socket
import time
from typing import Any, Dict, Optional

import requests
from agentarts.sdk import AgentArtsRuntimeApp, RequestContext
from agent import BasicAgent

# 实例化华为云 AgentArts 官方运行时应用（自动提供 GET /ping 与 POST /invocations）
app = AgentArtsRuntimeApp()

_env_agent: Optional[BasicAgent] = None


def _get_env_agent() -> BasicAgent:
    """使用 AgentArts 控制台环境变量初始化的单例（延迟创建，保证 /ping 秒级就绪）"""
    global _env_agent
    if _env_agent is None:
        _env_agent = BasicAgent()
    return _env_agent


@app.entrypoint
async def handler(
    payload: Dict[str, Any],
    context: Optional[RequestContext] = None,
) -> Dict[str, Any]:
    """AgentArts 平台标准 POST /invocations 入口

    支持三种调用：
    1. 连通性自检（不调大模型，0.1秒返回）：
       {"mode": "echo", "message": "hello"}
    2. 使用控制台环境变量里的大模型配置：
       {"message": "你好"}
    3. 按请求临时传入大模型配置（不落盘、不打印日志，连控制台环境变量都无需存）：
       {"message": "你好", "model_api_key": "...", "model_url": "...", "model_name": "..."}
    """
    session_id = getattr(context, "session_id", None) if context else None
    query = str(payload.get("message") or payload.get("query") or payload.get("input") or "").strip()

    if payload.get("mode") == "echo":
        return {
            "response": f"[AgentArts Echo OK] 收到消息: {query or '(空)'}",
            "status": "success",
            "mode": "echo",
            "session_id": session_id,
        }

    if payload.get("mode") == "netcheck":
        # 容器内部出网体检（4秒超时，快速定位 DNS / TCP 443 / 代理 / HTTPS 阻塞点）
        targets = payload.get("targets") or [
            ("api.modelarts-maas.com", "https://api.modelarts-maas.com/openai/v1/models"),
            ("maas.qianwenaiapi.com", "https://maas.qianwenaiapi.com/compatible-mode/v1/models"),
        ]
        results = {}
        for host, url in targets:
            item: Dict[str, Any] = {}
            t0 = time.time()
            try:
                infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
                ips = sorted({info[4][0] for info in infos})
                item["dns_ips"] = ips
                item["dns_ms"] = int((time.time() - t0) * 1000)
            except Exception as exc:
                item["dns_error"] = f"{type(exc).__name__}: {exc}"
                results[host] = item
                continue

            t1 = time.time()
            try:
                sock = socket.create_connection((host, 443), timeout=4)
                sock.close()
                item["tcp443"] = f"ok ({int((time.time() - t1) * 1000)}ms)"
            except Exception as exc:
                item["tcp443_error"] = f"{type(exc).__name__}: {exc} ({int((time.time() - t1) * 1000)}ms)"

            t2 = time.time()
            try:
                resp = requests.get(url, timeout=4)
                item["https"] = f"HTTP {resp.status_code} ({int((time.time() - t2) * 1000)}ms)"
            except Exception as exc:
                item["https_error"] = f"{type(exc).__name__}: {exc} ({int((time.time() - t2) * 1000)}ms)"
            results[host] = item

        proxy_env = {
            k: v for k, v in os.environ.items()
            if "proxy" in k.lower() or k in ("MODEL_URL", "MODEL_NAME", "LLM_BASE_URL", "LLM_MODEL_ID")
        }
        return {
            "status": "success",
            "mode": "netcheck",
            "has_model_api_key_env": bool(
                os.getenv("MODEL_API_KEY") or os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY")
            ),
            "env_hints": proxy_env,
            "checks": results,
            "session_id": session_id,
        }

    if not query:
        return {
            "response": "请在请求 JSON 中提供 message 字段，例如 {\"message\": \"你好\"}。",
            "status": "error",
            "session_id": session_id,
        }

    try:
        # 若调用方随请求传入了临时模型凭据，则仅在本次调用的内存中实例化，绝不持久化或打印
        req_api_key = payload.get("model_api_key") or payload.get("api_key")
        req_base_url = payload.get("model_url") or payload.get("base_url")
        req_model_name = payload.get("model_name") or payload.get("model")

        if req_api_key or req_base_url or req_model_name:
            agent = BasicAgent(
                api_key=req_api_key,
                model_url=req_base_url,
                model_name=req_model_name,
            )
        else:
            agent = _get_env_agent()

        reply = await agent.arun(query)
        return {
            "response": reply,
            "status": "success",
            "model": agent.model_name,
            "session_id": session_id,
        }
    except Exception as exc:
        return {
            "response": f"执行出错: {exc}",
            "status": "error",
            "session_id": session_id,
        }


if __name__ == "__main__":
    app.run()
