#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
阿里云用户AK获取脚本
功能：获取阿里云账号下所有用户的AK信息
"""

import os
import yaml
from datetime import datetime
from alibabacloud_ims20190815.client import Client as ImsClient
from alibabacloud_tea_openapi import models as open_api_models
from alibabacloud_ims20190815 import models as ims_models
from alibabacloud_tea_util import models as util_models


def load_config(config_file='config.yaml'):
    """加载配置文件"""
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        # 只返回阿里云账号
        accounts = config.get('accounts', [])
        return [acc for acc in accounts if acc.get('cloud_type') == 'aliyun']
    except FileNotFoundError:
        print(f"错误：配置文件 {config_file} 不存在")
        return []
    except yaml.YAMLError as e:
        print(f"错误：配置文件格式错误 - {e}")
        return []


def get_ims_client(ak, sk):
    """创建IMS客户端"""
    config = open_api_models.Config(
        access_key_id=ak,
        access_key_secret=sk
    )
    # 使用全局endpoint
    config.endpoint = 'ims.aliyuncs.com'
    return ImsClient(config)


def list_users(client):
    """获取所有用户列表（支持分页）"""
    all_users = []
    marker = None
    max_items = 100  # 每页最大100条
    
    try:
        while True:
            request = ims_models.ListUserBasicInfosRequest(
                max_items=max_items,
                marker=marker
            )
            
            runtime = util_models.RuntimeOptions()
            response = client.list_user_basic_infos_with_options(request, runtime)
            
            if response.body.user_basic_infos and response.body.user_basic_infos.user_basic_info:
                users = response.body.user_basic_infos.user_basic_info
                all_users.extend(users)
                print(f"    已获取 {len(users)} 个用户（总计: {len(all_users)}）")
                
                # 检查是否还有下一页
                if response.body.is_truncated:
                    marker = response.body.marker
                else:
                    break
            else:
                break
                
    except Exception as e:
        print(f"获取用户列表失败：{str(e)}")
        
    return all_users


def list_user_access_keys(client, user_principal_name):
    """获取指定用户的所有AK"""
    try:
        request = ims_models.ListAccessKeysRequest(
            user_principal_name=user_principal_name
        )
        
        runtime = util_models.RuntimeOptions()
        response = client.list_access_keys_with_options(request, runtime)
        
        if response.body.access_keys and response.body.access_keys.access_key:
            return response.body.access_keys.access_key
        return []
        
    except Exception as e:
        # 某些用户可能没有权限查询，静默跳过
        return []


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
    output_file = os.path.join(output_dir, f'aliyun_ak_{timestamp}.txt')
    
    # 加载配置
    accounts = load_config(config_file)
    
    if not accounts:
        print("错误：没有可用的阿里云账号配置")
        return
    
    print("=" * 80)
    print("阿里云用户AK信息汇总")
    print("=" * 80)
    print()
    
    # 用于收集所有结果
    all_results = []
    
    # 遍历每个账号
    for account in accounts:
        account_name = account.get('name', '未命名账号')
        enabled = account.get('enabled', True)  # 默认为True
        ak = account.get('ak')
        sk = account.get('sk')
        
        # 检查是否启用
        if not enabled:
            print(f"[{account_name}] 跳过：已禁用（enabled=false）")
            print()
            continue
        
        if not ak or not sk:
            print(f"[{account_name}] 跳过：AK或SK未配置")
            print()
            continue
        
        if ak == 'your_ak_here' or sk == 'your_sk_here':
            print(f"[{account_name}] 跳过：请先配置正确的AK和SK")
            print()
            continue
        
        print(f"[{account_name}]")
        print("-" * 80)
        
        try:
            # 创建客户端
            client = get_ims_client(ak, sk)
            
            # 获取用户列表（支持分页）
            users = list_users(client)
            
            if not users:
                print("  未找到任何用户")
                print()
                continue
            
            # 遍历每个用户，获取其AK
            for user in users:
                user_name = user.user_principal_name
                display_name = user.display_name if hasattr(user, 'display_name') else user_name
                
                # 获取用户的所有AK
                access_keys = list_user_access_keys(client, user_name)
                
                if access_keys:
                    for key in access_keys:
                        access_key_id = key.access_key_id
                        status = key.status if hasattr(key, 'status') else 'Active'
                        create_date = key.create_date if hasattr(key, 'create_date') else 'N/A'
                        
                        # 输出格式：账号名 | AK | 用户名
                        result_line = f"{account_name} | {access_key_id} | {user_name}"
                        print(f"  {result_line}")
                        
                        # 只收集有AK的结果
                        all_results.append({
                            'cloud': '阿里云',
                            'account': account_name,
                            'ak': access_key_id,
                            'username': user_name,
                            'display_name': display_name,
                            'status': status,
                            'create_date': create_date
                        })
            
            print()
            
        except Exception as e:
            print(f"  处理账号时出错：{str(e)}")
            print()
    
    print("=" * 80)
    print("扫描完成")
    print("=" * 80)
    print()
    
    # 将结果写入文件（只写入有AK的记录）
    if all_results:
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("阿里云用户AK信息汇总\n")
            f.write(f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 80 + "\n\n")
            
            for result in all_results:
                line = f"{result['account']} | {result['ak']} | {result['username']}\n"
                f.write(line)
            
            f.write("\n" + "=" * 80 + "\n")
            f.write(f"共找到 {len(all_results)} 个AccessKey\n")
            f.write("=" * 80 + "\n")
        
        print(f"✓ 结果已保存到文件: {output_file}")
        print(f"✓ 共找到 {len(all_results)} 个AccessKey")
    else:
        print("未找到任何AccessKey")


if __name__ == '__main__':
    main()

