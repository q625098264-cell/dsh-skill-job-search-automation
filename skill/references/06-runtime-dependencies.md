# 06 · 运行环境依赖、自检与安装引导

> 无人值守能否跑起来，取决于这套依赖是否齐备。首次安装后先跑 `scripts/runtime_check.py`，**全绿再进入阶段二**。

## 一、依赖清单

### 1. 技能（Skills / 插件）
| 类别 | 作用 | 缺失影响 |
|---|---|---|
| 本技能 `job-search-automation` | 主流程与脚本 | 无法运行 |
| 浏览器/CDP 控制类（如 `chrome-cdp-takeover`、`browser-skill`、`web-access`） | 页面读取、截图、接管 | 需退化为纯 CDP 脚本 |
| 自动化调度类（平台定时任务） | 15 分钟轮询 + 周复盘 | 需手动触发每轮 |
| 文档/表格处理类（docx、sheet） | 台账、周复盘报告 | 需改用 Markdown 台账 |

### 2. Python 包（推荐 Anaconda / Python 3.10+）
```bash
pip install websocket-client python-docx requests Pillow lxml beautifulsoup4
```
| 包 | 用途 |
|---|---|
| `websocket-client` | CDP WebSocket 通信（核心，必需） |
| `python-docx` | docx 台账与周复盘报告 |
| `requests` | HTTP 辅助 |
| `Pillow` / `lxml` / `beautifulsoup4` | 截图与页面解析（可选） |

> 非必需但常见：`pyautogui`、`playwright`、`selenium`——本方案走 CDP，不依赖它们。

### 3. 浏览器与通道
- Google Chrome（-desktop 版，需支持 `--remote-debugging-port`）
- 调试端口 `9222` 监听
- Windows 下用虚拟盘符 `R:` 映射 Chrome User Data 以保留登录态：
  ```bat
  subst R: "C:\Users\<用户名>\AppData\Local\Google\Chrome\User Data"
  ```
- 后台拉起：
  ```bash
  chrome --remote-debugging-port=9222 --user-data-dir=R:\ --no-first-run --no-default-browser-check "https://www.zhipin.com/web/geek/chat"
  ```

### 4. 代理设置（关键坑）
本机/系统代理可能把 `127.0.0.1:9222/json/*` 劫持成 404。所有 CDP 脚本必须：
```python
import os, urllib.request
for k in ['HTTP_PROXY','HTTPS_PROXY','http_proxy','https_proxy','ALL_PROXY','all_proxy']:
    os.environ.pop(k, None)
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
```
并把 `127.0.0.1` / `localhost` 加入 `NO_PROXY`。

## 二、环境自检脚本

运行：
```bash
python scripts/runtime_check.py --config config.json
```

检查项与判定：
| # | 检查 | 通过标准 |
|---|---|---|
| 1 | Python 版本 ≥3.10 | 是 |
| 2 | 必需 Python 包 | `websocket-client` / `python-docx` / `requests` 全部可 import |
| 3 | `config.json` 存在且必填项齐全 | 城市、分类底薪门槛、优先类目、工作时段、台账路径 |
| 4 | Chrome 安装 | 找到 chrome.exe |
| 5 | CDP 端口 9222 | `/json/version` 返回 200（绕过代理） |
| 6 | 登录态 | 聊天页会话数 > 0 且无「扫码登录/验证码登录」 |
| 7 | 代理劫持 | 裸 `urllib` 与绕过代理结果是否一致，不一致则告警 |
| 8 | 调度任务 | 若启用无人值守，检查定时任务是否存在且 ACTIVE |

任意一项失败 → 输出具体修复命令，**不进入阶段二**。

## 三、首次安装流程（对话式）

> ★ **开启桌面通知**：首次安装时提醒使用者前往系统设置开启桌面通知（应用右上角「开启桌面通知」提示），以便无人值守期间第一时间收到任务状态提醒：面试临近、需本人扫码/验证码、需拍板决策、周复盘报告、到点停止。

1. 使用者说「帮我找工作 / 安装这套求职自动化」
2. 进入 `references/00-intake.md`，**一次一问一答**收集全部参数
3. 生成 `config.json`（UTF-8 无 BOM）与 `策略库.md`，回读确认
4. 跑 `scripts/runtime_check.py`，逐项修复至全绿
5. 由使用者本人扫码登录目标平台
6. 确认工作时段与频率（默认 15 分钟、到点即停）
7. 创建定时调度任务（方式见 `05-unattended-runtime.md`）
8. 首轮试跑 1 轮，输出台账样本给使用者确认后，转入长期无人值守

## 四、常见安装坑

| 坑 | 现象 | 正解 |
|---|---|---|
| JSON 带 BOM | `SyntaxError: Unexpected token '\ufeff'` | 所有 `.json` 用 UTF-8 无 BOM 写入 |
| 代理劫持 CDP | 端口通但 `/json/*` 返回 404/502 | 清代理 + `ProxyHandler({})` 直连 |
| 后台 Chrome 随任务退出 | 端口忽然不通 | 用独立后台进程启动，不要挂在一次性命令下 |
| 登录态失效 | 被弹回登录页 | 本人扫码恢复，不自动登录 |
| frontmatter 冒号 | 技能被静默丢弃 | `description` 用双引号包住整段 |
