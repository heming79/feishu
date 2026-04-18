import pytest
import os


class TestClient:
    def test_token_management(self, client):
        token = client.token_manager.get_access_token()
        assert token is not None
        assert len(token) > 0
        
        token2 = client.token_manager.get_access_token()
        assert token == token2

    def test_request_headers(self, client):
        headers = client._get_headers()
        assert "Authorization" in headers
        assert headers["Authorization"].startswith("Bearer ")
        assert headers["Content-Type"] == "application/json"
