# item-audit-agent Dockerfile
# 基于 Python 3.11 slim 镜像构建

FROM python:3.11-slim

# 设置环境变量
ENV PYTHONUNBUFFERED=1

# 安装系统依赖和 curl（用于健康检查）
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 安装 uv 工具（MCP Server 通过 uvx 启动）
RUN pip install --no-cache-dir uv

# 设置工作目录
WORKDIR /app

# 先复制依赖文件，利用 Docker 缓存
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制项目文件
COPY . .

# 暴露端口
EXPOSE 8000

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# 启动命令
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
