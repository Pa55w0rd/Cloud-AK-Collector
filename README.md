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
  - name: "华为云-xiaohei"
    cloud_type: "huaweicloud"
    enabled: true  # 是否启用此账号
    ak: "你的AK"
    sk: "你的SK"
    
  # 阿里云账号
  - name: "阿里云-test"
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

[华为云-xiaohei] - huaweicloud
--------------------------------------------------------------------------------
  正在获取用户列表...
    已获取 5 个用户
  正在获取用户AK信息...
    ✓ 华为云-xiaohei | GWHKFUSW9HXK7QG7CLJ7 | user1
    ✓ 华为云-xiaohei | QRSTUVWXYZ0123456789 | user2

[阿里云-test] - aliyun
--------------------------------------------------------------------------------
  正在获取用户列表...
    已获取 3 个用户（总计: 3）
  正在获取用户AK信息...
    ✓ 阿里云-test | LTAI5tAbCdEfGhIjKlMn | test@example.com

================================================================================
扫描完成
================================================================================

✓ 结果已保存到文件: output/all_cloud_ak_20251104_120000.txt
✓ 共找到 3 个AccessKey
  - 华为云: 2 个
  - 阿里云: 1 个
```

### 文件输出示例

结果会自动保存到 `output/` 目录下，文件名包含时间戳：

```
output/all_cloud_ak_20251104_120000.txt
```

文件内容格式：

```
================================================================================
多云用户AK信息汇总
生成时间：2025-11-04 12:00:00
================================================================================

华为云:
--------------------------------------------------------------------------------
华为云-xiaohei | GWHKFUSW9HXK7QG7CLJ7 | user1
华为云-xiaohei | QRSTUVWXYZ0123456789 | user2

阿里云:
--------------------------------------------------------------------------------
阿里云-test | LTAI5tAbCdEfGhIjKlMn | test@example.com

================================================================================
共找到 3 个AccessKey
  华为云: 2 个
  阿里云: 1 个
================================================================================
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

