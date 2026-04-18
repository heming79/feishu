import pytest
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from dotenv import load_dotenv
from feishu_bitable import FeishuClient, BitableManager, SyncManager


load_dotenv()


@pytest.fixture(scope="module")
def client():
    app_id = os.getenv("FEISHU_APP_ID")
    app_secret = os.getenv("FEISHU_APP_SECRET")
    
    if not app_id or not app_secret:
        pytest.skip("缺少飞书API凭证，跳过测试")
    
    return FeishuClient(app_id, app_secret)


@pytest.fixture(scope="module")
def bitable(client):
    return BitableManager(client)


@pytest.fixture(scope="module")
def sync_manager(client):
    return SyncManager(client)
