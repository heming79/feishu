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
print("同步测试 - 使用record_id匹配")
print("=" * 70)

client = FeishuClient()
bitable = BitableManager(client)
sync = SyncManager(client)

print("\n步骤1: 下载Excel (包含record_id)")
with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
    excel_path = tmp.name

bitable.download_to_excel(app_token, table_id, excel_path)
df = pd.read_excel(excel_path)
print(f"  Excel行数: {len(df)}")
print(f"  列名: {list(df.columns)}")

print("\n步骤2: 读取最后一条记录的record_id")
last_row = df.iloc[-1]
record_id = last_row['record_id']
print(f"  目标record_id: {record_id}")
print(f"  当前最新进展记录: {str(last_row.get('最新进展记录', ''))[:80]}...")

print("\n步骤3: 修改Excel中的值")
test_value = f"[record_id同步测试_{datetime.now().strftime('%Y%m%d_%H%M%S')}]"

original_progress = last_row.get('最新进展记录', '')
if pd.notna(original_progress) and str(original_progress).strip() != "":
    new_progress = str(original_progress) + "\n" + test_value
else:
    new_progress = test_value

df.loc[len(df) - 1, '最新进展记录'] = new_progress
print(f"  新的最新进展记录: {new_progress[:80]}...")

with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
    modified_excel_path = tmp.name

df.to_excel(modified_excel_path, index=False)
print(f"  已保存到: {modified_excel_path}")

print("\n步骤4: 验证修改后的Excel")
df_verify = pd.read_excel(modified_excel_path)
last_row_verify = df_verify.iloc[-1]
verify_value = last_row_verify.get('最新进展记录', '')
print(f"  验证值: {str(verify_value)[:80]}...")
if test_value in str(verify_value):
    print(f"  ✓ Excel修改成功")
else:
    print(f"  ✗ Excel修改失败")
    sys.exit(1)

print("\n步骤5: 执行同步")
print("  注意: Excel包含record_id列，同步时会使用record_id匹配记录")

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

if result.updated > 0:
    print(f"\n  ✓ 同步成功! 更新了 {result.updated} 条记录")
elif result.errors:
    print(f"\n  ✗ 同步时出现错误")
    for error in result.errors:
        print(f"    - {error}")
else:
    print(f"\n  ? 没有记录被更新")

print("\n步骤6: 验证同步结果")
records_after = bitable.list_all_records(app_token, table_id)

for record in records_after:
    if record['record_id'] == record_id:
        fields_after = record.get('fields', {})
        progress_after = sync._extract_text_from_value(fields_after.get('最新进展记录'))
        print(f"\n  飞书中的最新进展记录:")
        print(f"    {progress_after[:150]}...")
        
        if test_value in progress_after:
            print(f"\n✓ 同步验证成功! 新值已同步到飞书")
        else:
            print(f"\n✗ 同步验证失败!")
            print(f"  期望包含: {test_value}")
        break

print("\n" + "=" * 70)
print("测试完成")
print("=" * 70)

print(f"\n临时文件:")
print(f"  原始Excel: {excel_path}")
print(f"  修改后Excel: {modified_excel_path}")
