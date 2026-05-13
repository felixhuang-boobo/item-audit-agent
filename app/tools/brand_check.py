"""自定义工具：品牌校验"""
import httpx
from langchain_core.tools import tool
from app.config import get_settings
from app.logging import get_logger

logger = get_logger(__name__)


@tool
async def brand_check(image_url: str, declared_brand: str) -> str:
    """校验商品图片中的品牌与声明品牌是否一致。

    Args:
        image_url: 商品主图 URL
        declared_brand: 商品声明的品牌名称

    Returns:
        品牌一致性校验结果
    """
    settings = get_settings()
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{settings.LITELLM_BASE_URL}/v1/chat/completions",
                headers={"Authorization": f"Bearer {settings.LITELLM_API_KEY}"},
                json={
                    "model": settings.DEFAULT_MODEL,
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": f"商品声明的品牌是：{declared_brand}\n\n请分析图片中可见的品牌信息（包装上的品牌名、Logo等），判断是否与声明品牌一致。\n\n回答格式：\n- 图片中识别到的品牌：xxx\n- 与声明品牌是否一致：是/否\n- 判断依据：xxx"},
                                {"type": "image_url", "image_url": {"url": image_url}}
                            ]
                        }
                    ],
                    "max_tokens": 500
                }
            )
            response.raise_for_status()
            result = response.json()
            return result["choices"][0]["message"]["content"]
    except Exception as e:
        error_msg = f"品牌校验失败：{str(e)}"
        logger.warning(error_msg, image_url=image_url)
        return error_msg
