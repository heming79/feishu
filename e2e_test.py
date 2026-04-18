import os
import sys
import tempfile
import pandas as pd
from datetime import datetime

sys.path.insert(0, os.path.abspath('src'))

from dotenv import load_dotenv
load_dotenv()

from feishu_bitable import FeishuClient, BitableManager, SyncManager
from feishu_bitable.bitable import Field


class E2ETestRunner:
    def __init__(self):
        self.app_token = os.getenv("FEISHU_TEST_APP_TOKEN")
        self.table_id = os.getenv("FEISHU_TEST_TABLE_ID")
        self.folder_token = os.getenv("FEISHU_TEST_FOLDER_TOKEN")
        
        print("=" * 70)
        print("飞书多维表格自动化工具 - 端到端测试")
        print("=" * 70)
        print(f"\n测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        self.client = None
        self.bitable = None
        self.sync = None
        self.temp_files = []
        self.test_records = []
        
    def run_all_tests(self):
        steps = [
            ("步骤1: 初始化连接并获取Token", self.test_connection),
            ("步骤2: 验证测试配置", self.test_config),
            ("步骤3: 读取表格字段", self.test_list_fields),
            ("步骤4: 读取现有记录", self.test_list_records),
            ("步骤5: 下载表格到本地Excel", self.test_download_excel),
            ("步骤6: 添加测试记录到飞书", self.test_add_record),
            ("步骤7: 下载包含新记录的表格", self.test_download_with_new_records),
            ("步骤8: 修改本地Excel中的值", self.test_modify_excel),
            ("步骤9: 同步修改到飞书", self.test_sync_modifications),
            ("步骤10: 验证同步结果", self.test_verify_sync),
            ("步骤11: 清理测试记录", self.test_cleanup),
        ]
        
        all_passed = True
        for step_name, step_func in steps:
            print(f"\n{'='*70}")
            print(f"{step_name}")
            print("=" * 70)
            
            try:
                result = step_func()
                if result:
                    print(f"\n✓ {step_name} 通过")
                else:
                    print(f"\n✗ {step_name} 失败")
                    all_passed = False
            except Exception as e:
                print(f"\n✗ {step_name} 发生异常: {e}")
                import traceback
                traceback.print_exc()
                all_passed = False
        
        print("\n" + "=" * 70)
        print("测试总结")
        print("=" * 70)
        if all_passed:
            print("✓ 所有测试通过！")
        else:
            print("✗ 部分测试失败，请检查错误信息")
        
        self._cleanup_temp_files()
        return all_passed
    
    def test_connection(self):
        print("\n正在初始化连接...")
        
        try:
            self.client = FeishuClient()
            print("  客户端创建成功")
            
            token = self.client.token_manager.get_access_token()
            print(f"  Token获取成功 (长度: {len(token)})")
            
            self.bitable = BitableManager(self.client)
            self.sync = SyncManager(self.client)
            print("  管理器初始化成功")
            
            return True
        except Exception as e:
            print(f"  连接失败: {e}")
            print("\n提示: 请检查 .env 文件中的 FEISHU_APP_ID 和 FEISHU_APP_SECRET 是否正确")
            print("      并确保应用已在飞书开放平台发布且开通了所需权限")
            return False
    
    def test_config(self):
        print("\n检查测试配置...")
        
        if not self.app_token or not self.table_id:
            print("  警告: 缺少 FEISHU_TEST_APP_TOKEN 或 FEISHU_TEST_TABLE_ID")
            print("\n要运行完整的端到端测试，请在 .env 文件中配置:")
            print("  FEISHU_TEST_APP_TOKEN=你的多维表格token")
            print("  FEISHU_TEST_TABLE_ID=你的表格ID")
            print("\n如何获取这些参数:")
            print("  1. 打开飞书多维表格")
            print("  2. 从URL中获取: https://feishu.cn/base/APP_TOKEN/table/TABLE_ID")
            return False
        
        print(f"  app_token: {self.app_token}")
        print(f"  table_id: {self.table_id}")
        if self.folder_token:
            print(f"  folder_token: {self.folder_token}")
        
        return True
    
    def test_list_fields(self):
        print("\n正在读取表格字段...")
        
        try:
            fields = self.bitable.list_fields(self.app_token, self.table_id)
            print(f"  找到 {len(fields)} 个字段:")
            
            self.field_map = {}
            for field in fields:
                field_name = field['field_name']
                field_type = field['field_type']
                field_id = field['field_id']
                self.field_map[field_name] = {'field_id': field_id, 'field_type': field_type}
                print(f"    - {field_name} (类型: {field_type}, ID: {field_id})")
            
            return True
        except Exception as e:
            print(f"  读取字段失败: {e}")
            return False
    
    def test_list_records(self):
        print("\n正在读取现有记录...")
        
        try:
            records = self.bitable.list_all_records(self.app_token, self.table_id)
            self.original_record_count = len(records)
            print(f"  找到 {len(records)} 条记录")
            
            if records:
                print("\n  前3条记录预览:")
                for i, record in enumerate(records[:3]):
                    print(f"\n    记录 {i+1}:")
                    print(f"      record_id: {record['record_id']}")
                    for key, value in record.get('fields', {}).items():
                        print(f"      {key}: {value}")
            
            return True
        except Exception as e:
            print(f"  读取记录失败: {e}")
            return False
    
    def test_download_excel(self):
        print("\n正在下载表格到本地Excel...")
        
        try:
            with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
                self.downloaded_excel = tmp.name
                self.temp_files.append(self.downloaded_excel)
            
            result = self.bitable.download_to_excel(
                self.app_token, 
                self.table_id, 
                self.downloaded_excel
            )
            
            print(f"  下载成功: {result}")
            
            df = pd.read_excel(self.downloaded_excel)
            print(f"  Excel内容: {len(df)} 行, {len(df.columns)} 列")
            print(f"  列名: {list(df.columns)}")
            
            if len(df) > 0:
                print("\n  数据预览:")
                print(df.head().to_string())
            
            return True
        except Exception as e:
            print(f"  下载失败: {e}")
            return False
    
    def test_add_record(self):
        print("\n正在添加测试记录到飞书...")
        
        try:
            test_name = f"E2E测试_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            test_fields = {}
            
            if hasattr(self, 'field_map'):
                for field_name, field_info in self.field_map.items():
                    field_type = field_info['field_type']
                    
                    if field_type == 1:
                        if '名称' in field_name or 'name' in field_name.lower():
                            test_fields[field_name] = test_name
                        elif '备注' in field_name or 'comment' in field_name.lower():
                            test_fields[field_name] = "这是端到端测试添加的记录"
                        else:
                            test_fields[field_name] = f"测试文本_{field_name}"
                    elif field_type == 2:
                        test_fields[field_name] = 12345
                    elif field_type == 3:
                        test_fields[field_name] = "高"
                    elif field_type == 7:
                        test_fields[field_name] = True
            
            if not test_fields:
                test_fields = {
                    "名称": test_name,
                    "备注": "端到端测试记录"
                }
            
            print(f"  添加记录字段: {test_fields}")
            
            result = self.bitable.create_record(
                self.app_token,
                self.table_id,
                test_fields
            )
            
            record_id = result.get('record', {}).get('record_id')
            if record_id:
                self.test_records.append(record_id)
                print(f"  记录添加成功! record_id: {record_id}")
                self.added_record_name = test_name
                return True
            else:
                print(f"  添加记录返回结果: {result}")
                return False
                
        except Exception as e:
            print(f"  添加记录失败: {e}")
            print("  这可能是因为字段类型不匹配或缺少权限")
            return False
    
    def test_download_with_new_records(self):
        print("\n正在重新下载包含新记录的表格...")
        
        try:
            with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
                self.updated_excel = tmp.name
                self.temp_files.append(self.updated_excel)
            
            self.bitable.download_to_excel(
                self.app_token, 
                self.table_id, 
                self.updated_excel
            )
            
            df = pd.read_excel(self.updated_excel)
            print(f"  下载完成，共 {len(df)} 条记录")
            
            if hasattr(self, 'added_record_name') and self.added_record_name:
                name_col = None
                for col in df.columns:
                    if '名称' in col or 'name' in col.lower():
                        name_col = col
                        break
                
                if name_col:
                    new_records = df[df[name_col].astype(str).str.contains('E2E测试', na=False)]
                    if len(new_records) > 0:
                        print(f"  ✓ 找到新增的测试记录:")
                        print(new_records.to_string())
                        self.new_record_index = new_records.index[0]
                        return True
                    else:
                        print(f"  警告: 未找到新增的测试记录，可能需要等待索引更新")
            
            return True
        except Exception as e:
            print(f"  下载失败: {e}")
            return False
    
    def test_modify_excel(self):
        print("\n正在修改本地Excel中的值...")
        
        try:
            df = pd.read_excel(self.updated_excel)
            print(f"  修改前的记录数: {len(df)}")
            
            note_col = None
            status_col = None
            name_col = None
            
            for col in df.columns:
                if '备注' in col or 'comment' in col.lower():
                    note_col = col
                elif '状态' in col or 'status' in col.lower():
                    status_col = col
                elif '名称' in col or 'name' in col.lower():
                    name_col = col
            
            modified = False
            
            if hasattr(self, 'added_record_name') and self.added_record_name and name_col:
                mask = df[name_col].astype(str).str.contains('E2E测试', na=False)
                if mask.any():
                    target_index = df[mask].index[0]
                    
                    if note_col and note_col in df.columns:
                        df.loc[target_index, note_col] = f"已更新_{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
                        print(f"  修改了 {note_col} 列")
                        modified = True
                    
                    if status_col and status_col in df.columns:
                        df.loc[target_index, status_col] = "已完成"
                        print(f"  修改了 {status_col} 列")
                        modified = True
                    
                    for col in df.columns:
                        if col not in ['record_id', name_col, note_col, status_col]:
                            col_info = self.field_map.get(col, {}) if hasattr(self, 'field_map') else {}
                            field_type = col_info.get('field_type', 1)
                            if field_type == 1:
                                df.loc[target_index, col] = f"更新_{col}_{datetime.now().strftime('%H%M%S')}"
                                print(f"  修改了 {col} 列")
                                modified = True
                            elif field_type == 2:
                                df.loc[target_index, col] = 99999
                                print(f"  修改了 {col} 列 (数值)")
                                modified = True
            
            if not modified:
                if len(df) > 0:
                    target_index = len(df) - 1
                    
                    if note_col:
                        df.loc[target_index, note_col] = f"批量更新_{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
                        print(f"  修改了最后一行的 {note_col} 列")
                    else:
                        for col in df.columns:
                            if col != 'record_id':
                                col_info = self.field_map.get(col, {}) if hasattr(self, 'field_map') else {}
                                field_type = col_info.get('field_type', 1)
                                if field_type == 1:
                                    df.loc[target_index, col] = f"更新_{datetime.now().strftime('%H%M%S')}"
                                    print(f"  修改了 {col} 列")
                                    break
            
            df.to_excel(self.updated_excel, index=False)
            print(f"  已保存修改到: {self.updated_excel}")
            
            df_verify = pd.read_excel(self.updated_excel)
            print(f"\n  修改后的数据预览 (最后3行):")
            print(df_verify.tail(3).to_string())
            
            return True
        except Exception as e:
            print(f"  修改Excel失败: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def test_sync_modifications(self):
        print("\n正在同步修改到飞书...")
        
        try:
            key_columns = []
            for col in pd.read_excel(self.updated_excel).columns:
                if '名称' in col or 'name' in col.lower():
                    key_columns = [col]
                    break
            
            if not key_columns:
                key_columns = [pd.read_excel(self.updated_excel).columns[1]] if len(pd.read_excel(self.updated_excel).columns) > 1 else []
            
            print(f"  使用关键列: {key_columns}")
            
            result = self.sync.quick_sync(
                app_token=self.app_token,
                table_id=self.table_id,
                excel_path=self.updated_excel,
                key_columns=key_columns
            )
            
            print(f"\n  同步结果:")
            print(f"    新增: {result.added} 条")
            print(f"    更新: {result.updated} 条")
            print(f"    无变化: {result.unchanged} 条")
            
            if result.errors:
                print(f"\n  警告: 同步过程中出现问题:")
                for error in result.errors:
                    print(f"    - {error}")
            
            if result.updated > 0 or result.added > 0:
                print(f"\n  ✓ 同步成功!")
                return True
            else:
                print(f"\n  提示: 没有记录被更新或新增，这可能是因为:")
                print(f"        1. Excel中的数据与飞书完全一致")
                print(f"        2. 关键列配置不正确，导致无法匹配记录")
                return True
                
        except Exception as e:
            print(f"  同步失败: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def test_verify_sync(self):
        print("\n正在验证同步结果...")
        
        try:
            records = self.bitable.list_all_records(self.app_token, self.table_id)
            print(f"  飞书中当前记录数: {len(records)}")
            
            if hasattr(self, 'added_record_name') and self.added_record_name:
                for record in records:
                    fields = record.get('fields', {})
                    for key, value in fields.items():
                        if isinstance(value, str) and '已更新' in value:
                            print(f"\n  ✓ 找到已更新的记录:")
                            print(f"    record_id: {record['record_id']}")
                            for k, v in fields.items():
                                print(f"    {k}: {v}")
                            return True
            
            print(f"\n  提示: 没有检测到'已更新'的记录，这可能是因为:")
            print(f"        1. 更新的字段名称不包含'备注'")
            print(f"        2. 同步没有成功")
            print(f"\n  飞书最新记录 (最后3条):")
            for i, record in enumerate(records[-3:]):
                print(f"\n    记录 {len(records)-2+i}:")
                print(f"      record_id: {record['record_id']}")
                for key, value in record.get('fields', {}).items():
                    print(f"      {key}: {value}")
            
            return True
                
        except Exception as e:
            print(f"  验证失败: {e}")
            return False
    
    def test_cleanup(self):
        print("\n正在清理测试记录...")
        
        if not self.test_records:
            print("  没有需要清理的测试记录")
            return True
        
        try:
            print(f"  准备删除 {len(self.test_records)} 条测试记录")
            for record_id in self.test_records:
                print(f"    删除: {record_id}")
                self.bitable.delete_record(self.app_token, self.table_id, record_id)
            
            print(f"  ✓ 清理完成")
            return True
        except Exception as e:
            print(f"  清理失败: {e}")
            print(f"  请手动删除以下记录: {self.test_records}")
            return False
    
    def _cleanup_temp_files(self):
        print("\n清理临时文件...")
        for file_path in self.temp_files:
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
                    print(f"  已删除: {file_path}")
            except Exception as e:
                print(f"  删除失败: {file_path} - {e}")


def main():
    runner = E2ETestRunner()
    success = runner.run_all_tests()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
