import os
import sys

sys.path.insert(0, os.path.abspath('src'))

from dotenv import load_dotenv
load_dotenv()

from feishu_bitable import FeishuClient, BitableManager, SyncManager


app_token = os.getenv("FEISHU_TEST_APP_TOKEN")
table_id = os.getenv("FEISHU_TEST_TABLE_ID")

print("=" * 70)
print("直接同步验证")
print("=" * 70)

client = FeishuClient()
bitable = BitableManager(client)
sync = SyncManager(client)

print("\n1. 读取最后一条记录")
records = bitable.list_all_records(app_token, table_id)
last_record = records[-1]
record_id = last_record['record_id']
fields = last_record.get('fields', {})

print(f"   record_id: {record_id}")
progress = sync._extract_text_from_value(fields.get('最新进展记录'))
print(f"   最新进展记录: {progress[:80]}...")

print("\n2. 直接调用API更新 (使用简单字符串)")
from datetime import datetime
test_value = f"[直接API测试_{datetime.now().strftime('%Y%m%d_%H%M%S')}]"

update_fields = {
    "最新进展记录": progress + "\n" + test_value
}

print(f"   要更新的字段: {update_fields}")

try:
    result = bitable.update_record(app_token, table_id, record_id, update_fields)
    print(f"\n   ✓ 更新成功!")
except Exception as e:
    print(f"\n   ✗ 更新失败: {e}")
    sys.exit(1)

print("\n3. 验证更新结果")
records_after = bitable.list_all_records(app_token, table_id)

for record in records_after:
    if record['record_id'] == record_id:
        fields_after = record.get('fields', {})
        progress_after = sync._extract_text_from_value(fields_after.get('最新进展记录'))
        print(f"\n   最新进展记录:")
        print(f"     {progress_after[:150]}...")
        
        if test_value in progress_after:
            print(f"\n✓ 直接API更新成功!")
        else:
            print(f"\n✗ 直接API更新失败!")
        break

print("\n" + "=" * 70)
print("测试完成")
print("=" * 70)
