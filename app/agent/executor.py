"""Agent 执行器：运行推理循环，处理超时和重试"""
import asyncio
import json
import re
import time
from typing import Any, Dict
from app.config import get_settings
from app.logging import get_logger

logger = get_logger(__name__)

# 重试配置
MAX_RETRIES = 2
RETRY_INTERVAL_SECONDS = 3


async def run_agent(agent, config: dict, context: dict, item_number: str, trace_id: str) -> Dict[str, Any]:
    """运行 Agent 推理循环

    Args:
        agent: LangGraph CompiledGraph 实例
        config: 审核类型配置（含 timeout、max_iterations）
        context: 审核上下文（自由结构 JSON）
        item_number: 商品编号
        trace_id: 追踪 ID

    Returns:
        Agent 输出的结果字典
    """
    timeout = config.get("timeout", 60)
    max_iterations = config.get("max_iterations", 10)

    # 构造用户消息
    user_message = _build_user_message(item_number, context)

    start_time = time.time()

    try:
        # 使用 asyncio.wait_for 实现超时保护
        result = await asyncio.wait_for(
            _invoke_with_retry(agent, user_message, max_iterations, trace_id),
            timeout=timeout
        )

        elapsed = time.time() - start_time

        # 解析 Agent 输出
        output = _parse_agent_output(result)

        logger.info(
            "Agent 推理完成",
            trace_id=trace_id,
            item_number=item_number,
            elapsed_s=round(elapsed, 2),
        )

        return output

    except asyncio.TimeoutError:
        elapsed = time.time() - start_time
        logger.warning(
            "Agent 推理超时",
            trace_id=trace_id,
            item_number=item_number,
            timeout=timeout,
            elapsed_s=round(elapsed, 2)
        )
        raise TimeoutError(f"审核推理超时（{timeout}秒）")

    except Exception as e:
        elapsed = time.time() - start_time
        logger.error(
            "Agent 推理异常",
            trace_id=trace_id,
            item_number=item_number,
            error=str(e),
            elapsed_s=round(elapsed, 2)
        )
        raise


async def _invoke_with_retry(agent, user_message: str, max_iterations: int, trace_id: str) -> dict:
    """带重试的 Agent 调用

    LiteLLM 调用失败时最多重试 MAX_RETRIES 次，每次间隔 RETRY_INTERVAL_SECONDS 秒。
    所有重试失败后抛出最后一次异常。
    """
    config = {"recursion_limit": max_iterations * 2 + 1}  # LangGraph 的 recursion_limit
    last_error = None

    for attempt in range(MAX_RETRIES + 1):
        try:
            result = await agent.ainvoke(
                {"messages": [("user", user_message)]},
                config=config
            )
            return result
        except Exception as e:
            last_error = e
            error_str = str(e).lower()
            # 判断是否为 LLM 调用相关错误（网络、超时、服务端错误）
            is_retryable = any(keyword in error_str for keyword in [
                "connection", "timeout", "502", "503", "504",
                "rate_limit", "overloaded", "internal_server_error",
                "api_error", "service_unavailable"
            ])

            if not is_retryable or attempt >= MAX_RETRIES:
                # 不可重试的错误或已达最大重试次数
                if attempt > 0:
                    logger.warning(
                        "LLM 调用重试全部失败",
                        trace_id=trace_id,
                        attempts=attempt + 1,
                        error=str(e)
                    )
                raise

            logger.warning(
                "LLM 调用失败，准备重试",
                trace_id=trace_id,
                attempt=attempt + 1,
                max_retries=MAX_RETRIES,
                error=str(e),
                retry_after_seconds=RETRY_INTERVAL_SECONDS
            )
            await asyncio.sleep(RETRY_INTERVAL_SECONDS)

    # 理论上不会到这里，但作为安全保障
    raise last_error


def _build_user_message(item_number: str, context: dict) -> str:
    """构造用户消息"""
    parts = [f"请审核商品编号：{item_number}"]

    if context:
        parts.append(f"\n审核上下文：\n```json\n{json.dumps(context, ensure_ascii=False, indent=2)}\n```")

    return "\n".join(parts)


def _parse_agent_output(result: dict) -> dict:
    """解析 Agent 输出，提取最终 JSON 结果"""
    messages = result.get("messages", [])
    if not messages:
        return {"error": "Agent 未产生输出"}

    # 获取最后一条 AI 消息
    last_message = messages[-1]
    content = last_message.content if hasattr(last_message, 'content') else str(last_message)

    # 尝试从内容中提取 JSON
    try:
        # 尝试直接解析
        return json.loads(content)
    except json.JSONDecodeError:
        pass

    # 尝试从 markdown 代码块中提取
    json_match = re.search(r'```(?:json)?\s*\n?(.*?)\n?```', content, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group(1))
        except json.JSONDecodeError:
            pass

    # 无法解析为 JSON，返回原始文本
    return {"raw_output": content, "parse_error": "无法解析为 JSON 格式"}