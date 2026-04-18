import os
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict
import pandas as pd

from .client import FeishuClient


@dataclass
class Field:
    field_name: str
    field_type: int
    property: Optional[Dict[str, Any]] = None


FIELD_TYPE_MAP = {
    "text": 1,
    "number": 2,
    "single_select": 3,
    "multi_select": 4,
    "date": 5,
    "checkbox": 7,
    "url": 15,
    "phone": 17,
    "email": 18,
    "created_time": 1001,
    "modified_time": 1002,
}


class BitableManager:
    def __init__(self, client: FeishuClient):
        self.client = client

    def create_bitable(
        self,
        folder_token: str,
        name: str,
        fields: Optional[List[Field]] = None,
        table_name: str = "表1"
    ) -> Dict[str, Any]:
        endpoint = "/open-apis/bitable/v1/apps"
        
        tables = [{
            "table": {
                "name": table_name,
                "fields": [asdict(f) for f in (fields or [])]
            }
        }]
        
        payload = {
            "folder_token": folder_token,
            "name": name,
            "tables": tables
        }
        
        result = self.client.request("POST", endpoint, json=payload)
        return result["data"]

    def list_tables(self, app_token: str) -> List[Dict[str, Any]]:
        endpoint = f"/open-apis/bitable/v1/apps/{app_token}/tables"
        result = self.client.request("GET", endpoint)
        return result["data"].get("items", [])

    def get_table_info(self, app_token: str, table_id: str) -> Dict[str, Any]:
        endpoint = f"/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}"
        result = self.client.request("GET", endpoint)
        return result["data"]

    def list_fields(self, app_token: str, table_id: str) -> List[Dict[str, Any]]:
        endpoint = f"/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/fields"
        result = self.client.request("GET", endpoint)
        return result["data"].get("items", [])

    def list_records(
        self,
        app_token: str,
        table_id: str,
        view_id: Optional[str] = None,
        filter: Optional[str] = None,
        sort: Optional[List[Dict[str, Any]]] = None,
        page_size: int = 100,
        page_token: Optional[str] = None
    ) -> Dict[str, Any]:
        endpoint = f"/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/records/search"
        
        params = {"page_size": page_size}
        if page_token:
            params["page_token"] = page_token
        
        payload = {}
        if view_id:
            payload["view_id"] = view_id
        if filter:
            payload["filter"] = filter
        if sort:
            payload["sort"] = sort
        
        result = self.client.request("POST", endpoint, params=params, json=payload)
        return result["data"]

    def list_all_records(
        self,
        app_token: str,
        table_id: str,
        view_id: Optional[str] = None,
        filter: Optional[str] = None,
        sort: Optional[List[Dict[str, Any]]] = None
    ) -> List[Dict[str, Any]]:
        all_records = []
        page_token = None
        
        while True:
            result = self.list_records(
                app_token=app_token,
                table_id=table_id,
                view_id=view_id,
                filter=filter,
                sort=sort,
                page_token=page_token
            )
            all_records.extend(result.get("items", []))
            
            if not result.get("has_more"):
                break
            page_token = result.get("page_token")
        
        return all_records

    def create_record(
        self,
        app_token: str,
        table_id: str,
        fields: Dict[str, Any],
        user_id_type: Optional[str] = None
    ) -> Dict[str, Any]:
        endpoint = f"/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/records"
        
        params = {}
        if user_id_type:
            params["user_id_type"] = user_id_type
        
        payload = {"fields": fields}
        result = self.client.request("POST", endpoint, params=params, json=payload)
        return result["data"]

    def create_records(
        self,
        app_token: str,
        table_id: str,
        records: List[Dict[str, Any]],
        user_id_type: Optional[str] = None
    ) -> Dict[str, Any]:
        endpoint = f"/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/records/batch_create"
        
        params = {}
        if user_id_type:
            params["user_id_type"] = user_id_type
        
        payload = {
            "records": [{"fields": record} for record in records]
        }
        result = self.client.request("POST", endpoint, params=params, json=payload)
        return result["data"]

    def update_record(
        self,
        app_token: str,
        table_id: str,
        record_id: str,
        fields: Dict[str, Any],
        user_id_type: Optional[str] = None
    ) -> Dict[str, Any]:
        endpoint = f"/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/records/{record_id}"
        
        params = {}
        if user_id_type:
            params["user_id_type"] = user_id_type
        
        payload = {"fields": fields}
        result = self.client.request("PUT", endpoint, params=params, json=payload)
        return result["data"]

    def update_records(
        self,
        app_token: str,
        table_id: str,
        records: List[Dict[str, Any]],
        user_id_type: Optional[str] = None
    ) -> Dict[str, Any]:
        endpoint = f"/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/records/batch_update"
        
        params = {}
        if user_id_type:
            params["user_id_type"] = user_id_type
        
        payload = {
            "records": [
                {"record_id": r["record_id"], "fields": r["fields"]}
                for r in records
            ]
        }
        result = self.client.request("POST", endpoint, params=params, json=payload)
        return result["data"]

    def delete_record(
        self,
        app_token: str,
        table_id: str,
        record_id: str
    ) -> Dict[str, Any]:
        endpoint = f"/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/records/{record_id}"
        result = self.client.request("DELETE", endpoint)
        return result["data"]

    def delete_records(
        self,
        app_token: str,
        table_id: str,
        record_ids: List[str]
    ) -> Dict[str, Any]:
        endpoint = f"/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/records/batch_delete"
        payload = {"records": record_ids}
        result = self.client.request("POST", endpoint, json=payload)
        return result["data"]

    def download_to_excel(
        self,
        app_token: str,
        table_id: str,
        output_path: str,
        view_id: Optional[str] = None,
        filter: Optional[str] = None
    ) -> str:
        records = self.list_all_records(
            app_token=app_token,
            table_id=table_id,
            view_id=view_id,
            filter=filter
        )
        
        if not records:
            df = pd.DataFrame()
            df.to_excel(output_path, index=False)
            return output_path
        
        first_record = records[0]
        columns = list(first_record.get("fields", {}).keys())
        
        data = []
        for record in records:
            fields = record.get("fields", {})
            row = {col: self._convert_field_value(fields.get(col)) for col in columns}
            row["record_id"] = record.get("record_id")
            data.append(row)
        
        df = pd.DataFrame(data)
        cols = ["record_id"] + [c for c in df.columns if c != "record_id"]
        df = df[cols]
        
        df.to_excel(output_path, index=False)
        return output_path

    def _convert_field_value(self, value: Any) -> Any:
        if value is None:
            return ""
        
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
                    return "\n".join(texts)
                
                if "name" in first_item:
                    names = []
                    for item in value:
                        if isinstance(item, dict) and "name" in item:
                            names.append(item["name"])
                    return ", ".join(names)
                
                return str(value)
            
            return ", ".join(str(v) for v in value)
        
        if isinstance(value, dict):
            if "value" in value:
                inner_value = value["value"]
                if isinstance(inner_value, list):
                    return self._convert_field_value(inner_value)
                return str(inner_value)
            
            return str(value)
        
        return value

    def add_fields(
        self,
        app_token: str,
        table_id: str,
        fields: List[Field]
    ) -> Dict[str, Any]:
        endpoint = f"/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/fields/batch_create"
        payload = {"fields": [asdict(f) for f in fields]}
        result = self.client.request("POST", endpoint, json=payload)
        return result["data"]
