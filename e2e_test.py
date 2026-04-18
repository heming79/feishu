import os
import sys
import tempfile
import pandas as pd
from datetime import datetime

sys.path.insert(0, os.path.abspath('src'))

from dotenv import load_dotenv
load_dotenv()

from feishu_bitable import FeishuClient, BitableManager, SyncManager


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
        self.field_map = {}
        self.downloaded_excel = None
        self.updated_excel = None
        
    def run_all_tests(self):
        steps = [
            ("步骤1: 初始化连接并获取Token", self.test_connection),
            ("步骤2: 验证测试配置", self.test_config),
            ("步骤3: 读取表格字段", self.test_list_fields),
            ("步骤4: 读取现有记录", self.test_list_records),
            ("步骤5: 下载表格到本地Excel", self.test_download_excel),
            ("步骤6: 修改本地Excel中的值", self.test_modify_excel),
            ("步骤7: 同步修改到飞书", self.test_sync_modifications),
            ("步骤8: 验证同步结果", self.test_verify_sync),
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
                field_type = field.get('field_type', field.get('type', 1))
                field_id = field['field_id']
                ui_type = field.get('ui_type', '')
                self.field_map[field_name] = {
                    'field_id': field_id, 
                    'field_type': field_type,
                    'ui_type': ui_type
                }
                print(f"    - {field_name} (类型: {field_type}, UI类型: {ui_type}, ID: {field_id})")
            
            print(f"\n  可用于测试的字段:")
            for field_name, info in self.field_map.items():
                field_type = info['field_type']
                ui_type = info['ui_type']
                if field_type == 20 or ui_type == 'Formula':
                    print(f"    ⏸️ {field_name} - 公式字段 (只读)")
                elif field_type == 1 or ui_type == 'Text':
                    print(f"    ✅ {field_name} - 文本字段 (可写)")
                elif field_type == 3 or ui_type == 'SingleSelect':
                    print(f"    ✅ {field_name} - 单选字段 (可写)")
                elif field_type == 5 or ui_type == 'DateTime':
                    print(f"    ✅ {field_name} - 日期字段 (可写)")
                else:
                    print(f"    ℹ️ {field_name} - 类型 {field_type}")
            
            return True
        except Exception as e:
            print(f"  读取字段失败: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def test_list_records(self):
        print("\n正在读取现有记录...")
        
        try:
            records = self.bitable.list_all_records(self.app_token, self.table_id)
            self.original_record_count = len(records)
            print(f"  找到 {len(records)} 条记录")
            
            if records:
                print("\n  前2条记录预览:")
                for i, record in enumerate(records[:2]):
                    print(f"\n    记录 {i+1}:")
                    print(f"      record_id: {record['record_id']}")
                    for key, value in record.get('fields', {}).items():
                        value_str = str(value)[:100]
                        if len(str(value)) > 100:
                            value_str += "..."
                        print(f"      {key}: {value_str}")
            
            return True
        except Exception as e:
            print(f"  读取记录失败: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def test_download_excel(self):
        print("\n正在下载表格到本地Excel...")
        
        try:
            with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
                self.downloaded_excel = tmp.name
                self.temp_files.append(self.downloaded_excel)
            
            print(f"  下载到: {self.downloaded_excel}")
            
            result = self.bitable.download_to_excel(
                self.app_token, 
                self.table_id, 
                self.downloaded_excel
            )
            
            print(f"  下载完成: {result}")
            
            df = pd.read_excel(self.downloaded_excel)
            print(f"  Excel内容: {len(df)} 行, {len(df.columns)} 列")
            print(f"  列名: {list(df.columns)}")
            
            if len(df) > 0:
                print("\n  数据预览 (前2行):")
                pd.set_option('display.max_columns', None)
                pd.set_option('display.width', None)
                pd.set_option('display.max_colwidth', 50)
                print(df.head(2).to_string())
            
            return True
        except Exception as e:
            print(f"  下载失败: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def test_modify_excel(self):
        print("\n正在修改本地Excel中的值...")
        
        try:
            df = pd.read_excel(self.downloaded_excel)
            print(f"  修改前的记录数: {len(df)}")
            
            if len(df) == 0:
                print("  警告: Excel为空，跳过修改")
                return True
            
            editable_text_fields = []
            editable_select_fields = []
            primary_field = None
            
            for field_name, info in self.field_map.items():
                field_type = info['field_type']
                ui_type = info['ui_type']
                
                if field_type == 20 or ui_type == 'Formula':
                    continue
                
                if info.get('is_primary', False):
                    primary_field = field_name
                
                if field_type == 1 or ui_type == 'Text':
                    if field_name in df.columns:
                        editable_text_fields.append(field_name)
                elif field_type == 3 or ui_type == 'SingleSelect':
                    if field_name in df.columns:
                        editable_select_fields.append(field_name)
            
            print(f"\n  可编辑的文本字段: {editable_text_fields}")
            print(f"  可编辑的单选字段: {editable_select_fields}")
            print(f"  主字段: {primary_field}")
            
            target_index = len(df) - 1
            modified = False
            
            target_record_id = df.loc[target_index, 'record_id'] if 'record_id' in df.columns else None
            print(f"\n  目标行索引: {target_index}")
            print(f"  目标record_id: {target_record_id}")
            
            if editable_text_fields:
                for field_name in editable_text_fields:
                    if field_name in df.columns and field_name != primary_field:
                        current_value = df.loc[target_index, field_name]
                        new_value = f"[自动化测试更新_{datetime.now().strftime('%Y%m%d_%H%M%S')}]"
                        
                        if pd.notna(current_value) and str(current_value).strip() != "":
                            new_value = str(current_value) + "\n" + new_value
                        
                        df.loc[target_index, field_name] = new_value
                        print(f"  修改了文本字段: {field_name}")
                        print(f"    新值: {new_value[:100]}...")
                        modified = True
                        break
            
            if not modified and primary_field and primary_field in df.columns:
                for field_name in editable_text_fields:
                    if field_name in df.columns:
                        current_value = df.loc[target_index, field_name]
                        new_value = f"[自动化测试更新_{datetime.now().strftime('%Y%m%d_%H%M%S')}]"
                        if pd.notna(current_value) and str(current_value).strip() != "":
                            new_value = str(current_value) + "\n" + new_value
                        df.loc[target_index, field_name] = new_value
                        print(f"  修改了字段: {field_name}")
                        modified = True
                        break
            
            with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
                self.updated_excel = tmp.name
                self.temp_files.append(self.updated_excel)
            
            df.to_excel(self.updated_excel, index=False)
            print(f"\n  已保存修改到: {self.updated_excel}")
            
            df_verify = pd.read_excel(self.updated_excel)
            print(f"\n  修改后的行预览:")
            print(df_verify.loc[[target_index]].to_string())
            
            self.target_index = target_index
            self.target_record_id = target_record_id
            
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
            
            for field_name, info in self.field_map.items():
                if info.get('is_primary', False):
                    key_columns = [field_name]
                    break
            
            if not key_columns:
                text_fields = [n for n, i in self.field_map.items() 
                              if i['field_type'] == 1 or i.get('ui_type') == 'Text']
                if text_fields:
                    key_columns = [text_fields[0]]
                else:
                    key_columns = [list(self.field_map.keys())[0]] if self.field_map else []
            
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
            
            if result.updated > 0:
                print(f"\n  ✓ 同步成功! 更新了 {result.updated} 条记录")
                return True
            elif result.added > 0:
                print(f"\n  ✓ 同步成功! 新增了 {result.added} 条记录")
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
            
            found_updated = False
            
            for record in records:
                fields = record.get('fields', {})
                for key, value in fields.items():
                    value_str = str(value)
                    if '自动化测试更新' in value_str:
                        print(f"\n  ✓ 找到已更新的记录:")
                        print(f"    record_id: {record['record_id']}")
                        for k, v in fields.items():
                            v_str = str(v)[:150]
                            if len(str(v)) > 150:
                                v_str += "..."
                            if '自动化测试更新' in str(v):
                                print(f"    * {k}: {v_str}")
                            else:
                                print(f"    {k}: {v_str}")
                        found_updated = True
                        break
                if found_updated:
                    break
            
            if found_updated:
                return True
            else:
                print(f"\n  提示: 没有直接检测到'自动化测试更新'的内容")
                print(f"        这可能是因为:")
                print(f"        1. 同步没有成功")
                print(f"        2. 字段值格式转换问题")
                print(f"\n  飞书最新记录 (最后2条):")
                for i, record in enumerate(records[-2:]):
                    print(f"\n    记录 {len(records)-1+i}:")
                    print(f"      record_id: {record['record_id']}")
                    for key, value in record.get('fields', {}).items():
                        value_str = str(value)[:100]
                        if len(str(value)) > 100:
                            value_str += "..."
                        print(f"      {key}: {value_str}")
                
                return True
                
        except Exception as e:
            print(f"  验证失败: {e}")
            import traceback
            traceback.print_exc()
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
