"""API 层测试"""
import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import patch, AsyncMock, MagicMock
from app.main import app


@pytest.fixture
async def client():
    """创建测试客户端"""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_health(client):
    """测试健康检查接口"""
    mock_settings = MagicMock()
    mock_settings.LITELLM_BASE_URL = "http://fake-litellm:4000"
    mock_settings.LITELLM_API_KEY = "fake-key"

    with patch("app.config.get_settings", return_value=mock_settings):
        with patch("app.config.settings.get_settings", return_value=mock_settings):
            response = await client.get("/health")
            assert response.status_code == 200
            data = response.json()
            assert "status" in data
            assert "mcp_connected" in data
            assert "litellm_available" in data


@pytest.mark.asyncio
async def test_audit_types(client):
    """测试审核类型列表接口"""
    response = await client.get("/api/v1/audit-types")
    assert response.status_code == 200
    data = response.json()
    assert "audit_types" in data
    assert len(data["audit_types"]) > 0
    # 验证每个类型有必要字段
    for t in data["audit_types"]:
        assert "key" in t
        assert "name" in t
        assert "tools" in t


@pytest.mark.asyncio
async def test_audit_missing_fields(client):
    """测试缺少必填字段返回 422"""
    response = await client.post("/api/v1/audit", json={})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_audit_invalid_type(client):
    """测试未注册审核类型返回 400"""
    response = await client.post("/api/v1/audit", json={
        "audit_type": "nonexistent_type",
        "item_number": "SKU123"
    })
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_trace_id_passthrough(client):
    """测试 trace_id 传递"""
    custom_trace_id = "test-trace-123"
    # 这里需要 mock Agent 调用，只测试 trace_id 逻辑
    with patch("app.api.router.create_audit_agent", new_callable=AsyncMock) as mock_create:
        with patch("app.api.router.run_agent", new_callable=AsyncMock) as mock_run:
            mock_create.return_value = (AsyncMock(), {"timeout": 60, "max_iterations": 10})
            mock_run.return_value = {"decision": "approve", "confidence": 0.9}

            response = await client.post(
                "/api/v1/audit",
                json={"audit_type": "new_item_audit", "item_number": "SKU123"},
                headers={"X-Trace-Id": custom_trace_id}
            )
            assert response.status_code == 200
            assert response.headers.get("x-trace-id") == custom_trace_id
            data = response.json()
            assert data["trace_id"] == custom_trace_id


@pytest.mark.asyncio
async def test_trace_id_auto_generate(client):
    """测试 trace_id 自动生成"""
    with patch("app.api.router.create_audit_agent", new_callable=AsyncMock) as mock_create:
        with patch("app.api.router.run_agent", new_callable=AsyncMock) as mock_run:
            mock_create.return_value = (AsyncMock(), {"timeout": 60, "max_iterations": 10})
            mock_run.return_value = {"decision": "approve", "confidence": 0.9}

            response = await client.post(
                "/api/v1/audit",
                json={"audit_type": "new_item_audit", "item_number": "SKU123"}
            )
            assert response.status_code == 200
            data = response.json()
            assert "trace_id" in data
            assert len(data["trace_id"]) > 0  # UUID 格式
