"""环境变量配置：使用 pydantic-settings 定义 Settings 类，启动时校验必需变量"""

import sys
from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """应用配置，从环境变量和 .env 文件加载"""

    # LiteLLM Proxy 配置（必需）
    LITELLM_BASE_URL: str
    LITELLM_API_KEY: str

    # 默认 LLM 模型
    DEFAULT_MODEL: str = "claude-sonnet-4-20250514"

    # MCP sql-query 数据库连接 JSON（必需）
    SQL_MCP_ENVIRONMENTS: str

    # 联网搜索 Tavily API Key（可选，不配置则降级到 DuckDuckGo）
    TAVILY_API_KEY: str = ""

    # 日志级别
    LOG_LEVEL: str = "DEBUG"

    # 最大并发请求数
    MAX_CONCURRENT_REQUESTS: int = 10

    # 服务监听地址
    HOST: str = "0.0.0.0"

    # 服务监听端口
    PORT: int = 8000

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
    }


@lru_cache
def get_settings() -> Settings:
    """获取配置单例（使用 lru_cache 缓存）"""
    return Settings()


def validate_settings() -> Settings:
    """启动时校验配置，缺失必需变量时输出中文错误提示并退出"""
    required_fields = {
        "LITELLM_BASE_URL": "LiteLLM Proxy 地址",
        "LITELLM_API_KEY": "LiteLLM API Key",
        "SQL_MCP_ENVIRONMENTS": "MCP sql-query 数据库连接 JSON",
    }

    try:
        settings = get_settings()
    except Exception as e:
        error_msg = str(e)
        missing = []
        for field, desc in required_fields.items():
            if field.lower() in error_msg.lower():
                missing.append(f"  - {field}: {desc}")

        if missing:
            print("\n[错误] 缺少必需的环境变量：", file=sys.stderr)
            for item in missing:
                print(item, file=sys.stderr)
        else:
            print(f"\n[错误] 配置加载失败：{error_msg}", file=sys.stderr)

        print("\n请在 .env 文件或环境变量中配置以上变量，参考 .env.example", file=sys.stderr)
        sys.exit(1)

    return settings
