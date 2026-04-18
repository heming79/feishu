import sys
import os
sys.path.insert(0, os.path.abspath('src'))

from dotenv import load_dotenv
load_dotenv()

print("=" * 50)
print("飞书多维表格自动化工具 - 快速测试")
print("=" * 50)

print("\n[1/5] 测试导入模块...")
try:
    from feishu_bitable import FeishuClient, BitableManager, SyncManager
    from feishu_bitable.bitable import Field
    print("    ✓ 模块导入成功")
except Exception as e:
    print(f"    ✗ 模块导入失败: {e}")
    sys.exit(1)

print("\n[2/5] 测试初始化客户端...")
try:
    client = FeishuClient()
    print("    ✓ 客户端初始化成功")
except Exception as e:
    print(f"    ✗ 客户端初始化失败: {e}")
    sys.exit(1)

print("\n[3/5] 测试获取Token...")
try:
    token = client.token_manager.get_access_token()
    if token and len(token) > 0:
        print(f"    ✓ Token获取成功 (长度: {len(token)})")
    else:
        print("    ✗ Token为空")
except Exception as e:
    print(f"    ✗ Token获取失败: {e}")

print("\n[4/5] 测试管理器创建...")
try:
    bitable = BitableManager(client)
    sync = SyncManager(client)
    print("    ✓ 管理器创建成功")
except Exception as e:
    print(f"    ✗ 管理器创建失败: {e}")

print("\n[5/5] 测试Field类...")
try:
    field = Field(field_name="测试字段", field_type=1)
    print(f"    ✓ Field类创建成功: {field.field_name}")
    
    field_with_prop = Field(
        field_name="状态",
        field_type=3,
        property={"options": [{"name": "完成"}]}
    )
    print(f"    ✓ Field类带属性创建成功: {field_with_prop.property}")
except Exception as e:
    print(f"    ✗ Field类测试失败: {e}")

print("\n" + "=" * 50)
print("测试完成!")
print("=" * 50)

print("""
接下来你可以:
1. 运行 examples/usage_example.py 查看完整示例
2. 在 .env 中配置 FEISHU_TEST_APP_TOKEN 和 FEISHU_TEST_TABLE_ID 来测试完整功能

快速使用示例:

from feishu_bitable import FeishuClient, BitableManager, SyncManager

# 初始化
client = FeishuClient()
bitable = BitableManager(client)
sync = SyncManager(client)

# 读取表格记录
records = bitable.list_all_records(app_token, table_id)

# 下载到Excel
bitable.download_to_excel(app_token, table_id, "output.xlsx")

# 同步Excel到飞书
result = sync.quick_sync(app_token, table_id, "output.xlsx", key_columns=["名称"])
""")
