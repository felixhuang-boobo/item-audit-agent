"""自定义工具：变更差异分析"""
import json
from langchain_core.tools import tool
from app.logging import get_logger

logger = get_logger(__name__)


@tool
async def diff_analysis(before_data: str, after_data: str) -> str:
    """对比商品修改前后的数据差异。

    Args:
        before_data: 修改前的商品数据（JSON 字符串）
        after_data: 修改后的商品数据（JSON 字符串）

    Returns:
        变更差异分析结果
    """
    try:
        before = json.loads(before_data) if isinstance(before_data, str) else before_data
        after = json.loads(after_data) if isinstance(after_data, str) else after_data
    except json.JSONDecodeError as e:
        return f"数据解析失败：{str(e)}"

    changes = []
    all_keys = set(list(before.keys()) + list(after.keys()))

    for key in sorted(all_keys):
        old_val = before.get(key)
        new_val = after.get(key)
        if old_val != new_val:
            if old_val is None:
                changes.append(f"- 新增字段 [{key}]: {new_val}")
            elif new_val is None:
                changes.append(f"- 删除字段 [{key}]: {old_val}")
            else:
                changes.append(f"- 变更字段 [{key}]: {old_val} → {new_val}")

    if not changes:
        return "未检测到数据变更"

    return f"检测到 {len(changes)} 处变更：\n" + "\n".join(changes)
