"""FastAPI 应用入口"""
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.router import router
from app.config import get_settings, validate_settings
from app.config.loader import validate_audit_config
from app.tools.registry import tool_registry
from app.logging import setup_logging, get_logger

logger = get_logger(__name__)

# 并发控制信号量
_semaphore: asyncio.Semaphore | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    global _semaphore

    # 启动时
    settings = get_settings()
    setup_logging(settings.LOG_LEVEL)
    validate_settings()
    validate_audit_config()

    # 初始化并发控制
    _semaphore = asyncio.Semaphore(settings.MAX_CONCURRENT_REQUESTS)

    # 初始化工具注册表
    await tool_registry.initialize()

    logger.info("服务启动完成", host=settings.HOST, port=settings.PORT)

    yield

    # 关闭时
    await tool_registry.shutdown()
    logger.info("服务已关闭")


app = FastAPI(
    title="item-audit-agent",
    description="通用商品审核 Agent 服务",
    version="0.1.0",
    lifespan=lifespan
)


@app.middleware("http")
async def concurrency_limit_middleware(request: Request, call_next):
    """并发限制中间件"""
    global _semaphore

    # 只对审核接口做并发限制
    if request.url.path == "/api/v1/audit" and _semaphore:
        if _semaphore.locked():
            # 检查是否还有可用槽位
            # Semaphore.locked() 在值为0时返回True
            return JSONResponse(
                status_code=429,
                content={"error": "too_many_requests", "detail": "服务繁忙，请稍后重试"}
            )
        async with _semaphore:
            response = await call_next(request)
            return response

    response = await call_next(request)
    return response


# 注册路由
app.include_router(router)


if __name__ == "__main__":
    import uvicorn
    settings = get_settings()
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True
    )
