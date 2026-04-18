import os
import sys
from dotenv import load_dotenv, set_key

sys.path.insert(0, os.path.abspath('src'))

print("=" * 70)
print("飞书多维表格自动化工具 - 配置引导")
print("=" * 70)

load_dotenv()

print("\n" + "=" * 70)
print("第一步：验证基础连接")
print("=" * 70)

from feishu_bitable import FeishuClient

print("\n正在检查 .env 文件中的凭证...")
app_id = os.getenv("FEISHU_APP_ID")
app_secret = os.getenv("FEISHU_APP_SECRET")

print(f"  FEISHU_APP_ID: {app_id[:10]}...{'已配置' if app_id else '未配置'}")
print(f"  FEISHU_APP_SECRET: {app_secret[:10]}...{'已配置' if app_secret else '未配置'}")

if not app_id or not app_secret:
    print("\n✗ 错误：请先在 .env 文件中配置 FEISHU_APP_ID 和 FEISHU_APP_SECRET")
    sys.exit(1)

print("\n正在连接飞书 API 并获取 Token...")
try:
    client = FeishuClient()
    token = client.token_manager.get_access_token()
    print(f"  ✓ Token获取成功！长度: {len(token)}")
    print(f"  ✓ 你的应用凭证配置正确！")
except Exception as e:
    print(f"  ✗ 连接失败: {e}")
    print("\n可能的原因：")
    print("  1. App ID 或 App Secret 错误")
    print("  2. 应用未在飞书开放平台发布")
    print("  3. 网络连接问题")
    sys.exit(1)

print("\n" + "=" * 70)
print("第二步：了解你需要哪些 Token")
print("=" * 70)

print("""
要完整测试多维表格的读写功能，你需要以下参数：

1. FEISHU_APP_ID 和 FEISHU_APP_SECRET ✓ 已配置
   - 这是你的飞书应用凭证
   - 从飞书开放平台获取

2. FEISHU_TEST_APP_TOKEN (需要配置)
   - 多维表格的唯一标识
   - 从多维表格 URL 中获取

3. FEISHU_TEST_TABLE_ID (需要配置)
   - 多维表格中子表的唯一标识
   - 从多维表格 URL 中获取

4. FEISHU_TEST_FOLDER_TOKEN (可选)
   - 云空间文件夹的唯一标识
   - 只有当你需要创建新的多维表格时才需要
""")

print("\n" + "=" * 70)
print("第三步：如何获取 APP_TOKEN 和 TABLE_ID")
print("=" * 70)

print("""
方法：从飞书多维表格的 URL 中获取

1. 打开飞书，进入任意一个多维表格
2. 查看浏览器地址栏，URL 格式如下：

   https://feishu.cn/base/APP_TOKEN/table/TABLE_ID/view/xxx

   例如：
   https://feishu.cn/base/QwErTyUiOp/table/tbl12345678/view/vewAbCdEfG

   其中：
   - APP_TOKEN = QwErTyUiOp    (base/ 后面的部分)
   - TABLE_ID = tbl12345678    (table/ 后面的部分)

3. 如果你还没有多维表格，请按以下步骤创建：
   a. 打开飞书 → 云空间
   b. 点击「新建」→「多维表格」
   c. 创建后，从 URL 中获取 app_token 和 table_id
""")

print("\n" + "=" * 70)
print("第四步：如何获取 FOLDER_TOKEN (可选)")
print("=" * 70)

print("""
只有当你需要通过 API 创建新的多维表格时才需要 folder_token。

获取方法：
1. 打开飞书 → 云空间
2. 进入你想要创建表格的文件夹
3. 查看 URL，格式如下：

   https://feishu.cn/drive/folder/FOLDER_TOKEN

   例如：
   https://feishu.cn/drive/folder/fldAbCdEfG12345

   其中：
   - FOLDER_TOKEN = fldAbCdEfG12345
""")

print("\n" + "=" * 70)
print("第五步：配置并运行完整测试")
print("=" * 70)

print("""
当你获取到 app_token 和 table_id 后，请按以下步骤操作：

1. 编辑 .env 文件，添加以下内容（去掉前面的 # 号）：

   FEISHU_TEST_APP_TOKEN=你的app_token
   FEISHU_TEST_TABLE_ID=你的table_id

   例如：
   FEISHU_TEST_APP_TOKEN=QwErTyUiOp
   FEISHU_TEST_TABLE_ID=tbl12345678

2. 运行端到端测试：

   python e2e_test.py

   这个测试会自动执行：
   ✓ 读取表格字段
   ✓ 下载表格到本地 Excel
   ✓ 添加测试记录到飞书
   ✓ 下载包含新记录的表格
   ✓ 修改本地 Excel 中的值
   ✓ 同步修改到飞书
   ✓ 验证同步结果
   ✓ 清理测试记录

3. 或者运行快速使用示例：

   python examples/usage_example.py
""")

print("\n" + "=" * 70)
print("重要：确保应用已开通多维表格权限")
print("=" * 70)

print("""
在飞书开放平台，确保你的应用已开通以下权限：

1. 登录 https://open.feishu.cn/
2. 进入你的应用 → 「权限管理」
3. 搜索并开通以下权限：

   ✅ bitable:bitable:readonly  - 查看多维表格
   ✅ bitable:bitable           - 管理多维表格

   可选（如果需要创建新表格）：
   ✅ drive:drive:readonly       - 查看云空间文件
   ✅ drive:drive                - 管理云空间文件

4. 点击右上角「发布版本」使权限生效！

⚠️  重要：如果不发布版本，权限不会生效！
""")

print("\n" + "=" * 70)
print("快速验证：你的应用是否有权限访问某个表格？")
print("=" * 70)

print("""
要确保应用能访问你的多维表格，你需要：

方法1：将应用添加为表格协作者
1. 打开飞书多维表格
2. 点击右上角「分享」
3. 添加协作者 → 搜索你的应用名称
4. 设置权限为「可编辑」

方法2：开启应用的数据权限范围（对于自建应用）
1. 在飞书开放平台 → 应用 → 权限管理
2. 找到「数据权限范围」
3. 设置为「全部员工」或指定部门
""")

print("\n" + "=" * 70)
print("配置完成后，请运行以下命令测试：")
print("=" * 70)

print("""
# 1. 快速测试（验证基础连接，已通过）
python quick_test.py

# 2. 完整端到端测试（需要先配置 FEISHU_TEST_APP_TOKEN 和 FEISHU_TEST_TABLE_ID）
python e2e_test.py

# 3. 查看使用示例
python examples/usage_example.py
""")

print("\n" + "=" * 70)
print("当前状态总结")
print("=" * 70)

print(f"""
✅ FEISHU_APP_ID: 已配置
✅ FEISHU_APP_SECRET: 已配置  
✅ Token获取成功: 是

❌ FEISHU_TEST_APP_TOKEN: 未配置（需要手动添加到 .env）
❌ FEISHU_TEST_TABLE_ID: 未配置（需要手动添加到 .env）
⏸️ FEISHU_TEST_FOLDER_TOKEN: 可选

请按上述说明获取 app_token 和 table_id，然后添加到 .env 文件中。
""")
