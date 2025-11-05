#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Authing应用信息获取脚本
功能：获取Authing用户池下所有应用的ID和相关信息
"""

import os
import yaml
from datetime import datetime
from authing.v2.management import ManagementClient, ManagementClientOptions


def load_config(config_file='config.yaml'):
    """加载配置文件"""
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        # 只返回Authing账号
        accounts = config.get('accounts', [])
        return [acc for acc in accounts if acc.get('cloud_type') == 'authing']
    except FileNotFoundError:
        print(f"错误：配置文件 {config_file} 不存在")
        return []
    except yaml.YAMLError as e:
        print(f"错误：配置文件格式错误 - {e}")
        return []


def get_management_client(user_pool_id, secret, host=None):
    """创建Authing管理客户端"""
    # 如果提供了自定义host，需要在options中设置
    if host:
        # 去掉host末尾的斜杠，避免URL拼接问题
        host = host.rstrip('/')
        options = ManagementClientOptions(
            user_pool_id=user_pool_id,
            secret=secret,
            host=host
        )
    else:
        options = ManagementClientOptions(
            user_pool_id=user_pool_id,
            secret=secret
        )
    return ManagementClient(options=options)


def list_applications(client):
    """获取所有应用列表（支持分页）"""
    all_apps = []
    page = 1
    limit = 10  # 每页最多10条
    
    try:
        while True:
            # 使用 applications.list() 方法获取应用列表
            response = client.applications.list(page=page, limit=limit)
            
            # 根据示例脚本，响应直接是字典格式
            if response and isinstance(response, dict):
                # 检查是否有totalCount和list字段
                if 'totalCount' in response and 'list' in response:
                    total_count = response['totalCount']
                    apps = response['list']
                    
                    if apps:
                        all_apps.extend(apps)
                        print(f"    已获取 {len(apps)} 个应用（总计: {len(all_apps)}/{total_count}）")
                        
                        # 检查是否还有下一页
                        if len(all_apps) >= total_count:
                            break
                        
                        page += 1
                    else:
                        # 空列表，没有更多应用
                        break
                else:
                    # 响应格式不符合预期，打印调试信息
                    print(f"    [调试] 响应键: {list(response.keys())}")
                    break
            else:
                print(f"    [调试] 响应格式异常: {type(response)}")
                break
                
    except Exception as e:
        print(f"获取应用列表失败：{str(e)}")
        print(f"    提示：请检查user_pool_id、secret和host配置是否正确")
        
    return all_apps


def main():
    """主函数"""
    # 获取脚本所在目录
    script_dir = os.path.dirname(os.path.abspath(__file__))
    config_file = os.path.join(script_dir, 'config.yaml')
    
    # 创建输出目录
    output_dir = os.path.join(script_dir, 'output')
    os.makedirs(output_dir, exist_ok=True)
    
    # 生成输出文件名（带时间戳）
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = os.path.join(output_dir, f'authing_app_{timestamp}.txt')
    
    # 加载配置
    accounts = load_config(config_file)
    
    if not accounts:
        print("错误：没有可用的Authing账号配置")
        return
    
    print("=" * 80)
    print("Authing应用信息汇总")
    print("=" * 80)
    print()
    
    # 用于收集所有结果
    all_results = []
    
    # 遍历每个账号
    for account in accounts:
        account_name = account.get('name', '未命名账号')
        enabled = account.get('enabled', True)  # 默认为True
        user_pool_id = account.get('user_pool_id')
        secret = account.get('secret')
        host = account.get('host')
        
        # 检查是否启用
        if not enabled:
            print(f"[{account_name}] 跳过：已禁用（enabled=false）")
            print()
            continue
        
        if not user_pool_id or not secret:
            print(f"[{account_name}] 跳过：user_pool_id或secret未配置")
            print()
            continue
        
        if user_pool_id == 'your_userpool_id' or secret == 'your_secret':
            print(f"[{account_name}] 跳过：请先配置正确的user_pool_id和secret")
            print()
            continue
        
        print(f"[{account_name}]")
        print("-" * 80)
        
        try:
            print(f"  正在获取应用列表...")
            # 创建客户端
            client = get_management_client(user_pool_id, secret, host)
            
            # 获取应用列表（支持分页）
            apps = list_applications(client)
            
            if not apps:
                print("    未找到任何应用")
                print()
                continue
            
            print(f"  应用信息：")
            # 遍历每个应用
            for app in apps:
                # 应用数据是字典格式
                app_id = app.get('id', 'N/A')
                app_name = app.get('name', 'N/A')
                app_identifier = app.get('identifier', 'N/A')
                protocol = app.get('protocol', 'N/A')
                is_integrate = app.get('isIntegrate', False)
                
                # 输出格式：账号名 | 应用ID | 应用名称
                result_line = f"{account_name} | {app_id} | {app_name}"
                print(f"    ✓ {result_line}")
                
                all_results.append({
                    'platform': 'Authing',
                    'account': account_name,
                    'app_id': app_id,
                    'app_name': app_name,
                    'app_identifier': app_identifier,
                    'protocol': protocol,
                    'is_integrate': is_integrate
                })
            
            print()
            
        except Exception as e:
            print(f"  处理Authing账号时出错：{str(e)}")
            print()
    
    print("=" * 80)
    print("扫描完成")
    print("=" * 80)
    print()
    
    # 将结果写入文件
    if all_results:
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("Authing应用信息汇总\n")
            f.write(f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 80 + "\n\n")
            
            for result in all_results:
                line = f"{result['account']} | {result['app_id']} | {result['app_name']}\n"
                f.write(line)
            
            f.write("\n" + "=" * 80 + "\n")
            f.write(f"共找到 {len(all_results)} 个应用\n")
            f.write("=" * 80 + "\n")
        
        print(f"✓ 结果已保存到文件: {output_file}")
        print(f"✓ 共找到 {len(all_results)} 个应用")
    else:
        print("未找到任何应用")


if __name__ == '__main__':
    main()

