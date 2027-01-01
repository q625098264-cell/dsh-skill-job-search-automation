# dsh-skill-job-search-automation

A **DeepSeek Harness (DSH) bundle** that ships the upgraded `job-search-automation` agent skill **v1.1.0**:
首次安装对话问询建档 → 简历优化 → 岗位筛选与 JD 匹配度核验 → 公司尽调 → 打招呼 → 对话推进 → 约面试 → 运行数据采集 → 周复盘策略自迭代。

装好后新开一个会话，说「帮我找工作」，技能就会出现在可用清单里；首次使用会**一问一答**问全「要开几个网站、每站怎么操作」及你的个人参数，提醒你首次多协助并把站点操作**同步记进策略库/知识库**，之后按手册无人值守自运行；不会写死任何人数据。

**岗位实战调研**：按简历 + 目标岗位联网检索文档/视频/评论/提问，整理成「岗位回答知识库」后再组织专业问题回答，不泛泛而谈、不虚构。

> 本仓库有两个分支：
> - `main`：**DSH 版**（本文件，Cordis 插件包）
> - `standard-skill`：**常规 Skill 版**（标准 AgentSkill 目录，适用于 Claude / WorkBuddy 等）

> 🔔 **开启桌面通知（首次必做）**：按应用右上角铃铛图标「**开启桌面通知**」提示，前往系统设置开启桌面通知，第一时间获取任务状态提醒——面试临近、需本人扫码/验证码、需本人拍板决策、周复盘报告、到点停止。不开通知容易错过面试或卡在验证页。详见 [图文教程 4.5 节](docs/index.html#s4b)。


## 安装（三种方式，任选）

### ① npm / 任意 registry（推荐）

```bash
dsh plugin --profile <profile> install dsh-skill-job-search-automation
```

或在 Plugins 面板 → **Add plugin** → 填入包名。

### ② 本地 tarball

```bash
npm pack
dsh plugin --profile <profile> install ./dsh-skill-job-search-automation-1.1.0.tgz
```

### ③ 纯文件方式（不用插件系统）

把 `skill/` 目录复制到 `~/.dsh/skills/job-search-automation/`（Windows：`%USERPROFILE%\.dsh\skills\`）。DSH 会自动发现，无需重启。

## v1.1.0 升级要点

| 模块 | 内容 |
|---|---|
| 两阶段运行 | 阶段一对话问询建档（一次一问一答）→ 阶段二长期无人值守（15 分钟一轮、到点即停） |
| `skill/references/00-intake.md` | 23 项必问清单、候选人档案模板、卖点卡口径 |
| `skill/references/02-screening-and-dd.md` | 硬性门槛、五维匹配、**JD 三问匹配度核验**（公司类型/经营类目/项目阶段 0-1 还是 1-10，不局限直播间）、面试地理规划 |
| `skill/references/04-deliverables.md` | 六份交付物、**运行数据采集字段**（执行量/效果/健康度/决策）、周复盘闭环 |
| `skill/references/05-unattended-runtime.md` | 单轮状态机、15 分钟调度模板、异常止损 |
| `skill/references/06-runtime-dependencies.md` | 环境自检、Python 包、Chrome CDP、已装 skills、安装引导 |
| `skill/scripts/` | 脱敏参数化 CDP 脚本：`cdp.py`、`feed_scan.py`、`runtime_check.py`、`telemetry.py`、`config.example.json` |
| `skill/references/07-domain-research.md` | **按简历+目标岗位联网调研**（文档/视频/评论/提问）与回答知识库 |
| `docs/index.html` | **HTML 图文使用教程**（配置流程图、单轮状态机图、排障表） |

## 开启桌面通知（首次必做）

进入无人值守前请按应用右上角「**开启桌面通知**」提示，前往系统设置开启：任务状态（面试提醒、需本人扫码/验证码、需拍板决策、周复盘报告、到点停止）可第一时间推送，避免错过面试或卡在验证页。

## 六条铁律（摘自 SKILL.md）

1. **联系方式只走平台按钮** —— 聊天文字里绝不写手机号/微信号/邮箱/二维码/外链
2. **先聊后判** —— 问过、对方明确答了才婉拒；命中预设硬性门槛可在初筛直接跳过
3. **不群发模板** —— 每条按 JD 重写 2–3 处
4. **不虚构** —— 学历/任职时间/业绩一律按事实，无法核实的标「待核实」
5. **不抢用户的鼠标** —— 前台锁时只做后台读取与起草；本人实时操作会话不介入
6. **不越权** —— 薪资/城市底线、要不要入职、婉拒还是接受，必须回问本人

★**策略迭代铁律**：日常执行只运行、只记事实；新增/修改策略只能由周复盘在 ≥2–3 条独立事实支撑后写入，或使用者本人明确指令直接落地。

## 技术实现

一个 **bundled skill provider**：`index.js` 在 `ctx.skills` 上注册一个 provider，技能正文与 `references/`、`scripts/`、`docs/` 一起打进包里（`skill/`），不依赖用户本地技能目录。

```js
export const inject = ['skills']
export function apply(ctx) {
  ctx.skills.registerProvider(() => provider)
}
```

`cordis.patch.yml` 只插入一行：

```yaml
- insert:
    - id: job-search-automation-skill
      name: 'dsh-skill-job-search-automation'
```

## 打包与使用前必看

| 坑 | 现象 | 正解 |
|---|---|---|
| **JSON 带 BOM** | 安装报 `SyntaxError: Unexpected token '\ufeff'` | 所有 `.json` 必须 UTF-8 无 BOM |
| **符号链接目录** | `cannot resolve profile bundle ...` | 用 tarball 或 npm 包安装 |
| **frontmatter 冒号** | 技能被静默丢弃 | `description` 等字段用双引号包住 |
| **exports 缺 package.json** | 解析器读不到清单 | `exports` 加 `"./package.json": "./package.json"` |
| **本地代理劫持 CDP** | 端口通但 `/json/*` 返回 404 | 清代理 + `ProxyHandler({})` 直连，脚本已内置 |
| **到点还空刷** | 夜间 HR 不回仍持续触发 | RRULE 限 `BYHOUR=8..20` + 每轮开头 date 门禁 |

## 已知限制

- 平台界面会变，`01-channels-and-ops.md` 的按钮位置与 URL 需按实际版本校准
- 外部尽调（社保/官司/口碑）依赖联网检索；不可用时如实说明未做
- 风控触发必须停下交给人处理，不靠加重试解决
- 本包**不含任何真实候选人数据、公司黑名单、联系方式或薪资底线**

## 许可

MIT
