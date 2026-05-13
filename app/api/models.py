"""Pydantic 请求/响应模型"""
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class AuditRequest(BaseModel):
    """审核请求"""
    audit_type: str = Field(..., description="审核类型 key，如 new_item_audit")
    item_number: str = Field(..., description="商品编号")
    context: Dict[str, Any] = Field(default_factory=dict, description="审核上下文，自由结构 JSON")


class AuditResponse(BaseModel):
    """审核响应"""
    trace_id: str = Field(..., description="追踪 ID")
    audit_type: str = Field(..., description="审核类型")
    elapsed_ms: int = Field(..., description="处理耗时（毫秒）")
    result: Dict[str, Any] = Field(..., description="Agent 输出结果（结构由 Prompt 定义）")


class ErrorResponse(BaseModel):
    """错误响应"""
    error: str = Field(..., description="错误类型")
    detail: Optional[str] = Field(None, description="错误详情")
    trace_id: Optional[str] = Field(None, description="追踪 ID")


class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str = Field(..., description="服务状态：healthy/degraded")
    mcp_connected: bool = Field(..., description="MCP Server 连接状态")
    litellm_available: bool = Field(..., description="LiteLLM Proxy 可用性")


class AuditTypeInfo(BaseModel):
    """审核类型信息"""
    key: str
    name: str
    tools: List[str]
    max_iterations: int
    timeout: int


class AuditTypesResponse(BaseModel):
    """审核类型列表响应"""
    audit_types: List[AuditTypeInfo]
