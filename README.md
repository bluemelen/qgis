# AI Copilot 截图问答 / Screenshot Q&A (QGIS plugin)

一个轻量的 QGIS 插件（支持**中文 / English** 界面）：点击工具栏按钮后鼠标变成十字光标，拖出一个矩形框选屏幕区域；随后弹出对话框，上方显示刚截取的图片，下方输入问题并点“发送”，插件会把**截图 + 问题**发送给 AI Copilot 已经绑定好的大模型（DeepSeek / OpenAI / Gemini / Claude / 本地 Ollama），并流式显示回答。

A lightweight QGIS plugin with a **Chinese / English** UI: click the toolbar button, drag a rectangle over any part of the screen, then ask a question about the captured image. The screenshot and question are sent to the model already configured in AI Copilot, and the answer streams into the dialog.

对话框默认约 960×820，可自由拖拽缩放，中间的分隔条也能上下调整截图与回答区域的高度。

![中文界面](docs/screenshot.png)

![English UI](docs/screenshot_en.png)

## 功能

- 一键框选屏幕任意区域（不只是 QGIS 地图窗口），Esc 或右键取消。
- 对话框顶部预览截图，底部是指令输入框和“发送”按钮，Ctrl+Enter 快捷发送。
- 回答以 Markdown 流式渲染，支持代码块、列表、表格。
- 支持多轮追问：截图会随每一轮问题重新发送，之前的问答作为上下文。
- 默认直接读取 [AI Copilot](https://plugins.qgis.org/plugins/qgis_ai_copilot/) 插件里已经配置好的服务商、模型和 API Key，不用重复填写。
- DeepSeek 的 `deepseek-chat` / `deepseek-reasoner` 不支持图片输入，插件会自动改用 `deepseek-flash` 读图（可在设置里关闭）。
- 纯 Qt/PyQGIS 实现，没有额外 pip 依赖。
- 界面支持**跟随系统 / 简体中文 / English**，在“设置 → 界面语言”里即时切换；系统提示词和 API 错误提示也会一起切换。

## 安装

1. 先安装并配置好 **AI Copilot** 插件（QGIS 菜单：插件 → 管理并安装插件 → 搜索 “AI Copilot”），在它的面板 Settings 里选好服务商、模型并填入 API Key。
   - 如果不想用 AI Copilot，也可以跳过，在本插件设置里单独配置。
2. 下载本仓库的 `dist/qgis_copilot_vision-1.1.0.zip`。
3. QGIS 菜单：**插件 → 管理并安装插件 → 从 ZIP 安装**，选择该 zip，启用“AI Copilot 截图问答 (Screenshot Q&A)”。
4. 工具栏出现蓝色框选图标，点击即可使用；也可以从 **插件 → AI Copilot → 截图问答（AI Copilot）** 菜单打开。

要求 QGIS 3.28 及以上（在 QGIS 3.44 LTR / Windows 上测试）。

## 使用

1. 点击工具栏的“截图问答（AI Copilot）”按钮。
2. 鼠标变成十字光标，按住左键拖出要提问的区域，松开。
3. 弹出对话框：
   - 上方是截图预览；
   - 中间是回答区；
   - 下方输入问题，点“发送”或按 Ctrl+Enter。
4. 可以点“重新截图”换一块区域，点“设置”调整 AI 配置；拖动窗口边缘或中间分隔条可调整大小。

示例问题：

- “这个报错是什么意思？怎么解决？”
- “把图中左侧图层树里的图层名读出来。”
- “这张地图用的是哪个坐标系？比例尺是多少？”
- “根据截图里的属性表，帮我写一段 PyQGIS 统计代码。”

## 界面语言 / Language

打开对话框右上角 **设置 / Settings**，在“界面语言 / Interface language”中选择：

| 选项 | 行为 |
| --- | --- |
| 跟随系统 / Follow system | 根据 QGIS/系统区域设置自动选择中文或英文（默认） |
| 简体中文 | 强制中文界面、中文系统提示词 |
| English | Force English UI and English system prompt |

![语言设置 / Language settings](docs/screenshot_settings.png)

语言保存在 QGIS 设置 `ai_copilot_vision/language`。点击“保存”后立即生效：工具栏按钮、截图遮罩提示、对话框、设置窗口、错误信息都会切换，不需要重启 QGIS。回答所用语言仍由你的提问语言决定。

## AI 配置

### 方式一：复用 AI Copilot（推荐，默认）

插件直接读取 AI Copilot 写在 QGIS 设置里的键：

| 键 | 含义 |
| --- | --- |
| `ai_copilot/last_provider` | 当前服务商 |
| `ai_copilot/{provider}_last_model` | 该服务商的模型 |
| `ai_copilot/{provider}_api_key` | 该服务商的 API Key |

只要 AI Copilot 面板里能正常对话，本插件就能直接用。AI Copilot 里换了服务商或模型，本插件下次发送时自动生效。

### 方式二：本插件单独配置

打开对话框右上角“设置”，取消“使用 AI Copilot 的配置”，然后填写：

- 服务商：DeepSeek / OpenAI / Google Gemini / Claude / Ollama
- 模型：如 `deepseek-flash`、`gpt-4o`、`gemini-2.5-flash`、`claude-sonnet-4-5`
- API Key
- 接口地址（可选）：DeepSeek/OpenAI 可填中转地址；Ollama 默认 `http://localhost:11434`
- 是否自动把 DeepSeek 聊天模型换成 `deepseek-flash`

> Gemini 和 Claude 使用官方固定接口；如需中转，请选 OpenAI 兼容服务商并填接口地址。

### 各家模型能否读图

| 服务商 | 推荐模型 | 说明 |
| --- | --- | --- |
| DeepSeek | `deepseek-flash` | 支持图片输入；聊天/推理模型不支持图片，插件会自动切换 |
| OpenAI | `gpt-4o`、`gpt-4.1` 等 | 需要支持视觉的模型 |
| Google Gemini | `gemini-2.5-flash` | 原生支持图片 |
| Claude | `claude-sonnet-4-5` | 原生支持图片 |
| Ollama | `llava`、`qwen2.5-vl` 等 | 必须是本地已拉取的视觉模型 |

DeepSeek API Key 在 <https://platform.deepseek.com> 申请。

## 隐私与安全

- 截图和问题会发送到你所选服务商的 API；请勿框选包含密码、身份证号等敏感信息的区域。
- API Key 保存在 QGIS 设置中（与 AI Copilot 相同，明文存储于当前用户配置），不会上传到除服务商之外的任何地方。
- 插件不包含遥测、统计或自动更新逻辑。
- 发送前不会把截图写入磁盘；截图只在内存中处理。

## 常见问题

**提示“没有读到可用的 AI 配置”**
先在 AI Copilot 的 Settings 里填 API Key；或在本插件“设置”里取消复用并单独配置。

**HTTP 401 / API Key 无效**
Key 填错、过期或复制时带了空格。重新粘贴，确认服务商和 Key 对应。

**HTTP 400，提示不支持图片**
当前模型是纯文本模型。DeepSeek 请用 `deepseek-flash`（插件默认自动切换）；OpenAI 换 `gpt-4o`；Ollama 换视觉模型。

**HTTP 413 / 截图太大**
框选小一点，或降低屏幕缩放；插件会把长边压到 1800 px、PNG 控制在 3 MB 内。

**请求超时 / 无法连接**
检查网络和 QGIS 代理设置（设置 → 选项 → 网络）。Ollama 需要本地服务已启动并且模型已拉取。

**回答是空的**
服务商可能返回了非流式响应或被安全策略拦截；换模型重试，或查看状态栏错误信息。

## 开发与测试

项目结构：

```
qgis_copilot_vision/
  qgis_copilot_vision/   插件包（安装到 QGIS 的就是这个文件夹）
    __init__.py           classFactory
    plugin.py             工具栏按钮、截图流程、对话框生命周期
    capture.py            全屏遮罩 + 框选 + 高 DPI 裁剪
    dialog.py             截图预览、指令框、流式回答、可缩放布局
    settings.py           设置对话框
    config.py             读取 AI Copilot 配置 / 本插件配置
    vision.py             各家视觉请求构造、SSE/NDJSON 解析、网络客户端
    prompts.py            系统提示词与 QGIS 项目上下文
    i18n.py               中英文字符串表、语言解析与切换
    metadata.txt
    icon.png
  tests/test_offline.py   离线测试（本地假服务器，不需要真实 Key）
  tools/                  图标、截图、打包、联调脚本
  docs/screenshot.png     中文界面截图
  docs/screenshot_en.png  英文界面截图
```

运行测试（Windows，OSGeo4W 自带 Python）：

```bat
cd /d D:\ds\qgis_copilot_vision
C:\OSGeo4W\bin\python-qgis-ltr.bat tests\test_offline.py
```

打包：

```bat
cd /d D:\ds\qgis_copilot_vision
C:\OSGeo4W\bin\python-qgis-ltr.bat tools\package.py
```

## 版本

- **1.1.0**：新增中文/English 界面语言选择（跟随系统 / 中文 / English），系统提示词与错误提示同步切换；补充英文截图与文档。
- 1.0.0：首个版本，框选截图 → 提问 → 流式回答。

离线测试共 **68 项**（本地假服务器覆盖 DeepSeek/OpenAI/Gemini/Claude/Ollama 请求构造、流式与非流式解析、配置读取、语言切换、对话框和插件生命周期）。

## 许可

MIT
