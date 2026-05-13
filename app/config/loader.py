"""配置加载与校验逻辑：从 YAML 文件加载审核类型和 MCP Server 配置"""
import os
import re
import sys
from pathlib import Path
from typing import Any

import yaml

# 配置文件目录（app/config/）
CONFIG_DIR = Path(__file__).parent
# 应用根目录（app/）
APP_DIR = CONFIG_DIR.parent


def load_audit_types_config() -> dict[str, Any]:
    """从 audit_types.yaml 加载所有审核类型配置

    Returns:
        包含所有审核类型配置的字典，key 为审核类型标识，value 为配置详情
    """
    config_path = CONFIG_DIR / "audit_types.yaml"
    if not config_path.exists():
        print(f"\n[错误] 审核类型配置文件不存在：{config_path}", file=sys.stderr)
        sys.exit(1)

    with open(config_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    if not data or "audit_types" not in data:
        print("\n[错误] audit_types.yaml 格式错误：缺少 audit_types 根节点", file=sys.stderr)
        sys.exit(1)

    return data["audit_types"]


def get_audit_config(audit_type: str) -> dict[str, Any]:
    """获取指定审核类型的配置

    Args:
        audit_type: 审核类型标识（如 new_item_audit）

    Returns:
        该审核类型的配置字典

    Raises:
        ValueError: 审核类型不存在时抛出
    """
    all_configs = load_audit_types_config()
    if audit_type not in all_configs:
        available = ", ".join(all_configs.keys())
        raise ValueError(
            f"不支持的审核类型：'{audit_type}'，可用类型：{available}"
        )
    return all_configs[audit_type]


def get_all_audit_types() -> list[dict[str, str]]:
    """返回所有已注册审核类型的列表

    Returns:
        列表，每项包含 key（审核类型标识）和 name（显示名称）
    """
    all_configs = load_audit_types_config()
    return [
        {"key": key, "name": config["name"]}
        for key, config in all_configs.items()
    ]


def _resolve_env_vars(value: str) -> str:
    """解析字符串中的环境变量占位符 ${VAR}

    Args:
        value: 可能包含  占位符的字符串

    Returns:
        替换后的字符串，未设置的环境变量替换为空字符串
    """
    def replacer(match):
        var_name = match.group(1)
        return os.environ.get(var_name, "")

    return re.sub(r"\$\{(\w+)\}", replacer, value)


def load_mcp_config() -> dict[str, Any]:
    """从 mcp_servers.yaml 加载 MCP 配置，并解析环境变量占位符

    Returns:
        MCP Server 配置字典，env 中的  已替换为实际环境变量值
    """
    config_path = CONFIG_DIR / "mcp_servers.yaml"
    if not config_path.exists():
        print(f"\n[错误] MCP 配置文件不存在：{config_path}", file=sys.stderr)
        sys.exit(1)

    with open(config_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    if not data or "mcp_servers" not in data:
        print("\n[错误] mcp_servers.yaml 格式错误：缺少 mcp_servers 根节点", file=sys.stderr)
        sys.exit(1)

    servers = data["mcp_servers"]

    # 解析所有 env 中的环境变量占位符
    for server_name, server_config in servers.items():
        if "env" in server_config and isinstance(server_config["env"], dict):
            resolved_env = {}
            for env_key, env_value in server_config["env"].items():
                if isinstance(env_value, str):
                    resolved_env[env_key] = _resolve_env_vars(env_value)
                else:
                    resolved_env[env_key] = env_value if env_value is not None else ""
            server_config["env"] = resolved_env

    return servers


def validate_audit_config() -> None:
    """启动时校验审核类型配置的完整性

    校验项：
    - 所有审核类型的 prompt_template 文件是否存在
    - tools 列表是否非空
    - max_iterations 和 timeout 是否为正整数

    配置错误时输出明确中文提示并 sys.exit(1)
    """
    errors: list[str] = []

    try:
        all_configs = load_audit_types_config()
    except SystemExit:
        # load_audit_types_config 内部已处理错误并退出
        raise

    for audit_type, config in all_configs.items():
        # 校验 prompt_template 文件存在
        prompt_template = config.get("prompt_template", "")
        if not prompt_template:
            errors.append(f"  - [{audit_type}] 缺少 prompt_template 配置")
        else:
            prompt_path = APP_DIR / prompt_template
            if not prompt_path.exists():
                errors.append(
                    f"  - [{audit_type}] Prompt 模板文件不存在：{prompt_path}"
                )

        # 校验 tools 列表非空
        tools = config.get("tools", [])
        if not tools or not isinstance(tools, list):
            errors.append(f"  - [{audit_type}] tools 列表为空或格式错误")

        # 校验 max_iterations 为正整数
        max_iterations = config.get("max_iterations")
        if not isinstance(max_iterations, int) or max_iterations <= 0:
            errors.append(
                f"  - [{audit_type}] max_iterations 必须为正整数，当前值：{max_iterations}"
            )

        # 校验 timeout 为正整数
        timeout = config.get("timeout")
        if not isinstance(timeout, int) or timeout <= 0:
            errors.append(
                f"  - [{audit_type}] timeout 必须为正整数，当前值：{timeout}"
            )

    if errors:
        print("\n[错误] 审核类型配置校验失败：", file=sys.stderr)
        for error in errors:
            print(error, file=sys.stderr)
        print("\n请检查 app/config/audit_types.yaml 配置文件", file=sys.stderr)
        sys.exit(1)
