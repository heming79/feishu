import os
import sys
import tempfile
import pandas as pd
from datetime import datetime

sys.path.insert(0, os.path.abspath('src'))

from dotenv import load_dotenv
load_dotenv()

from feishu_bitable import FeishuClient, BitableManager, SyncManager


app_token = os.getenv("FEISHU_TEST_APP_TOKEN")
table_id = os.getenv("FEISHU_TEST_TABLE_ID")

print("=" * 70)
print("最终同步功能验证")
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

print("\n2. 准备测试数据 (只有record_id和需要更新的字段)")
test_value = f"[最终同步测试_{datetime.now().strftime('%Y%m%d_%H%M%S')}]"

data = {
    "record_id": [record_id],
    "最新进展记录": [progress + "\n" + test_value],
}
df = pd.DataFrame(data)

print(f"   测试数据:")
print(df.to_string())

with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
    test_excel_path = tmp.name

df.to_excel(test_excel_path, index=False)
print(f"\n   已保存到: {test_excel_path}")

print("\n3. 执行同步 (只更新一个字段)")
print("   调用 sync.quick_sync()...")

result = sync.quick_sync(
    app_token=app_token,
    table_id=table_id,
    excel_path=test_excel_path
)

print(f"\n   同步结果:")
print(f"     新增: {result.added}")
print(f"     更新: {result.updated}")
print(f"     无变化: {result.unchanged}")
print(f"     错误: {result.errors}")

print("\n4. 验证同步结果")
records_after = bitable.list_all_records(app_token, table_id)

for record in records_after:
    if record['record_id'] == record_id:
        fields_after = record.get('fields', {})
        progress_after = sync._extract_text_from_value(fields_after.get('最新进展记录'))
        print(f"\n   最新进展记录:")
        print(f"     {progress_after[:150]}...")
        
        if test_value in progress_after:
            print(f"\n✓ 同步成功! 新值已同步到飞书")
        else:
            print(f"\n✗ 同步失败!")
            print(f"   期望包含: {test_value}")
        break

print("\n" + "=" * 70)
print("测试完成")
print("=" * 70)

print(f"\n临时文件: {test_excel_path}")
