"""自定义工具：联网搜索（支持 Tavily 优先，DuckDuckGo 降级）"""
import os
from langchain_core.tools import tool
from app.logging import get_logger

logger = get_logger(__name__)


def _get_search_backend():
    """根据环境变量选择搜索后端：Tavily 优先，DuckDuckGo 降级"""
    tavily_key = os.getenv("TAVILY_API_KEY", "")
    if tavily_key:
        return "tavily"
    return "duckduckgo"


@tool
async def web_search(query: str) -> str:
    """搜索互联网获取最新信息。

    适用场景：
    - 验证品牌真实性（搜索品牌官网、官方渠道）
    - 对比市场价格（搜索同款商品在其他平台的售价）
    - 检查商品合规性（搜索相关法规、召回信息）
    - 验证商品描述真实性（搜索产品规格、成分信息）
    - 查询品牌授权关系（搜索品牌授权经销商列表）

    注意：优先使用数据库查询工具，仅在数据库无法满足时使用联网搜索。

    Args:
        query: 搜索关键词，建议使用英文以获得更好的搜索结果

    Returns:
        搜索结果摘要
    """
    backend = _get_search_backend()
    logger.info("执行联网搜索", query=query, backend=backend)

    try:
        if backend == "tavily":
            return await _search_tavily(query)
        else:
            return await _search_duckduckgo(query)
    except Exception as e:
        error_msg = f"联网搜索失败（{backend}）：{str(e)}"
        logger.warning(error_msg, query=query)
        # Tavily 失败时尝试降级到 DuckDuckGo
        if backend == "tavily":
            logger.info("Tavily 搜索失败，降级到 DuckDuckGo", query=query)
            try:
                return await _search_duckduckgo(query)
            except Exception as fallback_err:
                return f"联网搜索失败（所有后端均不可用）：Tavily={e}, DuckDuckGo={fallback_err}"
        return error_msg


async def _search_tavily(query: str) -> str:
    """使用 Tavily 搜索"""
    from tavily import AsyncTavilyClient

    client = AsyncTavilyClient(api_key=os.getenv("TAVILY_API_KEY"))
    response = await client.search(
        query=query,
        search_depth="advanced",
        max_results=5,
        include_answer=True,
    )

    # 格式化结果
    parts = []
    if response.get("answer"):
        parts.append(f"## 摘要\n{response['answer']}\n")

    results = response.get("results", [])
    if results:
        parts.append("## 搜索结果")
        for i, r in enumerate(results, 1):
            parts.append(f"\n### {i}. {r.get('title', '无标题')}")
            parts.append(f"来源: {r.get('url', '')}")
            parts.append(f"内容: {r.get('content', '无内容')}")

    return "\n".join(parts) if parts else "未找到相关搜索结果"


async def _search_duckduckgo(query: str) -> str:
    """使用 DuckDuckGo 搜索（免费，无需 API Key）"""
    from duckduckgo_search import AsyncDDGS

    async with AsyncDDGS() as ddgs:
        results = []
        async for r in ddgs.atext(query, max_results=5):
            results.append(r)

    if not results:
        return "未找到相关搜索结果"

    # 格式化结果
    parts = ["## 搜索结果"]
    for i, r in enumerate(results, 1):
        parts.append(f"\n### {i}. {r.get('title', '无标题')}")
        parts.append(f"来源: {r.get('href', '')}")
        parts.append(f"内容: {r.get('body', '无内容')}")

    return "\n".join(parts)
