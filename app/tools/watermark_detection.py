"""自定义工具：水印检测"""
import httpx
from langchain_core.tools import tool
from app.config import get_settings
from app.logging import get_logger

logger = get_logger(__name__)

COMPETITOR_BRANDS = "sayweee, weee, shein, amazon, tmall, tiktok, temu, 天猫, 淘宝"


@tool
async def watermark_detection(image_url: str) -> str:
    """检测商品图片中是否包含竞品水印或 Logo。

    Args:
        image_url: 商品图片的完整 URL

    Returns:
        水印检测结果，包含是否发现水印及具体品牌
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
                                {"type": "text", "text": f"请仔细检查这张图片中是否包含以下竞品的水印、Logo 或文字标识：{COMPETITOR_BRANDS}\n\n回答格式：\n- 是否发现水印：是/否\n- 发现的品牌：xxx\n- 位置描述：xxx\n- 置信度：高/中/低"},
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
        error_msg = f"水印检测失败：{str(e)}"
        logger.warning(error_msg, image_url=image_url)
        return error_msg
