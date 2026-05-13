"""结构化日志：使用 structlog 配置 JSON 格式日志，包含 timestamp、level、message、trace_id"""

import logging
import os
import sys
from contextvars import ContextVar

import structlog

# 通过 contextvars 绑定 trace_id，支持在请求生命周期内自动附加到所有日志
trace_id_var: ContextVar[str] = ContextVar("trace_id", default="")


def _add_trace_id(logger, method_name, event_dict):
    """structlog 处理器：自动将 contextvars 中的 trace_id 附加到日志"""
    tid = trace_id_var.get()
    if tid:
        event_dict["trace_id"] = tid
    else:
        event_dict["trace_id"] = ""
    return event_dict


def setup_logging(log_level: str = "DEBUG") -> None:
    """初始化结构化日志配置，在应用启动时调用一次。

    Args:
        log_level: 日志级别字符串，支持 DEBUG/INFO/WARNING/ERROR/CRITICAL。
                   优先使用 LOG_LEVEL 环境变量，参数作为默认值。
    """
    # 优先使用环境变量
    level_str = os.environ.get("LOG_LEVEL", log_level).upper()
    numeric_level = getattr(logging, level_str, logging.DEBUG)

    # 配置标准库 logging 的根 logger
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=numeric_level,
        force=True,
    )

    # 配置 structlog
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            _add_trace_id,
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer(ensure_ascii=False),
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )


def get_logger(name: str = None) -> structlog.stdlib.BoundLogger:
    """获取结构化 logger 实例。

    Args:
        name: logger 名称，通常传入模块名。为 None 时使用默认名称。

    Returns:
        structlog BoundLogger 实例，输出 JSON 格式日志，自动包含 trace_id。
    """
    if name:
        return structlog.get_logger(name)
    return structlog.get_logger()
