"""MCP 客户端：加载配置、连接 MCP Server"""
import os
import re
from typing import Dict, List
from langchain_core.tools import BaseTool
from langchain_mcp_adapters.client import MultiServerMCPClient
from app.config.loader import load_mcp_config
from app.logging import get_logger

logger = get_logger(__name__)


def resolve_env_vars(env_dict: dict) -> dict:
    """解析环境变量占位符 ${VAR}"""
    resolved = {}
    for key, value in env_dict.items():
        if isinstance(value, str):
            resolved[key] = re.sub(
                r'\$\{(\w+)\}',
                lambda m: os.environ.get(m.group(1), ''),
                value
            )
        else:
            resolved[key] = value
    return resolved


class MCPClientManager:
    def __init__(self):
        self._client: MultiServerMCPClient | None = None
        self._tools: Dict[str, BaseTool] = {}
        self._connected: bool = False

    async def initialize(self) -> None:
        """启动时连接 MCP Server 并获取工具"""
        try:
            config = load_mcp_config()
            servers = {}
            for name, server_config in config.items():
                servers[name] = {
                    "command": server_config["command"],
                    "args": server_config["args"],
                    "env": resolve_env_vars(server_config.get("env", {})),
                    "transport": server_config.get("transport", "stdio")
                }

            self._client = MultiServerMCPClient(servers)
            await self._client.__aenter__()
            tools = self._client.get_tools()
            self._tools = {tool.name: tool for tool in tools}
            self._connected = True
            logger.info("MCP Server 连接成功", tool_count=len(self._tools), tools=list(self._tools.keys()))
        except Exception as e:
            self._connected = False
            logger.warning("MCP Server 连接失败", error=str(e))

    async def shutdown(self) -> None:
        """关闭 MCP 连接"""
        if self._client:
            await self._client.__aexit__(None, None, None)

    @property
    def tools(self) -> Dict[str, BaseTool]:
        return self._tools

    @property
    def is_connected(self) -> bool:
        return self._connected


# 全局单例
mcp_manager = MCPClientManager()
