"""Agent 层测试"""
import pytest
import json
from unittest.mock import patch, AsyncMock, MagicMock
from app.agent.executor import _build_user_message, _parse_agent_output


def test_build_user_message_basic():
    """测试构造用户消息 - 基本"""
    msg = _build_user_message("SKU123", {})
    assert "SKU123" in msg


def test_build_user_message_with_context():
    """测试构造用户消息 - 带上下文"""
    context = {"rule_results": [{"rule": "BrandRule", "result": "MANUAL_VERIFY"}]}
    msg = _build_user_message("SKU123", context)
    assert "SKU123" in msg
    assert "BrandRule" in msg


def test_parse_agent_output_json():
    """测试解析 Agent 输出 - 直接 JSON"""
    mock_message = MagicMock()
    mock_message.content = '{"decision": "approve", "confidence": 0.9}'
    result = _parse_agent_output({"messages": [mock_message]})
    assert result["decision"] == "approve"
    assert result["confidence"] == 0.9


def test_parse_agent_output_markdown_json():
    """测试解析 Agent 输出 - Markdown 代码块"""
    mock_message = MagicMock()
    mock_message.content = '分析完成\n```json\n{"decision": "reject", "confidence": 0.85}\n```'
    result = _parse_agent_output({"messages": [mock_message]})
    assert result["decision"] == "reject"


def test_parse_agent_output_no_json():
    """测试解析 Agent 输出 - 无法解析"""
    mock_message = MagicMock()
    mock_message.content = "这是一段普通文本，没有 JSON"
    result = _parse_agent_output({"messages": [mock_message]})
    assert "raw_output" in result
    assert "parse_error" in result


def test_parse_agent_output_empty():
    """测试解析 Agent 输出 - 空消息"""
    result = _parse_agent_output({"messages": []})
    assert "error" in result
