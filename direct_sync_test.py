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
print("直接同步测试")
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
task_desc = sync._extract_text_from_value(fields.get('任务描述'))
print(f"   任务描述: {task_desc[:100]}...")

print("\n2. 准备测试更新")
new_text = f"[直接同步测试_{datetime.now().strftime('%Y%m%d_%H%M%S')}]"
update_fields = {
    "任务描述": [{"text": task_desc + "\n" + new_text, "type": "text"}]
}

print(f"   要更新的字段: 任务描述")
print(f"   新增内容: {new_text}")

print("\n3. 直接调用API更新记录")
try:
    result = bitable.update_record(app_token, table_id, record_id, update_fields)
    print(f"   更新成功!")
except Exception as e:
    print(f"   更新失败: {e}")
    sys.exit(1)

print("\n4. 验证更新结果")
records_after = bitable.list_all_records(app_token, table_id)
last_record_after = records_after[-1]
fields_after = last_record_after.get('fields', {})
task_desc_after = sync._extract_text_from_value(fields_after.get('任务描述'))

print(f"   更新后任务描述: {task_desc_after[:150]}...")

if new_text in task_desc_after:
    print(f"\n✓ 验证成功! 更新内容已同步到飞书")
else:
    print(f"\n✗ 验证失败! 未找到更新内容")
    sys.exit(1)

print("\n5. 测试同步功能（跳过人员字段）")
print("\n   准备Excel数据...")
data = {
    "record_id": [record_id],
    "任务描述": [task_desc_after + "\n[同步测试_2]"],
    "任务情况总结": ["测试备注"],
    "进展": ["待开始"],
}
df = pd.DataFrame(data)

with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
    excel_path = tmp.name

df.to_excel(excel_path, index=False)
print(f"   Excel已保存: {excel_path}")

print("\n   执行同步...")
result = sync.quick_sync(
    app_token=app_token,
    table_id=table_id,
    excel_path=excel_path,
    key_columns=['任务描述']
)

print(f"\n   同步结果:")
print(f"     新增: {result.added}")
print(f"     更新: {result.updated}")
print(f"     无变化: {result.unchanged}")
print(f"     错误: {result.errors}")

print("\n6. 验证同步结果")
records_final = bitable.list_all_records(app_token, table_id)
last_record_final = records_final[-1]
fields_final = last_record_final.get('fields', {})
task_desc_final = sync._extract_text_from_value(fields_final.get('任务描述'))

print(f"   最终任务描述: {task_desc_final[:200]}...")

if "[同步测试_2]" in task_desc_final:
    print(f"\n✓ 同步功能验证成功!")
else:
    print(f"\n✗ 同步功能验证失败!")

print("\n" + "=" * 70)
print("测试完成")
print("=" * 70)
