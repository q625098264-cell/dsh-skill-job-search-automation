# job-search-automation · 常规 Skill 版

> 通用化、脱敏的求职自动化 Skill。**不含任何真实候选人数据、公司黑名单、联系方式或薪资底线**；所有个人参数在首次安装时通过对话问答逐项收集并写入使用者自己的 `config.json`。

> 🔔 **开启桌面通知（首次必做）**：按应用右上角铃铛图标「**开启桌面通知**」提示，前往系统设置开启桌面通知，第一时间获取任务状态提醒——面试临近、需本人扫码/验证码、需本人拍板决策、周复盘报告、到点停止。不开通知容易错过面试或卡在验证页。详见 [图文教程 4.5 节](docs/index.html#s4b)。


## 适用对象

Claude / WorkBuddy 等支持 AgentSkill 目录结构的助手。

## 安装

```bash
git clone -b standard-skill https://github.com/q625098264-cell/dsh-skill-job-search-automation.git
cp -r dsh-skill-job-search-automation ~/.claude/skills/job-search-automation
```

（Windows：`%USERPROFILE%\.claude\skills\job-search-automation\`；若助手使用别的 skills 目录，复制到对应路径即可。）

## 快速开始

1. 新开会话说「**帮我找工作**」→ 进入**阶段一：对话问询建档**（一次一问一答，先问清**要开几个网站、每个网站怎么操作**，提醒首次多协助并同步写入策略库/知识库「站点操作手册」，再问城市、分类底薪门槛、优先类目、排除赛道、黑名单、工作时段、授权边界等）
2. 复制 `scripts/config.example.json` 为 `config.json`，按问答结果填写
3. `pip install websocket-client python-docx requests`，跑 `python scripts/runtime_check.py --config config.json` 至全绿
4. 本人扫码登录目标招聘平台，并**开启桌面通知**（前往系统设置开启，第一时间获取任务状态提醒：面试临近、需本人扫码/验证码、需拍板决策、周复盘报告）
5. 创建 15 分钟定时调度（模板见 `references/05-unattended-runtime.md`），进入**阶段二：长期无人值守**
6. 每轮运行数据由 `scripts/telemetry.py` 采集；每周复盘迭代策略

## 目录结构

```
SKILL.md                          主入口（铁律、两阶段模型、主流程、JD 三问）
references/
  00-intake.md                    首次安装问询清单与档案模板
  01-channels-and-ops.md          平台地图、CDP 操作、反爬止损
  02-screening-and-dd.md          硬性门槛、五维匹配、JD 三问、面试地理
  03-scripts-and-conversation.md  话术、谈薪、专业问题针对性回复
  04-deliverables.md              六份交付物、运行数据采集字段、周复盘闭环
  05-unattended-runtime.md        无人值守状态机、调度模板、异常止损
  06-runtime-dependencies.md      依赖清单、环境自检、安装引导
scripts/
  config.example.json             参数化配置模板
  runtime_check.py                环境自检（Python 包/配置/Chrome/CDP/登录态/代理）
  cdp.py                          CDP 控制器（绕代理直连）
  feed_scan.py                    参数化找岗扫描（职位页→搜索框→滚轮→JD→初筛）
  telemetry.py                    运行数据采集与汇总
docs/index.html                   HTML 图文使用教程
```

## 两阶段运行模型

| 阶段 | 目标 | 方式 |
|---|---|---|
| 阶段一 · 配置问询 | 问全个人参数、生成 `config.json` | 对话一问一答，不操作浏览器 |
| 阶段二 · 无人值守 | 查回复→处理卡片→补量投递→采集数据→回写台账 | 定时 15 分钟一轮，**到点即停** |

## 关键设计

- **个人参数零硬编码**：城市、分类薪资门槛、优先类目、黑名单、排除赛道全部从 `config.json` 读取
- **JD 匹配度核验**：待遇到位之外还判公司类型/经营类目/项目阶段（0-1 还是 1-10，不局限于直播间）
- **运行数据采集**：执行量/效果/健康度/决策四类字段逐轮落盘，可回查、可复盘
- **策略迭代铁律**：日常只运行、只记事实；新增策略只能由周复盘在 ≥2–3 条事实支撑后写入
- **防封号**：联系方式只走官方按钮，正文不写手机号/微信号；发送前双条件定位 + `.user-info-wrap` 核验

## 岗位实战调研与回答知识库

按简历 + 目标岗位联网检索文档/视频/评论/提问，整理成「岗位回答知识库」再作答，不泛泛而谈、不虚构。详见 `references/07-domain-research.md`。

## 图文教程

打开 `docs/index.html` 即可查看完整图文版教程（含配置流程图、单轮状态机图、排障表）。

## 许可

MIT
