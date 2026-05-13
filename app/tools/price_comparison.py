"""自定义工具：价格对比"""
from langchain_core.tools import tool
from app.logging import get_logger

logger = get_logger(__name__)


@tool
async def price_comparison(item_price: float, category_avg_price: float, brand_avg_price: float) -> str:
    """对比商品价格与同类/同品牌平均价格，判断是否异常。

    Args:
        item_price: 当前商品价格
        category_avg_price: 同分类商品平均价格
        brand_avg_price: 同品牌商品平均价格

    Returns:
        价格对比分析结果
    """
    results = []

    if category_avg_price > 0:
        category_ratio = item_price / category_avg_price
        if category_ratio > 3.0:
            results.append(f"商品价格 ${item_price} 是同分类平均价 ${category_avg_price:.2f} 的 {category_ratio:.1f} 倍，价格偏高")
        elif category_ratio < 0.3:
            results.append(f"商品价格 ${item_price} 仅为同分类平均价 ${category_avg_price:.2f} 的 {category_ratio:.1f} 倍，价格异常偏低")
        else:
            results.append(f"商品价格 ${item_price} 与同分类平均价 ${category_avg_price:.2f} 比较，比值 {category_ratio:.1f}，在合理范围内")

    if brand_avg_price > 0:
        brand_ratio = item_price / brand_avg_price
        if brand_ratio > 2.5:
            results.append(f"商品价格是同品牌平均价 ${brand_avg_price:.2f} 的 {brand_ratio:.1f} 倍，显著高于同品牌")
        elif brand_ratio < 0.4:
            results.append(f"商品价格仅为同品牌平均价 ${brand_avg_price:.2f} 的 {brand_ratio:.1f} 倍，显著低于同品牌")
        else:
            results.append(f"商品价格与同品牌平均价 ${brand_avg_price:.2f} 比较，比值 {brand_ratio:.1f}，在合理范围内")

    return "\n".join(results) if results else "无法进行价格对比（缺少参考价格数据）"
