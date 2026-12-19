import logging

import httpx
import pytest

from app.main import create_app


@pytest.mark.asyncio
async def test_request_logging_middleware_logs_method_path_status_and_duration(caplog):
    app = create_app()
    transport = httpx.ASGITransport(app=app)

    with caplog.at_level(logging.INFO, logger="app.main"):
        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as client:
            response = await client.get("/health")

    assert response.status_code == 200
    assert any(
        record.message.startswith("HTTP GET /health -> 200 (")
        and record.message.endswith(" ms)")
        for record in caplog.records
    )
