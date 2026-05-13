# html_netai

AI 驱动的 HTML 网站生成工具。一句话生成完整可用的网页。

## 安装

pip install html_netai

## 快速开始

### 1. 配置 API

htmlnet set api https://api.openai.com/v1/chat/completions
htmlnet set key sk-xxxxx
htmlnet set model gpt-3.5-turbo

### 2. 生成网页

htmlnet "生成一个暗黑风格的个人博客首页"

### 3. Windows 用户设置输出格式

htmlnet set format html

## 命令列表

| 命令 | 说明 |
|:---|:---|
| htmlnet "需求" | 生成 HTML |
| htmlnet -i | 交互模式 |
| htmlnet show | 查看配置 |
| htmlnet set | 修改配置 |
| htmlnet path | 路径管理 |
| htmlnet prompt | 提示词管理 |
| htmlnet install change | 修改安装目录 |

## 提示词

| 名称 | 说明 |
|:---|:---|
| default | 专业前端工程师（默认） |
| safe | 极简严格版 |
| minimal | 最简兼容版 |

切换提示词：
htmlnet prompt use safe

添加自定义提示词：
htmlnet prompt add my_style

## 依赖

- shiroko_netai
- text_discoloration（可选，美化终端输出）

## 许可证

MIT