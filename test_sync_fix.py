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
print("测试同步修复 - 简化版本")
print("=" * 70)

client = FeishuClient()
bitable = BitableManager(client)
sync = SyncManager(client)

print("\n步骤1: 读取最后一条记录")
records = bitable.list_all_records(app_token, table_id)
print(f"  总记录数: {len(records)}")

last_record = records[-1]
record_id = last_record['record_id']
original_fields = last_record.get('fields', {})

print(f"  目标record_id: {record_id}")
print(f"  任务描述: {str(original_fields.get('任务描述'))[:100]}")
print(f"  任务执行人: {str(original_fields.get('任务执行人'))[:100]}")

print("\n步骤2: 下载Excel")
with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
    excel_path = tmp.name

bitable.download_to_excel(app_token, table_id, excel_path)
df = pd.read_excel(excel_path)
print(f"  Excel行数: {len(df)}")

print("\n步骤3: 修改Excel")
df_modified = df.copy()
last_idx = len(df_modified) - 1

original_value = df_modified.loc[last_idx, '任务描述']
new_value = str(original_value) + f"\n[同步测试_{datetime.now().strftime('%Y%m%d_%H%M%S')}]"

df_modified.loc[last_idx, '任务描述'] = new_value
print(f"  原始任务描述: {str(original_value)[:100]}...")
print(f"  新任务描述: {str(new_value)[:100]}...")

with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
    modified_excel_path = tmp.name

df_modified.to_excel(modified_excel_path, index=False)
print(f"  已保存到: {modified_excel_path}")

print("\n步骤4: 验证 _prepare_record_fields")
field_configs = sync._get_field_configs(app_token, table_id)
row = df_modified.iloc[last_idx]

print(f"\n  原始行数据:")
print(f"    任务描述: {row.get('任务描述')}")
print(f"    任务执行人: {row.get('任务执行人')}")

prepared = sync._prepare_record_fields(row, field_configs)
print(f"\n  准备后的字段:")
for key, value in prepared.items():
    print(f"    {key}: {str(value)[:100]}")
    if key == '任务执行人':
        print(f"       类型: {type(value)}")

print("\n步骤5: 执行同步")
print(f"  使用关键列: ['任务描述']")

result = sync.quick_sync(
    app_token=app_token,
    table_id=table_id,
    excel_path=modified_excel_path,
    key_columns=['任务描述']
)

print(f"\n  同步结果:")
print(f"    新增: {result.added} 条")
print(f"    更新: {result.updated} 条")
print(f"    无变化: {result.unchanged} 条")
print(f"    删除: {result.deleted} 条")

if result.errors:
    print(f"\n  错误:")
    for err in result.errors:
        print(f"    - {err}")

print("\n步骤6: 验证同步结果")
records_after = bitable.list_all_records(app_token, table_id)
last_record_after = records_after[-1]
fields_after = last_record_after.get('fields', {})

print(f"  任务描述:")
task_desc = fields_after.get('任务描述')
extracted = sync._extract_text_from_value(task_desc)
print(f"    原始值: {str(task_desc)[:150]}")
print(f"    提取值: {str(extracted)[:150]}")

if '[同步测试' in extracted:
    print(f"\n  ✓ 同步成功！'任务描述'字段已更新")
else:
    print(f"\n  ✗ 同步可能失败，未找到测试标记")

print("\n" + "=" * 70)
print("测试完成")
print("=" * 70)

print(f"\n临时文件:")
print(f"  原始Excel: {excel_path}")
print(f"  修改后Excel: {modified_excel_path}")
