# AgentArts 最小对话 MVP（零落盘密钥 · 官方 `agentarts-sdk` + LangGraph + GitHub ARM64 自动打包）

严格对照华为云官方文档 [《入门示例：创建基础对话智能体》](https://support.huaweicloud.com/highcode-agentarts/agentarts_10_056.html) 构建的纯对话最小闭环。

> 🔐 **安全设计**：仓库、Docker 镜像与本地硬盘中**不存放任何 `.env` 或 API Key 文件**！本地与云端验收脚本启动后均由程序通过 `getpass` 隐藏输入交互询问 `API Key`、`Base URL` 与 `Model Name`，用完即内存释放。

---

## 目录结构

```text
agentarts-chat-mvp/
├── agent.py                              # LangGraph 基础对话智能体（支持动态传参或读取云端控制台环境变量）
├── app.py                                # 华为官方 AgentArtsRuntimeApp 封装（自动托管 GET /ping 和 POST /invocations）
├── main.py                               # 本地交互式对话测试（自动问 API Key / Base URL / Model Name）
├── requirements.txt                      # 精简核心依赖（langgraph + langchain-openai + agentarts-sdk）
├── Dockerfile                            # python:3.10-slim 官方规范 ARM64 镜像
├── test_invoke.py                        # 交互式云端/本地两阶段验收与对话工具（不落盘、不留命令历史）
└── .github/workflows/build-push-swr.yml  # GitHub 免费原生 ARM64 自动打包推送华为云 SWR
```

---

## 手把手 5 步走通全流程

### 第 1 步：先在本地 10 秒验证你的大模型 Key 和 Base URL 能用
直接运行（程序会自动隐藏输入问你要 API Key、Base URL 和模型名，不写任何文件）：
```powershell
cd d:\mylibrary\ict1\agentarts-chat-mvp
.\.venv\Scripts\python.exe main.py
```
能正常跟 AI 聊上天，就说明你的 **API Key、Base URL、Model Name 100% 有效**！

---

### 第 2 步：建 GitHub 公开仓库并配置 3 个 SWR Secrets
1. 在 GitHub 新建一个 **Public（公开）** 仓库（例如 `agentarts-chat-mvp`）。
   - *说明：GitHub 免费原生 ARM64 Runner（`ubuntu-24.04-arm`）面向公开仓库免费；本仓库代码里**没有任何 API Key 或 `.env`**。*
2. 在仓库 **Settings → Secrets and variables → Actions → New repository secret** 添加 3 个加密 Secret（存在 GitHub 加密托管区，不进代码仓库）：
   - `SWR_ORG`：西南-贵阳一 SWR 组织名（如 `scu_fucker`）
   - `SWR_USERNAME`：SWR 登录指令 `-u` 后面的用户名
   - `SWR_PASSWORD`：SWR 登录指令 `-p` 后面的密码

---

### 第 3 步：推送代码，触发 GitHub Actions 自动构建 ARM64 镜像推 SWR
```powershell
cd d:\mylibrary\ict1\agentarts-chat-mvp
git init
git add .
git commit -m "init minimal AgentArts chat MVP"
git branch -M main
git remote add origin https://github.com/<你的GitHub用户名>/<仓库名>.git
git push -u origin main
```
去 GitHub **Actions** 等约 2 分钟变绿，从最后一步日志复制完整镜像地址（例如 `swr.cn-southwest-2.myhuaweicloud.com/<组织名>/agentarts-chat-mvp:v1.0.1`）。

---

### 第 4 步：在华为云 AgentArts 控制台托管运行时
打开 [AgentArts 控制台（西南-贵阳一）](https://console.huaweicloud.com/agentarts/?region=cn-southwest-2#/home/overview) → **托管与运行 → 智能体运行时 → 托管智能体**：
- **名称**：`chat-mvp`
- **镜像**：选择刚推送的非 `latest` 镜像（如 `:v1.0.1`）
- **入站协议**：`HTTP`｜**路由配置**：保持默认 **`精确匹配`**
- **入站身份认证**：`API Key`｜**出网网络**：**`公网访问`**｜**端口**：`8080`
- **环境变量**：**二选一均可**
  - *方式 A*：什么环境变量都不填！第 5 步由 `test_invoke.py` 交互询问并临时传给云端；
  - *方式 B*：在华为云控制台里填 `MODEL_API_KEY`、`MODEL_NAME`、`MODEL_URL`（仅由华为云加密保存，不进 GitHub）。
- **日志（LTS）**：建议开启，排错方便。

等待状态变为 **正常（Normal）**，复制 **运行时接口 URL**，并点开 **URN** 复制 **运行时 API Key**。

---

### 第 5 步：交互式一键验收并直接开聊！
⚠️ 先在代理软件（Clash/TUN）中将 `huaweicloud-agentarts.com` 设为 **直连（DIRECT）**，或临时关闭代理/TUN 模式。

直接运行（不用在命令行拼接任何密钥，程序会一步步问你并隐藏输入）：
```powershell
cd d:\mylibrary\ict1\agentarts-chat-mvp
.\.venv\Scripts\python.exe test_invoke.py
```
- **阶段 1（Echo 自检）** 通过 → 证明网关、API Key、ARM64 容器全通；
- **阶段 2（真实对话）** 通过 → 证明云端容器调用大模型全通，且终端直接进入实时对话模式！
