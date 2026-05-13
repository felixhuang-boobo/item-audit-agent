# item-audit-agent

通用商品审核 Agent 服务  一个通用框架 + N 个 Prompt 模板 = N 种审核能力。

## 项目简介

item-audit-agent 是基于 LangGraph 构建的通用商品审核引擎。核心设计理念是将审核逻辑从代码中解耦到 Prompt 模板配置中，通过 FastAPI 暴露 HTTP 接口，内部使用 LangGraph 的 `create_react_agent` 构建 ReAct 推理循环。Agent 可自主调用 MCP 工具（如 SQL 查询）和自定义工具（如图片分析）完成审核任务。

**新增审核类型无需修改代码**，只需：创建 Prompt 模板  注册到配置文件  重启服务。

## 技术栈

| 组件 | 技术选型 | 版本 |
|------|----------|------|
| Web 框架 | FastAPI | 0.115+ |
| Agent 框架 | LangGraph | 0.2+ |
| LLM 客户端 | langchain-openai（对接 LiteLLM） | 0.2+ |
| MCP 适配 | langchain-mcp-adapters | 0.1+ |
| 数据校验 | Pydantic | 2.0+ |
| 异步 HTTP | httpx | 0.27+ |
| 配置管理 | pyyaml + python-dotenv | - |
| 日志 | structlog | 24.0+ |
| 容器 | Docker + uv | - |
| Python | 3.11+ | - |


## 系统架构

```mermaid
flowchart TD
    A[Java 业务系统<br/>central-sellerportal-service] -->|POST /api/v1/audit<br/>audit_type + item_number + context| B[FastAPI Router]
    B --> C{audit_type 已注册?}
    C -->|否| D[返回 400]
    C -->|是| E[Agent Factory]
    E --> F[加载 Prompt 模板<br/>_base.md + 类型模板]
    E --> G[从 Tool Registry 过滤工具]
    F --> H[create_react_agent]
    G --> H
    H --> I[Agent Executor<br/>ReAct 推理循环]
    I --> J[MCP Server<br/>sql-query via stdio]
    I --> K[LiteLLM Proxy<br/>多模态 LLM]
    I --> L[自定义工具<br/>image_analysis 等]
    I --> M[返回 JSON 结果<br/>trace_id + elapsed_ms + result]
    M --> A
```

## 数据流转

```mermaid
sequenceDiagram
    participant Java as Java 审核系统
    participant API as FastAPI Server
    participant Factory as Agent Factory
    participant Agent as LangGraph Agent
    participant MCP as MCP Server (sql-query)
    participant LLM as LiteLLM Proxy

    Java->>API: POST /api/v1/audit<br/>{audit_type, item_number, context}
    API->>API: 生成/提取 trace_id
    API->>Factory: create_audit_agent(audit_type)
    Factory->>Factory: 加载 Prompt 模板
    Factory->>Factory: 过滤工具列表
    Factory-->>API: agent + config
    API->>Agent: run_agent(context, item_number)
    
    loop ReAct 推理循环 (最多 N 轮)
        Agent->>LLM: 思考：需要什么信息？
        LLM-->>Agent: 决定调用工具
        alt 查询数据库
            Agent->>MCP: execute_sql_query(...)
            MCP-->>Agent: 查询结果
        else 分析图片
            Agent->>LLM: 多模态分析(image_url)
            LLM-->>Agent: 图片分析结果
        end
        Agent->>LLM: 综合分析，是否足够判断？
        LLM-->>Agent: 继续/输出结论
    end
    
    Agent-->>API: JSON 结果 {decision, confidence, reasoning}
    API-->>Java: AuditResponse {trace_id, audit_type, elapsed_ms, result}
```

## 快速启动

### 本地开发

```bash
# 1. 克隆项目
cd d:\code\item-audit-agent

# 2. 创建虚拟环境
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/macOS

# 3. 复制环境变量配置
cp .env.example .env
# 编辑 .env 填入实际配置

# 4. 安装依赖
pip install -e .

# 5. 启动服务
uvicorn app.main:app --reload
```

### Docker 部署

```bash
# 1. 复制环境变量配置
cp .env.example .env
# 编辑 .env 填入实际配置

# 2. 构建并启动
docker compose up -d

# 3. 查看日志
docker compose logs -f

# 4. 停止服务
docker compose down
```

## API 接口说明

### POST /api/v1/audit  通用审核接口

**请求示例：**

```json
{
  "audit_type": "new_item_audit",
  "item_number": "SKU123456",
  "context": {
    "rule_results": [
      {"rule": "title_check", "passed": false, "detail": "标题包含违禁词"}
    ],
    "image_urls": [
      "https://cdn.example.com/item/123/main.jpg"
    ]
  }
}
```

**响应示例：**

```json
{
  "trace_id": "550e8400-e29b-41d4-a716-446655440000",
  "audit_type": "new_item_audit",
  "elapsed_ms": 12300,
  "result": {
    "decision": "reject",
    "confidence": 0.92,
    "reasoning": "标题包含违禁词，且主图存在竞品水印",
    "suggestions": [
      "修改标题，移除违禁词",
      "更换主图，去除水印"
    ]
  }
}
```

**请求头：**
- `X-Trace-Id`（可选）：自定义追踪 ID，不传则自动生成 UUID

**错误码：**
- `400`  不支持的审核类型
- `429`  并发请求超限
- `504`  审核超时

### GET /health  健康检查

```json
{
  "status": "healthy",
  "mcp_connected": true,
  "litellm_available": true
}
```

### GET /api/v1/audit-types  审核类型列表

```json
{
  "audit_types": [
    {"key": "new_item_audit", "name": "新品审核"},
    {"key": "price_audit", "name": "价格审核"},
    {"key": "image_audit", "name": "图片审核"},
    {"key": "update_audit", "name": "商品更新审核"},
    {"key": "category_recommendation", "name": "分类推荐"}
  ]
}
```

## 配置说明

| 变量名 | 必需 | 默认值 | 说明 |
|--------|------|--------|------|
| LITELLM_BASE_URL | 是 | - | LiteLLM Proxy 地址 |
| LITELLM_API_KEY | 是 | - | LiteLLM API Key |
| DEFAULT_MODEL | 否 | claude-sonnet-4-20250514 | 默认 LLM 模型 |
| SQL_MCP_ENVIRONMENTS | 是 | - | MCP sql-query 数据库连接 JSON |
| LOG_LEVEL | 否 | DEBUG | 日志级别 |
| MAX_CONCURRENT_REQUESTS | 否 | 10 | 最大并发请求数 |
| HOST | 否 | 0.0.0.0 | 服务监听地址 |
| PORT | 否 | 8000 | 服务监听端口 |

## 扩展指南

### 新增审核类型

无需修改任何代码，只需 3 步：

**1. 创建 Prompt 模板**

在 `app/prompts/` 目录下创建 Markdown 文件，例如 `brand_audit.md`：

```markdown
## 审核类型：品牌审核

## 判断标准
- 品牌授权是否有效
- 品牌 Logo 是否规范使用

## 推理步骤
1. 查询品牌授权信息
2. 分析品牌使用情况
3. 综合判断

## 输出格式
{
  "decision": "approve | reject | manual",
  "confidence": 0.0,
  "reasoning": "推理过程",
  "suggestions": ["建议"]
}
```

**2. 注册到 audit_types.yaml**

在 `app/config/audit_types.yaml` 中添加配置：

```yaml
  brand_audit:
    name: "品牌审核"
    prompt_template: "prompts/brand_audit.md"
    tools: ["execute_sql_query", "brand_check", "image_analysis"]
    max_iterations: 8
    timeout: 45
```

**3. 重启服务**

```bash
docker compose restart
```

### 新增自定义工具

**1. 创建工具文件**

在 `app/tools/` 目录下创建 Python 文件：

```python
# app/tools/my_tool.py
from langchain_core.tools import tool

@tool
def my_tool(param1: str) -> str:
    """工具描述（Agent 根据此描述决定何时调用）。"""
    try:
        result = do_something(param1)
        return f"结果: {result}"
    except Exception as e:
        return f"工具调用失败: {str(e)}"
```

**2. 导出工具**

在 `app/tools/__init__.py` 中注册：

```python
from app.tools.my_tool import my_tool

def load_custom_tools() -> dict:
    return {
        # ... 已有工具
        "my_tool": my_tool,
    }
```

**3. 在审核类型中引用**

在 `app/config/audit_types.yaml` 对应审核类型的 `tools` 列表中添加工具名。

### 新增 MCP Server

**1. 配置 mcp_servers.yaml**

在 `app/config/mcp_servers.yaml` 中添加新的 MCP Server 配置：

```yaml
mcp_servers:
  sql-query:
    transport: "stdio"
    command: "uvx"
    args:
      - "--index-url"
      - "https://nexus.yamibuy.net/repository/pypi-public/simple/"
      - "yami-sql-mcp"
    env:
      SQL_MCP_ENVIRONMENTS: "${SQL_MCP_ENVIRONMENTS}"

  # 新增 MCP Server 示例
  my-mcp-server:
    transport: "stdio"
    command: "uvx"
    args:
      - "my-mcp-package"
    env:
      MY_ENV_VAR: "${MY_ENV_VAR}"
```

**2. 添加环境变量**

在 `.env` 文件中添加新 MCP Server 所需的环境变量。

**3. 重启服务**

重启后新 MCP Server 的工具自动注册到 Tool Registry，可在审核类型的 `tools` 列表中引用。

## 项目结构概览

```
item-audit-agent/
 app/
    __init__.py
    main.py                     # FastAPI 应用入口
    api/
       router.py              # 路由定义
       models.py             # 请求/响应模型
    agent/
       factory.py            # Agent 工厂
       executor.py           # Agent 执行器
    tools/
       registry.py           # 工具注册表
       image_analysis.py     # 图片分析工具
       watermark_detection.py # 水印检测工具
       brand_check.py        # 品牌校验工具
       price_comparison.py   # 价格对比工具
       diff_analysis.py      # 变更差异分析工具
    mcp/
       client.py             # MCP 客户端
    config/
       settings.py           # 环境变量配置
       audit_types.yaml      # 审核类型注册表
       mcp_servers.yaml      # MCP Server 配置
    prompts/
       _base.md              # 公共基础 Prompt
       new_item_audit.md     # 新品审核
       price_audit.md        # 价格审核
       image_audit.md        # 图片审核
       update_audit.md       # 商品更新审核
       category_recommendation.md  # 分类推荐
    logging/
        structured.py         # 结构化 JSON 日志
 tests/
    test_api.py
    test_agent.py
    test_tools.py
 .env.example                   # 环境变量示例
 Dockerfile
 docker-compose.yml
 pyproject.toml
 requirements.txt
 README.md
```
