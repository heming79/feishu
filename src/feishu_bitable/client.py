import os
import time
import requests
from typing import Optional, Dict, Any
from dataclasses import dataclass


@dataclass
class FeishuConfig:
    app_id: str
    app_secret: str
    base_url: str = "https://open.feishu.cn"


class TokenManager:
    def __init__(self, config: FeishuConfig):
        self.config = config
        self._access_token: Optional[str] = None
        self._expire_time: float = 0

    def get_access_token(self) -> str:
        if self._access_token and time.time() < self._expire_time:
            return self._access_token

        url = f"{self.config.base_url}/open-apis/auth/v3/tenant_access_token/internal"
        payload = {
            "app_id": self.config.app_id,
            "app_secret": self.config.app_secret
        }

        response = requests.post(url, json=payload)
        response.raise_for_status()
        result = response.json()

        if result.get("code") != 0:
            raise Exception(f"获取Token失败: {result}")

        self._access_token = result["tenant_access_token"]
        self._expire_time = time.time() + result["expire"] - 60

        return self._access_token


class FeishuClient:
    def __init__(self, app_id: Optional[str] = None, app_secret: Optional[str] = None):
        from dotenv import load_dotenv
        load_dotenv()

        app_id = app_id or os.getenv("FEISHU_APP_ID")
        app_secret = app_secret or os.getenv("FEISHU_APP_SECRET")

        if not app_id or not app_secret:
            raise ValueError("FEISHU_APP_ID 和 FEISHU_APP_SECRET 必须设置")

        self.config = FeishuConfig(app_id=app_id, app_secret=app_secret)
        self.token_manager = TokenManager(self.config)

    def _get_headers(self) -> Dict[str, str]:
        token = self.token_manager.get_access_token()
        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

    def request(self, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        url = f"{self.config.base_url}{endpoint}"
        headers = self._get_headers()
        headers.update(kwargs.pop("headers", {}))

        response = requests.request(method, url, headers=headers, **kwargs)
        response.raise_for_status()
        result = response.json()

        if result.get("code") != 0:
            raise Exception(f"API请求失败: {result}")

        return result
