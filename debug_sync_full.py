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
print("完整同步调试")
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
print(f"\n  目标记录字段:")
for key, value in fields.items():
    value_str = str(value)[:80]
    if len(str(value)) > 80:
        value_str += "..."
    print(f"    {key}: {value_str}")

print("\n步骤2: 获取字段配置")
field_configs = sync._get_field_configs(app_token, table_id)
print(f"\n  字段配置:")
for name, info in field_configs.items():
    print(f"    {name}: {info}")

print("\n步骤3: 下载并读取Excel")
with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
    excel_path = tmp.name

bitable.download_to_excel(app_token, table_id, excel_path)
df = pd.read_excel(excel_path)
print(f"  Excel行数: {len(df)}")

target_row = df[df['record_id'] == record_id]
if len(target_row) > 0:
    target_idx = target_row.index[0]
    print(f"  目标行索引: {target_idx}")
    print(f"\n  目标行数据:")
    row = target_row.iloc[0]
    for col in df.columns:
        val = row[col]
        if pd.isna(val):
            val_str = "NaN"
        else:
            val_str = str(val)[:80]
            if len(str(val)) > 80:
                val_str += "..."
        print(f"    {col}: {val_str}")
else:
    print(f"  警告: 未找到目标行")
    sys.exit(1)

print("\n步骤4: 准备字段 (调用 _prepare_record_fields)")
prepared = sync._prepare_record_fields(row, field_configs)
print(f"\n  准备后的字段:")
for key, value in prepared.items():
    value_str = str(value)[:80]
    if len(str(value)) > 80:
        value_str += "..."
    print(f"    {key}: {value_str}")

print("\n步骤5: 比较字段 (调用 _records_are_equal)")
print("\n  准备的字段 vs 飞书原始字段:")
for field_name in prepared.keys():
    new_value = prepared[field_name]
    existing_value = fields.get(field_name)
    
    field_info = field_configs.get(field_name, {})
    field_type = field_info.get("field_type", 1)
    
    new_norm = sync._normalize_for_comparison(new_value, field_type)
    existing_norm = sync._normalize_for_comparison(existing_value, field_type)
    
    print(f"\n  {field_name}:")
    print(f"    新值 (准备的): {str(new_value)[:60]}...")
    print(f"    新值 (标准化): {str(new_norm)[:60]}...")
    print(f"    旧值 (飞书): {str(existing_value)[:60]}...")
    print(f"    旧值 (标准化): {str(existing_norm)[:60]}...")
    print(f"    相等: {new_norm == existing_norm}")

print("\n步骤6: 修改Excel中的值")
df_modified = df.copy()

test_value = f"[完整调试_{datetime.now().strftime('%Y%m%d_%H%M%S')}]"
original_progress = df_modified.loc[target_idx, '最新进展记录']
if pd.notna(original_progress) and str(original_progress).strip() != "":
    new_progress = str(original_progress) + "\n" + test_value
else:
    new_progress = test_value

df_modified.loc[target_idx, '最新进展记录'] = new_progress
print(f"\n  原始最新进展记录: {str(original_progress)[:60]}...")
print(f"  新值: {str(new_progress)[:60]}...")

with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
    modified_excel_path = tmp.name

df_modified.to_excel(modified_excel_path, index=False)
print(f"  已保存到: {modified_excel_path}")

print("\n步骤7: 验证修改后的Excel")
df_verify = pd.read_excel(modified_excel_path)
verify_row = df_verify[df_verify['record_id'] == record_id].iloc[0]
verify_progress = verify_row.get('最新进展记录', '')
print(f"  验证值: {str(verify_progress)[:60]}...")
if test_value in str(verify_progress):
    print(f"  ✓ Excel修改成功")
else:
    print(f"  ✗ Excel修改失败")
    sys.exit(1)

print("\n步骤8: 准备修改后的字段")
modified_prepared = sync._prepare_record_fields(verify_row, field_configs)
print(f"\n  修改后准备的字段:")
for key, value in modified_prepared.items():
    value_str = str(value)[:80]
    if len(str(value)) > 80:
        value_str += "..."
    print(f"    {key}: {value_str}")

print("\n步骤9: 比较修改后的字段")
print("\n  修改后的字段 vs 飞书原始字段:")
for field_name in modified_prepared.keys():
    new_value = modified_prepared[field_name]
    existing_value = fields.get(field_name)
    
    field_info = field_configs.get(field_name, {})
    field_type = field_info.get("field_type", 1)
    
    new_norm = sync._normalize_for_comparison(new_value, field_type)
    existing_norm = sync._normalize_for_comparison(existing_value, field_type)
    
    print(f"\n  {field_name}:")
    print(f"    新值 (准备的): {str(new_value)[:60]}...")
    print(f"    新值 (标准化): {str(new_norm)[:60]}...")
    print(f"    旧值 (飞书): {str(existing_value)[:60]}...")
    print(f"    旧值 (标准化): {str(existing_norm)[:60]}...")
    print(f"    相等: {new_norm == existing_norm}")

are_equal = sync._records_are_equal(modified_prepared, fields, field_configs)
print(f"\n  _records_are_equal 返回: {are_equal}")

print("\n步骤10: 执行同步")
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

print("\n步骤11: 验证同步结果")
records_after = bitable.list_all_records(app_token, table_id)

for record in records_after:
    if record['record_id'] == record_id:
        fields_after = record.get('fields', {})
        progress = sync._extract_text_from_value(fields_after.get('最新进展记录'))
        print(f"\n  最新进展记录: {progress[:150]}...")
        
        if test_value in progress:
            print(f"\n✓ 同步成功! 新值已同步到飞书")
        else:
            print(f"\n✗ 同步失败! 未找到测试标记")
            print(f"  测试标记: {test_value}")
        break

print("\n" + "=" * 70)
print("调试完成")
print("=" * 70)

print(f"\n临时文件:")
print(f"  原始Excel: {excel_path}")
print(f"  修改后Excel: {modified_excel_path}")
