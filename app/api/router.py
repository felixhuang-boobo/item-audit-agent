"""FastAPI 路由定义"""
import time
import uuid
from typing import Optional
from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import JSONResponse

from app.api.models import (
    AuditRequest, AuditResponse, ErrorResponse,
    HealthResponse, AuditTypeInfo, AuditTypesResponse
)
from app.agent import create_audit_agent, run_agent
from app.config.loader import get_audit_config, get_all_audit_types
from app.tools.registry import tool_registry
from app.logging import get_logger, trace_id_var

logger = get_logger(__name__)

router = APIRouter()


@router.post(
    "/api/v1/audit",
    response_model=AuditResponse,
    responses={
        400: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
        504: {"model": ErrorResponse},
    }
)
async def audit(
    request: AuditRequest,
    x_trace_id: Optional[str] = Header(None, alias="X-Trace-Id")
):
    """通用审核接口"""
    # 生成/使用 trace_id
    trace_id = x_trace_id or str(uuid.uuid4())
    trace_id_var.set(trace_id)

    start_time = time.time()

    # 校验 audit_type
    try:
        config = get_audit_config(request.audit_type)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的审核类型：{request.audit_type}"
        )

    logger.info(
        "收到审核请求",
        trace_id=trace_id,
        audit_type=request.audit_type,
        item_number=request.item_number
    )

    try:
        # 创建 Agent
        agent, agent_config = await create_audit_agent(request.audit_type)

        # 运行推理
        result = await run_agent(
            agent=agent,
            config=agent_config,
            context=request.context,
            item_number=request.item_number,
            trace_id=trace_id
        )

        elapsed_ms = int((time.time() - start_time) * 1000)

        response = AuditResponse(
            trace_id=trace_id,
            audit_type=request.audit_type,
            elapsed_ms=elapsed_ms,
            result=result
        )

        return JSONResponse(
            content=response.model_dump(),
            headers={"X-Trace-Id": trace_id}
        )

    except TimeoutError:
        raise HTTPException(
            status_code=504,
            detail=f"审核推理超时（{config['timeout']}秒）"
        )
    except Exception as e:
        logger.error("审核处理异常", trace_id=trace_id, error=str(e))
        raise HTTPException(
            status_code=500,
            detail=f"内部错误：{str(e)}"
        )


@router.get("/health", response_model=HealthResponse)
async def health():
    """健康检查"""
    mcp_connected = tool_registry.is_mcp_connected
    # 简单判断 LiteLLM 可用性（配置存在即认为可用）
    from app.config import get_settings
    settings = get_settings()
    litellm_available = bool(settings.LITELLM_BASE_URL and settings.LITELLM_API_KEY)

    status = "healthy" if mcp_connected and litellm_available else "degraded"

    return HealthResponse(
        status=status,
        mcp_connected=mcp_connected,
        litellm_available=litellm_available
    )


@router.get("/api/v1/audit-types", response_model=AuditTypesResponse)
async def list_audit_types():
    """返回已注册的审核类型列表"""
    types = get_all_audit_types()
    audit_type_infos = []
    for t in types:
        config = get_audit_config(t["key"])
        audit_type_infos.append(AuditTypeInfo(
            key=t["key"],
            name=t["name"],
            tools=config["tools"],
            max_iterations=config["max_iterations"],
            timeout=config["timeout"]
        ))
    return AuditTypesResponse(audit_types=audit_type_infos)
