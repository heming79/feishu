import pytest
import os
import tempfile
import pandas as pd
from feishu_bitable.sync import SyncResult


class TestSyncResult:
    def test_sync_result_creation(self):
        result = SyncResult(
            added=10,
            updated=5,
            deleted=2,
            unchanged=3,
            errors=[]
        )
        assert result.added == 10
        assert result.updated == 5
        assert result.deleted == 2
        assert result.unchanged == 3
        assert result.errors == []


class TestSyncManager:
    def test_read_excel_valid_file(self, sync_manager, tmp_path):
        excel_path = tmp_path / "test.xlsx"
        df = pd.DataFrame({
            "名称": ["测试1", "测试2"],
            "数值": [100, 200]
        })
        df.to_excel(excel_path, index=False)
        
        result_df = sync_manager.read_excel(str(excel_path))
        assert len(result_df) == 2
        assert list(result_df.columns) == ["名称", "数值"]

    def test_read_excel_missing_file(self, sync_manager):
        with pytest.raises(FileNotFoundError):
            sync_manager.read_excel("/nonexistent/path/file.xlsx")

    def test_normalize_value(self, sync_manager):
        assert sync_manager._normalize_value(None) == ""
        assert sync_manager._normalize_value(pd.NA) == ""
        assert sync_manager._normalize_value("  test  ") == "test"
        assert sync_manager._normalize_value(123) == 123

    def test_generate_key(self, sync_manager):
        data = {"名称": "测试", "状态": "进行中"}
        key = sync_manager._generate_key(data, ["名称"])
        assert key == "测试"
        
        key2 = sync_manager._generate_key(data, ["名称", "状态"])
        assert key2 == "测试|进行中"

    @pytest.mark.skipif(not os.getenv("FEISHU_TEST_APP_TOKEN") or not os.getenv("FEISHU_TEST_TABLE_ID"), 
                        reason="缺少测试配置")
    def test_quick_sync(self, sync_manager, tmp_path):
        app_token = os.getenv("FEISHU_TEST_APP_TOKEN")
        table_id = os.getenv("FEISHU_TEST_TABLE_ID")
        
        excel_path = tmp_path / "sync_test.xlsx"
        df = pd.DataFrame({
            "名称": ["同步测试1"],
            "数值": [999]
        })
        df.to_excel(excel_path, index=False)
        
        result = sync_manager.quick_sync(
            app_token=app_token,
            table_id=table_id,
            excel_path=str(excel_path),
            key_columns=["名称"]
        )
        
        assert isinstance(result, SyncResult)
