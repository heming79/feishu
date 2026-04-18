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
print("验证同步功能 - 使用record_id")
print("=" * 70)

client = FeishuClient()
bitable = BitableManager(client)
sync = SyncManager(client)

print("\n步骤1: 读取现有记录")
records = bitable.list_all_records(app_token, table_id)
print(f"  总记录数: {len(records)}")

last_record = records[-1]
record_id = last_record['record_id']
fields = last_record.get('fields', {})

print(f"  目标record_id: {record_id}")
task_desc = sync._extract_text_from_value(fields.get('任务描述'))
print(f"  任务描述: {task_desc[:100]}...")

print("\n步骤2: 下载Excel")
with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
    excel_path = tmp.name

bitable.download_to_excel(app_token, table_id, excel_path)
df = pd.read_excel(excel_path)
print(f"  Excel行数: {len(df)}")
print(f"  Excel列名: {list(df.columns)}")

print(f"\n  目标行:")
target_row = df[df['record_id'] == record_id]
if len(target_row) > 0:
    print(f"    找到目标行, 索引: {target_row.index[0]}")
    task_desc_in_excel = target_row.iloc[0].get('任务描述', '')
    print(f"    任务描述: {str(task_desc_in_excel)[:100]}...")
else:
    print(f"    警告: 未找到目标行")
    sys.exit(1)

print("\n步骤3: 修改Excel中的值")
df_modified = df.copy()
target_idx = target_row.index[0]

test_value = f"[同步验证_{datetime.now().strftime('%Y%m%d_%H%M%S')}]"
original_value = df_modified.loc[target_idx, '最新进展记录']
if pd.notna(original_value) and str(original_value).strip() != "":
    new_value = str(original_value) + "\n" + test_value
else:
    new_value = test_value

df_modified.loc[target_idx, '最新进展记录'] = new_value
print(f"  原始最新进展记录: {str(original_value)[:80]}...")
print(f"  新值: {str(new_value)[:80]}...")

with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
    modified_excel_path = tmp.name

df_modified.to_excel(modified_excel_path, index=False)
print(f"  已保存到: {modified_excel_path}")

print("\n步骤4: 验证修改后的Excel")
df_verify = pd.read_excel(modified_excel_path)
verify_row = df_verify[df_verify['record_id'] == record_id]
if len(verify_row) > 0:
    verify_value = verify_row.iloc[0].get('最新进展记录', '')
    print(f"  验证值: {str(verify_value)[:80]}...")
    if test_value in str(verify_value):
        print(f"  ✓ Excel修改成功")
    else:
        print(f"  ✗ Excel修改失败")
        sys.exit(1)

print("\n步骤5: 执行同步（使用record_id）")
print("  注意: Excel中包含record_id列，同步时会自动使用record_id匹配")

result = sync.quick_sync(
    app_token=app_token,
    table_id=table_id,
    excel_path=modified_excel_path
)

print(f"\n  同步结果:")
print(f"    新增: {result.added}")
print(f"    更新: {result.updated}")
print(f"    无变化: {result.unchanged}")
print(f"    错误: {result.errors}")

print("\n步骤6: 验证同步结果")
records_after = bitable.list_all_records(app_token, table_id)
last_record_after = records_after[-1]

for record in records_after:
    if record['record_id'] == record_id:
        fields_after = record.get('fields', {})
        progress = sync._extract_text_from_value(fields_after.get('最新进展记录'))
        print(f"  最新进展记录: {progress[:150]}...")
        
        if test_value in progress:
            print(f"\n✓ 同步成功! 新值已同步到飞书")
        else:
            print(f"\n✗ 同步失败! 未找到测试标记")
            print(f"  测试标记: {test_value}")
            print(f"  实际值: {progress}")
        break

print("\n" + "=" * 70)
print("测试完成")
print("=" * 70)

print(f"\n临时文件:")
print(f"  原始Excel: {excel_path}")
print(f"  修改后Excel: {modified_excel_path}")
