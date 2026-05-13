"""Prompt 模板加载模块。

提供 Prompt 模板的加载和拼接功能，支持公共基础 Prompt + 类型模板的组合。
"""

from pathlib import Path


# app/ 目录的绝对路径
_APP_DIR = Path(__file__).resolve().parent.parent

# 公共基础 Prompt 文件路径
_BASE_PROMPT_PATH = Path(__file__).resolve().parent / "_base.md"


def load_prompt(template_path: str) -> str:
    """加载 Prompt 模板，拼接公共基础 Prompt 和指定类型模板。

    Args:
        template_path: 模板文件相对于 app/ 目录的路径，
                       例如 "prompts/new_item_audit.md"

    Returns:
        拼接后的完整 Prompt 文本（_base.md + 类型模板）

    Raises:
        FileNotFoundError: 当基础 Prompt 或指定模板文件不存在时抛出
    """
    # 加载公共基础 Prompt
    if not _BASE_PROMPT_PATH.exists():
        raise FileNotFoundError(
            f"公共基础 Prompt 文件不存在: {_BASE_PROMPT_PATH}"
        )
    base_content = _BASE_PROMPT_PATH.read_text(encoding="utf-8")

    # 加载指定类型模板
    template_file = _APP_DIR / template_path
    if not template_file.exists():
        raise FileNotFoundError(
            f"Prompt 模板文件不存在: {template_file}"
        )
    template_content = template_file.read_text(encoding="utf-8")

    # 拼接：基础 Prompt + 换行 + 类型模板
    return base_content + "\n\n" + template_content
