"""工具层测试"""
import pytest
from unittest.mock import patch, AsyncMock
from app.tools import load_custom_tools
from app.tools.price_comparison import price_comparison
from app.tools.diff_analysis import diff_analysis


def test_load_custom_tools():
    """测试加载自定义工具"""
    tools = load_custom_tools()
    assert "image_analysis" in tools
    assert "watermark_detection" in tools
    assert "brand_check" in tools
    assert "price_comparison" in tools
    assert "diff_analysis" in tools
    assert len(tools) == 5


@pytest.mark.asyncio
async def test_price_comparison_normal():
    """测试价格对比 - 正常范围"""
    result = await price_comparison.ainvoke({
        "item_price": 15.0,
        "category_avg_price": 12.0,
        "brand_avg_price": 14.0
    })
    assert "合理范围" in result


@pytest.mark.asyncio
async def test_price_comparison_too_high():
    """测试价格对比 - 价格偏高"""
    result = await price_comparison.ainvoke({
        "item_price": 100.0,
        "category_avg_price": 10.0,
        "brand_avg_price": 12.0
    })
    assert "偏高" in result


@pytest.mark.asyncio
async def test_price_comparison_too_low():
    """测试价格对比 - 价格偏低"""
    result = await price_comparison.ainvoke({
        "item_price": 2.0,
        "category_avg_price": 20.0,
        "brand_avg_price": 18.0
    })
    assert "偏低" in result


@pytest.mark.asyncio
async def test_diff_analysis_changes():
    """测试差异分析 - 有变更"""
    before = '{"title": "旧标题", "price": 10.0}'
    after = '{"title": "新标题", "price": 15.0}'
    result = await diff_analysis.ainvoke({
        "before_data": before,
        "after_data": after
    })
    assert "变更" in result
    assert "title" in result
    assert "price" in result


@pytest.mark.asyncio
async def test_diff_analysis_no_changes():
    """测试差异分析 - 无变更"""
    data = '{"title": "标题", "price": 10.0}'
    result = await diff_analysis.ainvoke({
        "before_data": data,
        "after_data": data
    })
    assert "未检测到" in result


@pytest.mark.asyncio
async def test_diff_analysis_invalid_json():
    """测试差异分析 - 无效 JSON"""
    result = await diff_analysis.ainvoke({
        "before_data": "not json",
        "after_data": "{}"
    })
    assert "失败" in result
