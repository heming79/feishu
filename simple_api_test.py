import os
import sys

sys.path.insert(0, os.path.abspath('src'))

from dotenv import load_dotenv
load_dotenv()

from feishu_bitable import FeishuClient, BitableManager


app_token = os.getenv("FEISHU_TEST_APP_TOKEN")
table_id = os.getenv("FEISHU_TEST_TABLE_ID")

print("=" * 70)
print("简单API测试 - 验证写入格式")
print("=" * 70)

client = FeishuClient()
bitable = BitableManager(client)

print("\n1. 读取最后一条记录")
records = bitable.list_all_records(app_token, table_id)
last_record = records[-1]
record_id = last_record['record_id']
fields = last_record.get('fields', {})

print(f"   record_id: {record_id}")
print(f"   任务描述 (原始): {fields.get('任务描述')}")

print("\n2. 尝试使用简单字符串更新")
simple_update = {
    "最新进展记录": "简单字符串测试 - 已更新"
}

try:
    result = bitable.update_record(app_token, table_id, record_id, simple_update)
    print(f"   ✓ 更新成功!")
except Exception as e:
    print(f"   ✗ 更新失败: {e}")

print("\n3. 验证更新结果")
records_after = bitable.list_all_records(app_token, table_id)
last_record_after = records_after[-1]
fields_after = last_record_after.get('fields', {})

print(f"   最新进展记录: {fields_after.get('最新进展记录')}")

print("\n" + "=" * 70)
print("测试完成")
print("=" * 70)
