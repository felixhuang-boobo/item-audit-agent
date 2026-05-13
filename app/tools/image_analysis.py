"""自定义工具：图片分析"""
import httpx
from langchain_core.tools import tool
from app.config import get_settings
from app.logging import get_logger

logger = get_logger(__name__)


@tool
async def image_analysis(image_url: str, check_items: str) -> str:
    """分析商品图片，检测指定项目。

    Args:
        image_url: 商品图片的完整 URL
        check_items: 需要检查的项目，如"水印、品牌一致性、违规内容、营养标签"

    Returns:
        图片分析结果的文本描述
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
                                {"type": "text", "text": f"请分析这张商品图片，重点检查以下项目：{check_items}\n\n请用中文回答，列出发现的问题。如果没有问题，说明图片合规。"},
                                {"type": "image_url", "image_url": {"url": image_url}}
                            ]
                        }
                    ],
                    "max_tokens": 1000
                }
            )
            response.raise_for_status()
            result = response.json()
            return result["choices"][0]["message"]["content"]
    except httpx.HTTPStatusError as e:
        error_msg = f"图片分析失败：HTTP {e.response.status_code}"
        logger.warning(error_msg, image_url=image_url)
        return error_msg
    except Exception as e:
        error_msg = f"图片分析失败：{str(e)}"
        logger.warning(error_msg, image_url=image_url)
        return error_msg
