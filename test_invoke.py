r"""交互式云端/本地两阶段验收脚本（运行后由程序自己问地址与密钥，绝不写入文件也不留命令历史）

直接运行即可：
  .\.venv\Scripts\python.exe test_invoke.py
"""

import argparse
from getpass import getpass
import json
import sys
import time
import requests

from agent import DEFAULT_MODEL_NAME, DEFAULT_MODEL_URL


def clean_str(val: str) -> str:
    s = val.strip()
    if s.startswith("<") and s.endswith(">"):
        s = s[1:-1].strip()
    return s


def main():
    parser = argparse.ArgumentParser(description="交互式验收 AgentArts 最小对话 MVP（密钥不落盘）")
    parser.add_argument("--url", default="", help="可选：直接传 URL，留空则交互式询问")
    parser.add_argument("--session-id", default="mvp-chat-session-001", help="X-Hw-Agentarts-Session-Id")
    args = parser.parse_args()

    print("=" * 60)
    print("🔐 AgentArts 云端最小对话 MVP 验收工具（所有密钥隐藏输入，不落盘）")
    print("=" * 60)

    url = clean_str(args.url)
    if not url:
        url = clean_str(
            input(
                "1) 请输入 AgentArts 运行时接口 URL（回车默认本地 http://127.0.0.1:8080/invocations）:\n> "
            )
            or "http://127.0.0.1:8080/invocations"
        )

    is_local = url.startswith("http://127.0.0.1") or url.startswith("http://localhost")
    runtime_api_key = ""
    if not is_local:
        runtime_api_key = clean_str(getpass("2) 请输入 AgentArts 运行时 API Key（输入不回显，不要带尖括号）: "))

    print("\n3) 模型密钥来源选择：")
    print("   - 若你已在 AgentArts 控制台配置了环境变量，这里直接按【回车跳过】")
    print("   - 若控制台没配环境变量，请输入大模型 API Key（仅随本次请求内存传递）")
    model_api_key = clean_str(getpass("   大模型 MODEL_API_KEY（可选，输入不回显，直接回车跳过）: "))
    model_url = ""
    model_name = ""
    if model_api_key:
        model_url = clean_str(
            input(f"   大模型 Base URL [回车默认 {DEFAULT_MODEL_URL}]: ") or DEFAULT_MODEL_URL
        )
        model_name = clean_str(
            input(f"   大模型 Model Name [回车默认 {DEFAULT_MODEL_NAME}]: ") or DEFAULT_MODEL_NAME
        )

    headers = {
        "Content-Type": "application/json",
        "X-Hw-Agentarts-Session-Id": clean_str(args.session_id),
    }
    if runtime_api_key:
        headers["Authorization"] = (
            runtime_api_key if runtime_api_key.startswith("Bearer ") else f"Bearer {runtime_api_key}"
        )

    print(f"\n🎯 目标接口: {url}")

    # 阶段 1：Echo 连通性自检（不调大模型）
    print("\n[1/2] 验证 网关鉴权 + ARM64 容器存活 (Echo 模式)...")
    t0 = time.time()
    r1 = requests.post(url, headers=headers, json={"mode": "echo", "message": "ping-ok"}, timeout=30)
    print(f"      HTTP {r1.status_code} ({time.time() - t0:.2f}s) -> {r1.text}")
    if r1.status_code == 401:
        print("❌ 鉴权失败 (401)：请检查运行时 API Key 是否复制完整，以及控制台是否选了 API Key 认证。")
        sys.exit(1)
    assert r1.status_code == 200 and r1.json().get("status") == "success", "Echo 阶段未通过！"
    print("      ✅ 阶段 1 通过：AgentArts 网关、API Key 和 ARM64 容器完全正常！")

    # 阶段 2：真实大模型对话
    print("\n[2/2] 验证 容器 -> 大模型真实对话...")
    chat_payload = {"message": "你好，请用一句话做个自我介绍。"}
    if model_api_key:
        chat_payload["model_api_key"] = model_api_key
        chat_payload["model_url"] = model_url
        chat_payload["model_name"] = model_name

    t1 = time.time()
    r2 = requests.post(url, headers=headers, json=chat_payload, timeout=60)
    print(f"      HTTP {r2.status_code} ({time.time() - t1:.2f}s)")
    try:
        data = r2.json()
        print("      返回 JSON:", json.dumps(data, ensure_ascii=False, indent=2))
    except Exception:
        print("      原始返回:", r2.text)
        sys.exit(1)

    if r2.status_code == 200 and data.get("status") == "success":
        print("\n🎉 恭喜！最小对话 MVP 全流程云端验收 100% 通过！")
        print("现在可以直接继续对话（输入 exit 退出）：\n")
        while True:
            try:
                user_msg = input("你: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n已退出。")
                break
            if not user_msg:
                continue
            if user_msg.lower() in ("exit", "quit", "q"):
                print("已退出。")
                break
            chat_payload["message"] = user_msg
            resp = requests.post(url, headers=headers, json=chat_payload, timeout=60)
            try:
                rj = resp.json()
                print(f"AI: {rj.get('response', rj)}\n")
            except Exception:
                print(f"原始返回 ({resp.status_code}): {resp.text}\n")
    else:
        print("\n⚠️ 阶段 1 已通但阶段 2 报错：说明容器正常，请只核对大模型 API Key / Base URL / Model Name，并确认控制台出网选了「公网访问」。")
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except requests.exceptions.SSLError as exc:
        print(f"\n❌ TLS/SSL 握手失败: {exc}", file=sys.stderr)
        print("💡 若在 5 秒左右断开，请在代理软件(Clash/TUN)中将 huaweicloud-agentarts.com 设为直连(DIRECT)，或临时关闭代理后重试。", file=sys.stderr)
        sys.exit(1)
    except Exception as exc:
        print(f"\n❌ 运行失败: {exc}", file=sys.stderr)
        sys.exit(1)
