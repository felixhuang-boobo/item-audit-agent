"""工具注册表：统一管理 MCP + 自定义工具"""
from typing import Dict, List
from langchain_core.tools import BaseTool
from app.mcp.client import mcp_manager
from app.logging import get_logger

logger = get_logger(__name__)


class ToolRegistry:
    def __init__(self):
        self._mcp_tools: Dict[str, BaseTool] = {}
        self._custom_tools: Dict[str, BaseTool] = {}

    async def initialize(self) -> None:
        """启动时加载所有工具"""
        # 加载 MCP 工具
        await mcp_manager.initialize()
        self._mcp_tools = mcp_manager.tools

        # 加载自定义工具
        from app.tools import load_custom_tools
        self._custom_tools = load_custom_tools()

        logger.info(
            "工具注册表初始化完成",
            mcp_tools=list(self._mcp_tools.keys()),
            custom_tools=list(self._custom_tools.keys())
        )

    async def shutdown(self) -> None:
        """关闭资源"""
        await mcp_manager.shutdown()

    def get_tools(self, tool_names: List[str]) -> List[BaseTool]:
        """按名称过滤工具"""
        all_tools = {**self._mcp_tools, **self._custom_tools}
        selected = []
        for name in tool_names:
            if name in all_tools:
                selected.append(all_tools[name])
            else:
                logger.warning("工具未找到", tool_name=name)
        return selected

    def get_all_tool_names(self) -> List[str]:
        """获取所有已注册工具名"""
        return list(self._mcp_tools.keys()) + list(self._custom_tools.keys())

    @property
    def is_mcp_connected(self) -> bool:
        return mcp_manager.is_connected


# 全局单例
tool_registry = ToolRegistry()
