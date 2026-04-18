import pytest
import os
import tempfile
import pandas as pd
from feishu_bitable.bitable import Field


FOLDER_TOKEN = os.getenv("FEISHU_TEST_FOLDER_TOKEN")


class TestBitableReadOperations:
    @pytest.mark.skipif(not os.getenv("FEISHU_TEST_APP_TOKEN"), reason="缺少测试用的APP_TOKEN")
    def test_list_tables(self, bitable):
        app_token = os.getenv("FEISHU_TEST_APP_TOKEN")
        tables = bitable.list_tables(app_token)
        assert isinstance(tables, list)

    @pytest.mark.skipif(not os.getenv("FEISHU_TEST_APP_TOKEN") or not os.getenv("FEISHU_TEST_TABLE_ID"), 
                        reason="缺少测试配置")
    def test_list_fields(self, bitable):
        app_token = os.getenv("FEISHU_TEST_APP_TOKEN")
        table_id = os.getenv("FEISHU_TEST_TABLE_ID")
        fields = bitable.list_fields(app_token, table_id)
        assert isinstance(fields, list)

    @pytest.mark.skipif(not os.getenv("FEISHU_TEST_APP_TOKEN") or not os.getenv("FEISHU_TEST_TABLE_ID"), 
                        reason="缺少测试配置")
    def test_list_records(self, bitable):
        app_token = os.getenv("FEISHU_TEST_APP_TOKEN")
        table_id = os.getenv("FEISHU_TEST_TABLE_ID")
        result = bitable.list_records(app_token, table_id, page_size=10)
        assert "items" in result


class TestFieldClass:
    def test_field_creation(self):
        field = Field(field_name="名称", field_type=1)
        assert field.field_name == "名称"
        assert field.field_type == 1
        assert field.property is None

    def test_field_with_property(self):
        field = Field(
            field_name="状态",
            field_type=3,
            property={"options": [{"name": "未开始"}, {"name": "进行中"}]}
        )
        assert field.property is not None
        assert "options" in field.property


class TestDownloadToExcel:
    @pytest.mark.skipif(not os.getenv("FEISHU_TEST_APP_TOKEN") or not os.getenv("FEISHU_TEST_TABLE_ID"), 
                        reason="缺少测试配置")
    def test_download_creates_file(self, bitable):
        app_token = os.getenv("FEISHU_TEST_APP_TOKEN")
        table_id = os.getenv("FEISHU_TEST_TABLE_ID")
        
        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
            tmp_path = tmp.name
        
        try:
            result = bitable.download_to_excel(app_token, table_id, tmp_path)
            assert os.path.exists(result)
            
            df = pd.read_excel(result)
            assert isinstance(df, pd.DataFrame)
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
