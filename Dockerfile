# 华为云 AgentArts 智能体运行时官方规范 Dockerfile（ARM64 最小对话 MVP）
FROM python:3.10-slim

ARG PIP_INDEX_URL=https://pypi.org/simple

ENV DOCKER_CONTAINER=true \
    HUAWEICLOUD_SDK_REGION=cn-southwest-2 \
    AGENTARTS_BIND_IP=0.0.0.0 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt -i "${PIP_INDEX_URL}"

COPY agent.py app.py main.py ./

# 构建阶段校验官方 SDK 与应用入口可正常导入，提前暴露依赖错误
RUN python -c "import agentarts.sdk, langgraph, app; print('AgentArts SDK & LangGraph OK')"

EXPOSE 8080

CMD ["python", "app.py"]
