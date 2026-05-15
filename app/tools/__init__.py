"""工具模块：导出所有自定义工具"""
from typing import Dict
from langchain_core.tools import BaseTool
from app.tools.image_analysis import image_analysis
from app.tools.watermark_detection import watermark_detection
from app.tools.brand_check import brand_check
from app.tools.price_comparison import price_comparison
from app.tools.diff_analysis import diff_analysis
from app.tools.web_search import web_search


def load_custom_tools() -> Dict[str, BaseTool]:
    """加载所有自定义工具，返回 {工具名: 工具实例} 字典"""
    return {
        "image_analysis": image_analysis,
        "watermark_detection": watermark_detection,
        "brand_check": brand_check,
        "price_comparison": price_comparison,
        "diff_analysis": diff_analysis,
        "web_search": web_search,
    }
