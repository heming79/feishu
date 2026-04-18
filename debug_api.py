import os
import sys
import json

sys.path.insert(0, os.path.abspath('src'))

from dotenv import load_dotenv
load_dotenv()

from feishu_bitable import FeishuClient

app_token = os.getenv("FEISHU_TEST_APP_TOKEN")
table_id = os.getenv("FEISHU_TEST_TABLE_ID")

client = FeishuClient()

print("=" * 70)
print("调试：获取字段列表")
print("=" * 70)

endpoint = f"/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/fields"
result = client.request("GET", endpoint)

print(f"\nAPI返回结果:")
print(json.dumps(result, indent=2, ensure_ascii=False, default=str))

print("\n" + "=" * 70)
print("字段详情:")
print("=" * 70)

items = result.get("data", {}).get("items", [])
for i, field in enumerate(items):
    print(f"\n字段 {i+1}:")
    print(f"  完整结构: {json.dumps(field, indent=4, ensure_ascii=False)}")
    print(f"  键列表: {list(field.keys())}")

print("\n" + "=" * 70)
print("获取一条记录查看字段值格式")
print("=" * 70)

endpoint = f"/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/records/search"
result = client.request("POST", endpoint, params={"page_size": 1}, json={})

items = result.get("data", {}).get("items", [])
if items:
    record = items[0]
    print(f"\n记录ID: {record.get('record_id')}")
    print(f"字段值:")
    for field_name, value in record.get("fields", {}).items():
        print(f"\n  {field_name}:")
        print(f"    类型: {type(value)}")
        print(f"    值: {json.dumps(value, indent=2, ensure_ascii=False, default=str)[:500]}")
