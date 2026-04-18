import os
import sys
from dotenv import load_dotenv

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from feishu_bitable import FeishuClient, BitableManager, SyncManager
from feishu_bitable.bitable import Field


load_dotenv()


def example_basic_usage():
    print("=" * 50)
    print("示例1: 基本使用 - 初始化客户端")
    print("=" * 50)
    
    client = FeishuClient()
    print("客户端初始化成功!")
    
    bitable = BitableManager(client)
    sync = SyncManager(client)
    print("管理器创建成功!")
    
    return client, bitable, sync


def example_read_bitable(app_token: str, table_id: str):
    print("\n" + "=" * 50)
    print("示例2: 读取多维表格数据")
    print("=" * 50)
    
    client = FeishuClient()
    bitable = BitableManager(client)
    
    print(f"\n读取表格字段...")
    fields = bitable.list_fields(app_token, table_id)
    print(f"字段数量: {len(fields)}")
    for field in fields:
        print(f"  - {field['field_name']} (类型: {field['field_type']})")
    
    print(f"\n读取表格记录...")
    records = bitable.list_all_records(app_token, table_id)
    print(f"记录数量: {len(records)}")
    
    if records:
        print("\n第一条记录:")
        first_record = records[0]
        print(f"  record_id: {first_record['record_id']}")
        for key, value in first_record.get('fields', {}).items():
            print(f"  {key}: {value}")
    
    return records


def example_download_to_excel(app_token: str, table_id: str, output_path: str):
    print("\n" + "=" * 50)
    print("示例3: 下载多维表格到本地Excel")
    print("=" * 50)
    
    client = FeishuClient()
    bitable = BitableManager(client)
    
    print(f"\n下载表格到: {output_path}")
    result = bitable.download_to_excel(app_token, table_id, output_path)
    print(f"下载成功! 文件保存在: {result}")
    
    import pandas as pd
    df = pd.read_excel(output_path)
    print(f"\nExcel文件内容预览:")
    print(df.head())
    
    return output_path


def example_sync_excel_to_bitable(app_token: str, table_id: str, excel_path: str):
    print("\n" + "=" * 50)
    print("示例4: 同步本地Excel到多维表格")
    print("=" * 50)
    
    client = FeishuClient()
    sync = SyncManager(client)
    
    print(f"\n读取Excel文件: {excel_path}")
    df = sync.read_excel(excel_path)
    print(f"Excel中共有 {len(df)} 条记录")
    
    print("\n开始同步...")
    print("设置:")
    print("  - 添加新记录: 是")
    print("  - 更新已有记录: 是")
    print("  - 删除缺失记录: 否 (安全模式)")
    
    result = sync.quick_sync(
        app_token=app_token,
        table_id=table_id,
        excel_path=excel_path,
        key_columns=["名称"]
    )
    
    print("\n同步结果:")
    print(f"  - 新增: {result.added} 条")
    print(f"  - 更新: {result.updated} 条")
    print(f"  - 无变化: {result.unchanged} 条")
    
    if result.errors:
        print("\n警告: 同步过程中出现以下问题:")
        for error in result.errors:
            print(f"  - {error}")
    
    return result


def example_create_bitable(folder_token: str):
    print("\n" + "=" * 50)
    print("示例5: 创建新的多维表格")
    print("=" * 50)
    
    client = FeishuClient()
    bitable = BitableManager(client)
    
    fields = [
        Field(field_name="名称", field_type=1),
        Field(field_name="状态", field_type=3, property={
            "options": [
                {"name": "未开始"},
                {"name": "进行中"},
                {"name": "已完成"}
            ]
        }),
        Field(field_name="截止日期", field_type=5),
        Field(field_name="优先级", field_type=3, property={
            "options": [
                {"name": "高"},
                {"name": "中"},
                {"name": "低"}
            ]
        }),
        Field(field_name="备注", field_type=1)
    ]
    
    print(f"\n创建多维表格...")
    result = bitable.create_bitable(
        folder_token=folder_token,
        name="自动化测试表格",
        fields=fields,
        table_name="任务列表"
    )
    
    print(f"\n创建成功!")
    print(f"  app_token: {result.get('app', {}).get('token')}")
    print(f"  名称: {result.get('app', {}).get('name')}")
    
    return result


def example_full_workflow():
    print("\n" + "=" * 50)
    print("示例6: 完整工作流演示")
    print("=" * 50)
    
    print("\n此示例演示以下完整流程:")
    print("1. 从飞书下载多维表格到Excel")
    print("2. 本地修改Excel内容")
    print("3. 将修改同步回飞书")
    
    app_token = os.getenv("FEISHU_TEST_APP_TOKEN")
    table_id = os.getenv("FEISHU_TEST_TABLE_ID")
    
    if not app_token or not table_id:
        print("\n跳过此示例: 请在.env文件中配置 FEISHU_TEST_APP_TOKEN 和 FEISHU_TEST_TABLE_ID")
        return
    
    client = FeishuClient()
    bitable = BitableManager(client)
    sync = SyncManager(client)
    
    excel_path = "workflow_example.xlsx"
    
    print(f"\n步骤1: 下载表格到 {excel_path}")
    bitable.download_to_excel(app_token, table_id, excel_path)
    print("下载完成!")
    
    import pandas as pd
    df = pd.read_excel(excel_path)
    print(f"\n步骤2: 修改Excel内容 (添加测试记录)")
    
    new_row = {
        "名称": ["自动化测试记录"],
        "备注": ["这是通过Python脚本添加的测试数据"]
    }
    new_df = pd.DataFrame(new_row)
    
    df = pd.concat([df, new_df], ignore_index=True)
    df.to_excel(excel_path, index=False)
    print(f"已添加测试记录，现在共有 {len(df)} 条记录")
    
    print(f"\n步骤3: 同步修改回飞书")
    result = sync.quick_sync(
        app_token=app_token,
        table_id=table_id,
        excel_path=excel_path,
        key_columns=["名称"]
    )
    
    print(f"\n同步结果:")
    print(f"  - 新增: {result.added} 条")
    print(f"  - 更新: {result.updated} 条")
    
    print(f"\n清理临时文件...")
    if os.path.exists(excel_path):
        os.remove(excel_path)
        print("临时文件已删除")
    
    print("\n完整工作流演示完成!")


def main():
    print("飞书多维表格自动化工具 - 使用示例")
    print("=" * 50)
    
    example_basic_usage()
    
    app_token = os.getenv("FEISHU_TEST_APP_TOKEN")
    table_id = os.getenv("FEISHU_TEST_TABLE_ID")
    folder_token = os.getenv("FEISHU_TEST_FOLDER_TOKEN")
    
    if app_token and table_id:
        example_read_bitable(app_token, table_id)
        example_download_to_excel(app_token, table_id, "download_example.xlsx")
        
        if os.path.exists("download_example.xlsx"):
            example_sync_excel_to_bitable(app_token, table_id, "download_example.xlsx")
        
        example_full_workflow()
    else:
        print("\n提示: 要运行完整示例，请在.env文件中配置以下变量:")
        print("  - FEISHU_TEST_APP_TOKEN: 测试用的多维表格token")
        print("  - FEISHU_TEST_TABLE_ID: 测试用的表格ID")
        print("  - FEISHU_TEST_FOLDER_TOKEN: 创建新表格时的目标文件夹token")
    
    print("\n" + "=" * 50)
    print("所有示例运行完成!")
    print("=" * 50)


if __name__ == "__main__":
    main()
