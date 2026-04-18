import os
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
import pandas as pd

from .client import FeishuClient
from .bitable import BitableManager, Field, FIELD_TYPE_MAP


@dataclass
class SyncResult:
    added: int
    updated: int
    deleted: int
    unchanged: int
    errors: List[str]


class SyncManager:
    def __init__(self, client: FeishuClient):
        self.client = client
        self.bitable = BitableManager(client)

    def read_excel(self, file_path: str) -> pd.DataFrame:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        df = pd.read_excel(file_path)
        df = df.where(pd.notnull(df), None)
        return df

    def _normalize_value(self, value: Any) -> Any:
        if pd.isna(value) or value is None:
            return ""
        if isinstance(value, str):
            return value.strip()
        return value

    def _prepare_record_fields(
        self,
        row: pd.Series,
        field_configs: Dict[str, Dict[str, Any]]
    ) -> Dict[str, Any]:
        fields = {}
        
        for col in row.index:
            if col == "record_id":
                continue
            
            value = row[col]
            if pd.isna(value) or value is None or value == "":
                continue
            
            field_info = field_configs.get(col, {})
            field_type = field_info.get("field_type", 1)
            ui_type = field_info.get("ui_type")
            field_prop = field_info.get("property", {})
            
            if field_type == 20 or ui_type == "Formula":
                continue
            
            if isinstance(value, str):
                value = value.strip()
            
            if field_type == 11:
                if isinstance(value, list):
                    has_id = all(isinstance(item, dict) and "id" in item for item in value)
                    if not has_id:
                        continue
                else:
                    continue
            
            if field_type in [3, 4]:
                if isinstance(value, str):
                    if field_type == 4:
                        value = [v.strip() for v in value.split(",") if v.strip()]
            
            fields[col] = value
        
        return fields

    def sync_excel_to_bitable(
        self,
        app_token: str,
        table_id: str,
        excel_path: str,
        key_columns: Optional[List[str]] = None,
        add_new_records: bool = True,
        update_existing_records: bool = True,
        delete_missing_records: bool = False,
        batch_size: int = 50
    ) -> SyncResult:
        df = self.read_excel(excel_path)
        
        if df.empty:
            return SyncResult(0, 0, 0, 0, ["Excel文件为空"])
        
        field_configs = self._get_field_configs(app_token, table_id)
        
        if key_columns:
            missing_keys = [k for k in key_columns if k not in df.columns]
            if missing_keys:
                return SyncResult(0, 0, 0, 0, [f"关键列不存在: {missing_keys}"])
        else:
            if "record_id" not in df.columns:
                key_columns = [c for c in df.columns if c in field_configs]
                if not key_columns:
                    key_columns = [df.columns[0]]
        
        existing_records = self.bitable.list_all_records(app_token, table_id)
        
        record_map = {}
        if "record_id" in df.columns:
            for record in existing_records:
                record_map[record["record_id"]] = record
        else:
            for record in existing_records:
                key = self._generate_key(record.get("fields", {}), key_columns)
                if key:
                    record_map[key] = record
        
        added_count = 0
        updated_count = 0
        unchanged_count = 0
        errors = []
        processed_keys = set()
        
        records_to_add = []
        records_to_update = []
        
        for _, row in df.iterrows():
            if "record_id" in df.columns and pd.notna(row.get("record_id")):
                record_id = str(row["record_id"])
                key = record_id
            else:
                key = self._generate_key(row.to_dict(), key_columns)
            
            processed_keys.add(key)
            
            fields = self._prepare_record_fields(row, field_configs)
            
            if not fields:
                continue
            
            if key in record_map:
                existing_record = record_map[key]
                existing_fields = existing_record.get("fields", {})
                
                if self._records_are_equal(fields, existing_fields, field_configs):
                    unchanged_count += 1
                    continue
                
                if update_existing_records:
                    record_id = existing_record["record_id"]
                    records_to_update.append({
                        "record_id": record_id,
                        "fields": fields
                    })
            else:
                if add_new_records:
                    records_to_add.append(fields)
        
        try:
            for i in range(0, len(records_to_add), batch_size):
                batch = records_to_add[i:i + batch_size]
                self.bitable.create_records(app_token, table_id, batch)
                added_count += len(batch)
        except Exception as e:
            errors.append(f"添加记录失败: {str(e)}")
        
        try:
            for i in range(0, len(records_to_update), batch_size):
                batch = records_to_update[i:i + batch_size]
                self.bitable.update_records(app_token, table_id, batch)
                updated_count += len(batch)
        except Exception as e:
            errors.append(f"更新记录失败: {str(e)}")
        
        deleted_count = 0
        if delete_missing_records and key_columns:
            records_to_delete = []
            for key, record in record_map.items():
                if key not in processed_keys:
                    records_to_delete.append(record["record_id"])
            
            try:
                for i in range(0, len(records_to_delete), batch_size):
                    batch = records_to_delete[i:i + batch_size]
                    self.bitable.delete_records(app_token, table_id, batch)
                    deleted_count += len(batch)
            except Exception as e:
                errors.append(f"删除记录失败: {str(e)}")
        
        return SyncResult(
            added=added_count,
            updated=updated_count,
            deleted=deleted_count,
            unchanged=unchanged_count,
            errors=errors
        )

    def _get_field_configs(
        self,
        app_token: str,
        table_id: str
    ) -> Dict[str, Dict[str, Any]]:
        fields = self.bitable.list_fields(app_token, table_id)
        configs = {}
        for field in fields:
            configs[field["field_name"]] = {
                "field_id": field["field_id"],
                "field_type": field.get("field_type", field.get("type", 1)),
                "ui_type": field.get("ui_type"),
                "property": field.get("property", {})
            }
        return configs

    def _extract_text_from_value(self, value: Any) -> str:
        if value is None:
            return ""
        
        if isinstance(value, str):
            return value.strip()
        
        if isinstance(value, list):
            if len(value) == 0:
                return ""
            
            first_item = value[0]
            if isinstance(first_item, dict):
                if "text" in first_item:
                    texts = []
                    for item in value:
                        if isinstance(item, dict) and "text" in item:
                            texts.append(item["text"])
                    return "\n".join(texts).strip()
                
                if "name" in first_item:
                    names = []
                    for item in value:
                        if isinstance(item, dict) and "name" in item:
                            names.append(item["name"])
                    return ", ".join(names).strip()
                
                return str(value).strip()
            
            return ", ".join(str(v).strip() for v in value)
        
        if isinstance(value, dict):
            if "value" in value:
                return self._extract_text_from_value(value["value"])
            return str(value).strip()
        
        return str(value).strip()

    def _generate_key(self, data: Dict[str, Any], key_columns: List[str]) -> str:
        if not key_columns:
            return ""
        key_parts = []
        for col in key_columns:
            value = data.get(col, "")
            extracted = self._extract_text_from_value(value)
            key_parts.append(extracted)
        return "|".join(key_parts)

    def _records_are_equal(
        self,
        new_fields: Dict[str, Any],
        existing_fields: Dict[str, Any],
        field_configs: Dict[str, Dict[str, Any]]
    ) -> bool:
        for field_name, new_value in new_fields.items():
            field_info = field_configs.get(field_name, {})
            field_type = field_info.get("field_type", 1)
            
            existing_value = existing_fields.get(field_name)
            
            new_norm = self._normalize_for_comparison(new_value, field_type)
            existing_norm = self._normalize_for_comparison(existing_value, field_type)
            
            if new_norm != existing_norm:
                return False
        
        return True

    def _normalize_for_comparison(self, value: Any, field_type: int) -> Any:
        if value is None or value == "" or (isinstance(value, list) and len(value) == 0):
            return None
        
        extracted = self._extract_text_from_value(value)
        
        if extracted == "" or extracted is None:
            return None
        
        if field_type == 2:
            try:
                return float(extracted)
            except (ValueError, TypeError):
                return extracted
        
        if field_type in [3, 4]:
            if isinstance(extracted, str):
                return tuple(sorted(v.strip() for v in extracted.split(",") if v.strip()))
            return extracted
        
        return extracted.strip() if isinstance(extracted, str) else extracted

    def quick_sync(
        self,
        app_token: str,
        table_id: str,
        excel_path: str,
        key_columns: Optional[List[str]] = None
    ) -> SyncResult:
        return self.sync_excel_to_bitable(
            app_token=app_token,
            table_id=table_id,
            excel_path=excel_path,
            key_columns=key_columns,
            add_new_records=True,
            update_existing_records=True,
            delete_missing_records=False
        )
