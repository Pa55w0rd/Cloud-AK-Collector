# 云平台AccessKey批量收集工具

> Cloud AK Collector - 多云平台密钥批量收集

## 功能说明

该工具用于批量获取云平台账号下所有用户的AccessKey（AK）和SecretKey（SK）信息。

**支持的云平台：**
- 华为云（Huawei Cloud） - 获取用户AK
- 阿里云（Alibaba Cloud） - 获取用户AK
- Authing - 获取应用信息

**主要功能：**
- ✓ 支持多云平台统一管理
- ✓ 自动分页获取，确保数据完整
- ✓ 结果自动保存到文件（按时间戳命名）
- ✓ 只输出有AK/应用ID的信息
- ✓ 支持单独或统一获取
- ✓ 灵活的enabled开关，可控制是否扫描指定账号

## 使用步骤

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置账号信息

编辑 `config.yaml` 文件，填入你的云账号AK/SK：

```yaml
# 多云账号配置
accounts:
  # 华为云账号
  - name: "华为云-生成"
    cloud_type: "huaweicloud"
    enabled: true  # 是否启用此账号
    ak: "你的AK"
    sk: "你的SK"
    
  # 阿里云账号
  - name: "阿里云-生成"
    cloud_type: "aliyun"
    enabled: true
    ak: "你的AK"
    sk: "你的SK"
  
  # Authing账号（配置格式不同）
  - name: "Authing-生产"
    cloud_type: "authing"
    enabled: true
    user_pool_id: "你的用户池ID"
    secret: "你的密钥"
    host: "https://your-domain.authing.cn"
```

**注意事项：**
- 需要使用具有相应管理权限的凭证
- config.yaml文件包含敏感信息，请勿上传到代码仓库
- cloud_type 参数必须指定（huaweicloud、aliyun 或 authing）
- enabled 字段可选，默认为true，设置为false可暂时禁用该账号

### 3. 运行脚本

#### 方式一：统一获取所有云平台（推荐）

```bash
python get_all_cloud_ak.py
```

#### 方式二：单独获取华为云

```bash
python huaweicloud_get_user_ak.py
```

#### 方式三：单独获取阿里云

```bash
python aliyun_get_user_ak.py
```

#### 方式四：单独获取Authing应用信息

```bash
python authing_get_app_info.py
```

## 输出格式

### 控制台输出示例

```
================================================================================
多云用户AK信息汇总
================================================================================

[华为云-生产] - huaweicloud
--------------------------------------------------------------------------------
  正在获取用户列表...
    已获取 5 个用户
  正在获取用户AK信息...
    ✓ 华为云-生产 | GWHKFUSW9HXK7QG7CLJ7 | user1
    ✓ 华为云-生产 | QRSTUVWXYZ0123456789 | user2

[阿里云-生产] - aliyun
--------------------------------------------------------------------------------
  正在获取用户列表...
    已获取 3 个用户（总计: 3）
  正在获取用户AK信息...
    ✓ 阿里云-生产 | LTAI5tAbCdEfGhIjKlMn | test@example.com

================================================================================
扫描完成
================================================================================

✓ 结果已保存: output/all_cloud_ak_20251104_120000.txt
✓ 共找到 3 个AccessKey
  - 华为云: 2 个
  - 阿里云: 1 个

💡 提示:
   可直接用于 SecretGuard 监控:
   cp output/all_cloud_ak_20251104_120000.txt ../secrets_to_monitor.txt
```

### 文件输出格式

工具输出符合 **SecretGuard 密钥清单格式**，可直接用于监控。

文件名：`output/all_cloud_ak_YYYYMMDD_HHMMSS.txt`

内容格式：

```
# SecretGuard 密钥监控清单
# 从云平台批量收集
# 生成时间: 2025-11-04 12:00:00
# 格式: 密钥类型|密钥值|备注
#
# 支持的密钥类型:
#   huaweicloud_ak  - 华为云 AccessKey
#   aliyun_ak       - 阿里云 AccessKey
#   authing_app     - Authing 应用ID
#   cloud_ak        - 其他云平台 AccessKey
#

# 统计信息:
# 总数量: 4
#   华为云: 2 个
#   阿里云: 1 个
#   Authing: 1 个
#

# === 华为云 ===
huaweicloud_ak|GWHKFUSW9HXK7QG7CLJ7|华为云-生产 - user1
huaweicloud_ak|QRSTUVWXYZ0123456789|华为云-生产 - user2

# === 阿里云 ===
aliyun_ak|LTAI5tAbCdEfGhIjKlMn|阿里云-生产 - test@example.com

# === Authing ===
authing_app|62a1b2c3d4e5f6789012|Authing生产 - 应用名称
```

**使用方式**：

```bash
# 直接复制为 SecretGuard 监控清单
cp output/all_cloud_ak_20251104_120000.txt ../secrets_to_monitor.txt

# 或追加到现有清单
cat output/all_cloud_ak_20251104_120000.txt >> ../secrets_to_monitor.txt
```

## API参考

### 华为云

- [KeystoneListUsers - 查询用户列表](https://console.huaweicloud.com/apiexplorer/#/openapi/IAM/doc?version=v3&api=KeystoneListUsers)
- [ListPermanentAccessKeys - 查询永久访问密钥列表](https://console.huaweicloud.com/apiexplorer/#/openapi/IAM/doc?version=v3&api=ListPermanentAccessKeys)

### 阿里云

- [ListUserBasicInfos - 查询用户基本信息](https://api.aliyun.com/api/Ims/2019-08-15/ListUserBasicInfos?tab=DEMO&lang=PYTHON)
- [ListAccessKeys - 查询访问密钥列表](https://api.aliyun.com/api/Ims/2019-08-15/ListAccessKeys?tab=DEMO&lang=PYTHON)

## 权限要求

### 华为云

运行此脚本的账号需要以下权限：
- `iam:users:list` - 查询用户列表
- `iam:credentials:list` - 查询访问密钥列表

### 阿里云

运行此脚本的账号需要以下权限：
- `ram:ListUsers` - 查询用户列表
- `ram:ListAccessKeys` - 查询访问密钥列表

## 分页处理说明

脚本已实现完整的分页处理，确保数据不会遗漏：

### 华为云
- KeystoneListUsers API 通常一次性返回所有用户
- 如果用户数量超过限制，会自动分页获取

### 阿里云
- 使用 marker 机制进行分页
- 每页最多100条记录
- 自动循环获取直到所有数据获取完毕

## 安全建议

1. ⚠️ 妥善保管 `config.yaml` 文件，不要将其提交到版本控制系统
2. ⚠️ output/ 目录已在 .gitignore 中忽略，但仍需注意文件安全
3. 使用最小权限原则，仅授予必要的IAM权限
4. 定期轮换AK/SK
5. 使用完毕后及时删除或禁用不需要的AK
6. 建议在安全的环境中运行此工具

## 故障排查

### 错误：获取用户列表失败

- 检查AK/SK是否正确
- 确认账号具有相应的IAM查询权限
- 检查网络连接是否正常
- 确认 cloud_type 参数是否正确

### 警告：SDK未安装

如果看到以下警告：
```
警告：华为云SDK未安装，将跳过华为云账号
警告：阿里云SDK未安装，将跳过阿里云账号
```

请运行：
```bash
pip install -r requirements.txt
```

### 未找到任何用户

- 确认账号下确实存在IAM用户
- 检查是否有权限查看用户列表

## 注意事项

1. 该脚本仅获取永久AK，不包括临时AK
2. 华为云默认使用 `cn-north-4` 区域
3. 阿里云使用全局endpoint `ims.aliyuncs.com`
4. 只输出有AK的用户，没有AK的用户不会显示在结果中
5. 输出文件使用UTF-8编码

