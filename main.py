"""本地交互式对话测试（程序运行后自动询问 API Key 和 Base URL，绝不保存任何文件）"""

from getpass import getpass
from agent import BasicAgent, DEFAULT_MODEL_NAME, DEFAULT_MODEL_URL


def main():
    print("=" * 55)
    print("🔐 本地对话测试（密钥仅存内存，隐藏输入，绝不写入任何文件）")
    print("=" * 55)

    api_key = getpass("请输入大模型 API Key（输入时不会显示）: ").strip()
    base_url = input(f"请输入 Base URL [回车默认 {DEFAULT_MODEL_URL}]: ").strip() or DEFAULT_MODEL_URL
    model_name = input(f"请输入 Model Name [回车默认 {DEFAULT_MODEL_NAME}]: ").strip() or DEFAULT_MODEL_NAME

    try:
        agent = BasicAgent(api_key=api_key, model_url=base_url, model_name=model_name)
    except Exception as exc:
        print(f"❌ 初始化失败: {exc}")
        return

    print(f"\n✅ 初始化成功！模型: {agent.model_name} @ {agent.model_url}")
    print("输入内容开始对话，输入 exit 或 quit 退出。\n")

    while True:
        try:
            user_text = input("你: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n已退出。")
            break
        if not user_text:
            continue
        if user_text.lower() in ("exit", "quit", "q"):
            print("已退出。")
            break
        try:
            reply = agent.run(user_text)
            print(f"AI: {reply}\n")
        except Exception as exc:
            print(f"❌ 调用失败: {exc}\n")


if __name__ == "__main__":
    main()
