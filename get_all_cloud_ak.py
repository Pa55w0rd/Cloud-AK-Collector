#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多云用户AK获取脚本
功能：统一获取华为云、阿里云等云平台账号下所有用户的AK信息
"""

import os
import yaml
from datetime import datetime

# 华为云相关
try:
    from huaweicloudsdkcore.auth.credentials import GlobalCredentials
    from huaweicloudsdkcore.exceptions import exceptions as huawei_exceptions
    from huaweicloudsdkiam.v3.region.iam_region import IamRegion
    from huaweicloudsdkiam.v3 import *
    HUAWEI_AVAILABLE = True
except ImportError:
    HUAWEI_AVAILABLE = False
    print("警告：华为云SDK未安装，将跳过华为云账号")

# 阿里云相关
try:
    from alibabacloud_ims20190815.client import Client as ImsClient
    from alibabacloud_tea_openapi import models as open_api_models
    from alibabacloud_ims20190815 import models as ims_models
    from alibabacloud_tea_util import models as util_models
    ALIYUN_AVAILABLE = True
except ImportError:
    ALIYUN_AVAILABLE = False
    print("警告：阿里云SDK未安装，将跳过阿里云账号")

# Authing相关
try:
    from authing.v2.management import ManagementClient, ManagementClientOptions
    AUTHING_AVAILABLE = True
except ImportError:
    AUTHING_AVAILABLE = False
    print("警告：Authing SDK未安装，将跳过Authing账号")


def load_config(config_file='config.yaml'):
    """加载配置文件"""
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        return config.get('accounts', [])
    except FileNotFoundError:
        print(f"错误：配置文件 {config_file} 不存在")
        return []
    except yaml.YAMLError as e:
        print(f"错误：配置文件格式错误 - {e}")
        return []


# ==================== 华为云相关函数 ====================

def get_huawei_iam_client(ak, sk):
    """创建华为云IAM客户端"""
    credentials = GlobalCredentials(ak, sk)
    client = IamClient.new_builder() \
        .with_credentials(credentials) \
        .with_region(IamRegion.value_of("cn-north-4")) \
        .build()
    return client


def list_huawei_users(client):
    """获取华为云所有用户列表（支持分页）"""
    all_users = []
    try:
        # 华为云Keystone API一次性返回所有用户，通常不需要分页
        # 但我们保留分页逻辑以防万一
        request = KeystoneListUsersRequest()
        response = client.keystone_list_users(request)
        
        if response.users:
            all_users = response.users
            print(f"    已获取 {len(all_users)} 个用户")
    except huawei_exceptions.ClientRequestException as e:
        print(f"获取用户列表失败：{e.error_msg}")
        
    return all_users


def list_huawei_user_access_keys(client, user_id):
    """获取华为云指定用户的所有AK"""
    try:
        request = ListPermanentAccessKeysRequest()
        request.user_id = user_id
        response = client.list_permanent_access_keys(request)
        return response.credentials if response.credentials else []
    except huawei_exceptions.ClientRequestException as e:
        return []


def process_huawei_account(account):
    """处理华为云账号"""
    if not HUAWEI_AVAILABLE:
        return []
    
    account_name = account.get('name', '未命名账号')
    ak = account.get('ak')
    sk = account.get('sk')
    
    results = []
    
    try:
        print(f"  正在获取用户列表...")
        client = get_huawei_iam_client(ak, sk)
        users = list_huawei_users(client)
        
        if not users:
            print("    未找到任何用户")
            return results
        
        print(f"  正在获取用户AK信息...")
        for user in users:
            user_name = user.name
            user_id = user.id
            
            access_keys = list_huawei_user_access_keys(client, user_id)
            
            if access_keys:
                for key in access_keys:
                    access_key_id = key.access
                    status = key.status if hasattr(key, 'status') else 'active'
                    create_time = key.create_time if hasattr(key, 'create_time') else 'N/A'
                    
                    result_line = f"{account_name} | {access_key_id} | {user_name}"
                    print(f"    ✓ {result_line}")
                    
                    results.append({
                        'cloud': '华为云',
                        'account': account_name,
                        'ak': access_key_id,
                        'username': user_name,
                        'status': status,
                        'create_time': create_time
                    })
    except Exception as e:
        print(f"    处理华为云账号时出错：{str(e)}")
    
    return results


# ==================== 阿里云相关函数 ====================

def get_aliyun_ims_client(ak, sk):
    """创建阿里云IMS客户端"""
    config = open_api_models.Config(
        access_key_id=ak,
        access_key_secret=sk
    )
    config.endpoint = 'ims.aliyuncs.com'
    return ImsClient(config)


def list_aliyun_users(client):
    """获取阿里云所有用户列表（支持分页）"""
    all_users = []
    marker = None
    max_items = 100
    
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
                
                if response.body.is_truncated:
                    marker = response.body.marker
                else:
                    break
            else:
                break
                
    except Exception as e:
        print(f"获取用户列表失败：{str(e)}")
        
    return all_users


def list_aliyun_user_access_keys(client, user_principal_name):
    """获取阿里云指定用户的所有AK"""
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
        return []


def process_aliyun_account(account):
    """处理阿里云账号"""
    if not ALIYUN_AVAILABLE:
        return []
    
    account_name = account.get('name', '未命名账号')
    ak = account.get('ak')
    sk = account.get('sk')
    
    results = []
    
    try:
        print(f"  正在获取用户列表...")
        client = get_aliyun_ims_client(ak, sk)
        users = list_aliyun_users(client)
        
        if not users:
            print("    未找到任何用户")
            return results
        
        print(f"  正在获取用户AK信息...")
        for user in users:
            user_name = user.user_principal_name
            display_name = user.display_name if hasattr(user, 'display_name') else user_name
            
            access_keys = list_aliyun_user_access_keys(client, user_name)
            
            if access_keys:
                for key in access_keys:
                    access_key_id = key.access_key_id
                    status = key.status if hasattr(key, 'status') else 'Active'
                    create_date = key.create_date if hasattr(key, 'create_date') else 'N/A'
                    
                    result_line = f"{account_name} | {access_key_id} | {user_name}"
                    print(f"    ✓ {result_line}")
                    
                    results.append({
                        'cloud': '阿里云',
                        'account': account_name,
                        'ak': access_key_id,
                        'username': user_name,
                        'display_name': display_name,
                        'status': status,
                        'create_date': create_date
                    })
    except Exception as e:
        print(f"    处理阿里云账号时出错：{str(e)}")
    
    return results


# ==================== Authing相关函数 ====================

def get_authing_management_client(user_pool_id, secret, host=None):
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


def list_authing_applications(client):
    """获取Authing所有应用列表（支持分页）"""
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


def process_authing_account(account):
    """处理Authing账号"""
    if not AUTHING_AVAILABLE:
        return []
    
    account_name = account.get('name', '未命名账号')
    user_pool_id = account.get('user_pool_id')
    secret = account.get('secret')
    host = account.get('host')
    
    results = []
    
    try:
        print(f"  正在获取应用列表...")
        client = get_authing_management_client(user_pool_id, secret, host)
        apps = list_authing_applications(client)
        
        if not apps:
            print("    未找到任何应用")
            return results
        
        print(f"  应用信息：")
        for app in apps:
            # 应用数据是字典格式
            app_id = app.get('id', 'N/A')
            app_name = app.get('name', 'N/A')
            app_identifier = app.get('identifier', 'N/A')
            protocol = app.get('protocol', 'N/A')
            is_integrate = app.get('isIntegrate', False)
            
            result_line = f"{account_name} | {app_id} | {app_name}"
            print(f"    ✓ {result_line}")
            
            results.append({
                'cloud': 'Authing',
                'account': account_name,
                'app_id': app_id,
                'app_name': app_name,
                'app_identifier': app_identifier,
                'protocol': protocol,
                'is_integrate': is_integrate
            })
    except Exception as e:
        print(f"    处理Authing账号时出错：{str(e)}")
    
    return results


# ==================== 主函数 ====================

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
    output_file = os.path.join(output_dir, f'all_cloud_ak_{timestamp}.txt')
    
    # 加载配置
    accounts = load_config(config_file)
    
    if not accounts:
        print("错误：没有可用的账号配置")
        return
    
    print("=" * 80)
    print("多云用户AK信息汇总")
    print("=" * 80)
    print()
    
    # 用于收集所有结果
    all_results = []
    
    # 遍历每个账号
    for account in accounts:
        account_name = account.get('name', '未命名账号')
        cloud_type = account.get('cloud_type', 'huaweicloud')  # 默认华为云
        enabled = account.get('enabled', True)  # 默认为True
        
        # 检查是否启用
        if not enabled:
            print(f"[{account_name}] 跳过：已禁用（enabled=false）")
            print()
            continue
        
        # 根据云平台类型验证必需配置
        if cloud_type in ['huaweicloud', 'aliyun']:
            ak = account.get('ak')
            sk = account.get('sk')
            
            if not ak or not sk:
                print(f"[{account_name}] 跳过：AK或SK未配置")
                print()
                continue
            
            if ak == 'your_ak_here' or sk == 'your_sk_here':
                print(f"[{account_name}] 跳过：请先配置正确的AK和SK")
                print()
                continue
        
        elif cloud_type == 'authing':
            user_pool_id = account.get('user_pool_id')
            secret = account.get('secret')
            
            if not user_pool_id or not secret:
                print(f"[{account_name}] 跳过：user_pool_id或secret未配置")
                print()
                continue
            
            if user_pool_id == 'your_userpool_id' or secret == 'your_secret':
                print(f"[{account_name}] 跳过：请先配置正确的user_pool_id和secret")
                print()
                continue
        
        print(f"[{account_name}] - {cloud_type}")
        print("-" * 80)
        
        try:
            if cloud_type == 'huaweicloud':
                results = process_huawei_account(account)
            elif cloud_type == 'aliyun':
                results = process_aliyun_account(account)
            elif cloud_type == 'authing':
                results = process_authing_account(account)
            else:
                print(f"  不支持的云平台类型: {cloud_type}")
                results = []
            
            all_results.extend(results)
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
        # 生成 SecretGuard 监控格式文件
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("# SecretGuard 密钥监控清单\n")
            f.write(f"# 从云平台批量收集\n")
            f.write(f"# 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"# 格式: 密钥类型|密钥值|备注\n")
            f.write("#\n")
            f.write("# 支持的密钥类型:\n")
            f.write("#   huaweicloud_ak  - 华为云 AccessKey\n")
            f.write("#   aliyun_ak       - 阿里云 AccessKey\n")
            f.write("#   authing_app     - Authing 应用ID\n")
            f.write("#   cloud_ak        - 其他云平台 AccessKey\n")
            f.write("#\n\n")
            
            # 按云平台分组统计
            clouds = {}
            for result in all_results:
                cloud = result['cloud']
                if cloud not in clouds:
                    clouds[cloud] = []
                clouds[cloud].append(result)
            
            # 写入统计信息作为注释
            f.write(f"# 统计信息:\n")
            f.write(f"# 总数量: {len(all_results)}\n")
            for cloud, results in clouds.items():
                f.write(f"#   {cloud}: {len(results)} 个\n")
            f.write("#\n\n")
            
            # 按云平台分组写入
            for cloud, results in clouds.items():
                f.write(f"# === {cloud} ===\n")
                for result in results:
                    account = result['account']
                    
                    # 确定密钥类型
                    if '华为云' in account or cloud == '华为云':
                        secret_type = 'huaweicloud_ak'
                    elif '阿里云' in account or cloud == '阿里云':
                        secret_type = 'aliyun_ak'
                    elif 'Authing' in account or cloud == 'Authing':
                        secret_type = 'authing_app'
                    else:
                        secret_type = 'cloud_ak'
                    
                    # Authing使用不同的字段
                    if cloud == 'Authing':
                        secret_value = result['app_id']
                        note = f"{account} - {result['app_name']}"
                    else:
                        secret_value = result['ak']
                        note = f"{account} - {result['username']}"
                    
                    # 写入监控格式：密钥类型|密钥值|备注
                    f.write(f"{secret_type}|{secret_value}|{note}\n")
                f.write("\n")
        
        print(f"✓ 结果已保存: {output_file}")
        print(f"✓ 共找到 {len(all_results)} 个AccessKey")
        for cloud, results in clouds.items():
            print(f"  - {cloud}: {len(results)} 个")
        print()
        print(f"💡 提示:")
        print(f"   可直接用于 SecretGuard 监控:")
        print(f"   cp {output_file} ../secrets_to_monitor.txt")
    else:
        print("未找到任何AccessKey")


if __name__ == '__main__':
    main()

