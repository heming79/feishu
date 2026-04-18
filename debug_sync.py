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
print("调试同步功能")
print("=" * 70)

client = FeishuClient()
bitable = BitableManager(client)
sync = SyncManager(client)

print("\n步骤1: 读取表格字段")
fields = bitable.list_fields(app_token, table_id)
print(f"  找到 {len(fields)} 个字段")

field_map = {}
for field in fields:
    field_name = field['field_name']
    field_type = field.get('field_type', field.get('type', 1))
    ui_type = field.get('ui_type', '')
    field_map[field_name] = {
        'field_id': field['field_id'], 
        'field_type': field_type,
        'ui_type': ui_type
    }
    print(f"    - {field_name} (type={field_type}, ui_type={ui_type})")

print("\n步骤2: 读取现有记录")
records = bitable.list_all_records(app_token, table_id)
print(f"  找到 {len(records)} 条记录")

print("\n  最后1条记录:")
last_record = records[-1]
print(f"    record_id: {last_record['record_id']}")
for key, value in last_record.get('fields', {}).items():
    print(f"    {key}: {value}")

print("\n步骤3: 测试 _extract_text_from_value")
test_value = last_record['fields'].get('任务描述')
print(f"\n  原始值: {test_value}")
print(f"  类型: {type(test_value)}")

extracted = sync._extract_text_from_value(test_value)
print(f"  提取后: {extracted}")
print(f"  类型: {type(extracted)}")

print("\n步骤4: 测试 _generate_key 对比")
key_columns = ['任务描述']

print(f"\n  从飞书记录生成key:")
feishu_key = sync._generate_key(last_record.get('fields', {}), key_columns)
print(f"    key: '{feishu_key}'")

print(f"\n步骤5: 下载并读取Excel")
with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
    excel_path = tmp.name

bitable.download_to_excel(app_token, table_id, excel_path)
df = pd.read_excel(excel_path)
print(f"  Excel行数: {len(df)}")

print(f"\n  最后1行:")
last_row = df.iloc[-1]
print(f"    record_id: {last_row['record_id']}")
for col in df.columns:
    if col != 'record_id':
        val = last_row[col]
        print(f"    {col}: {val} (类型: {type(val)})")

print(f"\n  从Excel行生成key:")
excel_key = sync._generate_key(last_row.to_dict(), key_columns)
print(f"    key: '{excel_key}'")

print(f"\n步骤6: 对比两个key")
print(f"  飞书key: '{feishu_key}'")
print(f"  Excel key: '{excel_key}'")
print(f"  是否相等: {feishu_key == excel_key}")

if feishu_key == excel_key:
    print("\n  ✓ Key匹配成功！")
else:
    print("\n  ✗ Key不匹配！")
    print(f"    飞书key长度: {len(feishu_key)}")
    print(f"    Excel key长度: {len(excel_key)}")
    
    if '\n' in feishu_key or '\n' in excel_key:
        print(f"\n    可能包含换行符，尝试去除换行符后对比:")
        feishu_key_no_newline = feishu_key.replace('\n', ' ').replace('\r', '')
        excel_key_no_newline = excel_key.replace('\n', ' ').replace('\r', '')
        print(f"    飞书key: '{feishu_key_no_newline}'")
        print(f"    Excel key: '{excel_key_no_newline}'")
        print(f"    是否相等: {feishu_key_no_newline == excel_key_no_newline}")

print("\n步骤7: 准备修改Excel测试同步")
df_modified = df.copy()

last_idx = len(df_modified) - 1
original_value = df_modified.loc[last_idx, '任务描述']
new_value = str(original_value) + f"\n[自动化测试更新_{datetime.now().strftime('%Y%m%d_%H%M%S')}]"

df_modified.loc[last_idx, '任务描述'] = new_value
print(f"\n  原始值: {str(original_value)[:100]}...")
print(f"  新值: {new_value[:100]}...")

with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
    modified_excel_path = tmp.name

df_modified.to_excel(modified_excel_path, index=False)
print(f"\n  已保存到: {modified_excel_path}")

print("\n步骤8: 读取修改后的Excel验证")
df_verify = pd.read_excel(modified_excel_path)
verify_value = df_verify.loc[last_idx, '任务描述']
print(f"  验证值: {str(verify_value)[:100]}...")
print(f"  类型: {type(verify_value)}")

print("\n步骤9: 测试 _prepare_record_fields")
row = df_verify.iloc[last_idx]
field_configs = sync._get_field_configs(app_token, table_id)
print(f"\n  field_configs:")
for name, info in field_configs.items():
    print(f"    {name}: {info}")

prepared = sync._prepare_record_fields(row, field_configs)
print(f"\n  准备的字段:")
for key, value in prepared.items():
    print(f"    {key}: {str(value)[:100]}...")

print("\n步骤10: 测试 _records_are_equal")
feishu_fields = last_record.get('fields', {})
print(f"\n  飞书字段:")
for key, value in feishu_fields.items():
    print(f"    {key}: {str(value)[:100]}...")

print(f"\n  准备的字段:")
for key, value in prepared.items():
    print(f"    {key}: {str(value)[:100]}...")

print(f"\n  比较'任务描述'字段:")
feishu_value = feishu_fields.get('任务描述')
prepared_value = prepared.get('任务描述')

print(f"    飞书值: {feishu_value}")
print(f"    准备值: {prepared_value}")

feishu_extracted = sync._extract_text_from_value(feishu_value)
prepared_extracted = sync._extract_text_from_value(prepared_value)

print(f"\n    提取后飞书值: '{feishu_extracted[:100] if feishu_extracted else 'None'}...'")
print(f"    提取后准备值: '{prepared_extracted[:100] if prepared_extracted else 'None'}...'")
print(f"    是否相等: {feishu_extracted == prepared_extracted}")

print("\n" + "=" * 70)
print("调试完成")
print("=" * 70)

print(f"\n临时文件:")
print(f"  原始Excel: {excel_path}")
print(f"  修改后Excel: {modified_excel_path}")
