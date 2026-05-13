"""Agent 工厂：根据 audit_type 组装 Agent"""
import asyncio
from langgraph.prebuilt import create_react_agent
from langchain_openai import ChatOpenAI
from app.config import get_settings
from app.config.loader import get_audit_config
from app.prompts import load_prompt
from app.tools.registry import tool_registry
from app.logging import get_logger

logger = get_logger(__name__)


def get_llm() -> ChatOpenAI:
    """获取 LLM 实例（对接 LiteLLM Proxy）"""
    settings = get_settings()
    return ChatOpenAI(
        model=settings.DEFAULT_MODEL,
        base_url=settings.LITELLM_BASE_URL,
        api_key=settings.LITELLM_API_KEY,
        temperature=0.1,  # 审核场景需要确定性
        max_retries=0,  # 重试在 executor 层处理
    )


async def create_audit_agent(audit_type: str):
    """根据审核类型创建 Agent 实例

    Args:
        audit_type: 审核类型 key（如 new_item_audit）

    Returns:
        tuple: (LangGraph CompiledGraph 实例, 审核类型配置字典)
    """
    # 1. 加载审核类型配置
    config = get_audit_config(audit_type)

    # 2. 加载 Prompt 模板（_base.md + 类型模板）
    system_prompt = load_prompt(config["prompt_template"])

    # 3. 从工具注册表过滤可用工具
    tools = tool_registry.get_tools(config["tools"])

    logger.info(
        "创建 Agent 实例",
        audit_type=audit_type,
        tools_count=len(tools),
        tools=[t.name for t in tools],
        max_iterations=config["max_iterations"]
    )

    # 4. 创建 LangGraph Agent
    model = get_llm()
    agent = create_react_agent(
        model=model,
        tools=tools,
        prompt=system_prompt,
    )

    return agent, config
