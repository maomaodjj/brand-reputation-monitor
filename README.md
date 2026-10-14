# 品牌声誉监控技能 (brand-reputation-monitor)

> **当前版本 v2.2**（2026-10-14 更新）：仓库重构为分层结构，新增一键安装脚本 `install.sh`，主程序更新至 v2.2（含 HTML 双报告、系统代理直连修复）。

监控品牌在搜索引擎中的负面信息，适用于品牌公关、舆情监控、危机管理场景。

**双形态交付**：既是 Claude Code 技能（对话式操作），也是独立的命令行监控脚本（可定时自动运行）。

## 从旧版升级（2026-03 平铺版）

旧版把 SKILL.md 和脚本平铺在仓库根目录。新版改为 `skill/` + `monitor/` 分层结构，并新增一键安装。升级只需重新安装：

```bash
git clone https://github.com/maomaodjj/brand-reputation-monitor.git
cd brand-reputation-monitor
bash install.sh          # 自动覆盖升级两处安装位置
./manage.sh install      # (如已装过定时任务) 重装一次使新配置生效
```

`install.sh` 会自动覆盖 `~/brand-monitor-scripts/` 和 `~/.claude/skills/brand-reputation-monitor/`，监控配置（关键词、词库）如手动改过，升级前建议先备份 `~/brand-monitor-scripts/brand_reputation_monitor.py`。

## 功能

| 监控维度 | 说明 |
|---|---|
| 百度搜索 | 搜索结果前 3 页负面信息扫描 |
| 百度下拉词 | suggestion 接口联想词监控（专项敏感词库） |
| 百度相关搜索 | 多策略提取（含 JS 动态内容） |
| 微信搜一搜 | 搜狗微信搜索前 2 页公众号文章 |

**负面词库**：61 个负面词（6 类：高风险/中风险/质疑/问题/服务/产品）+ 28 个下拉词/相关搜索专用敏感词（判断标准更严格）。

**报告输出**：同时生成 Markdown + HTML 双格式（极简清爽风、风险等级颜色标识、目录导航），保存到 `~/Desktop/品牌监控报告/监控报告-YYYYMMDD/`。

**风险等级**：高风险（负面 ≥5 条或含高风险词）/ 中风险（2-4 条）/ 低风险（1 条）/ 无风险。

## 仓库结构

```
├── README.md                          # 本文件
├── install.sh                         # 一键安装脚本（推荐）
├── skill/                             # Claude Code 技能部分
│   ├── SKILL.md                       # 技能定义（给 Claude 看的说明书）
│   └── evals/                         # 技能评估用例
└── monitor/                           # 监控系统部分
    ├── brand_reputation_monitor.py    # 主程序（监控+报告生成）
    ├── manage.sh                      # 定时任务管理工具
    ├── check_related_searches.py      # 相关搜索独立调试工具
    ├── com.brandmonitor.daily.plist   # 定时任务配置模板
    └── templates/                     # HTML 报告模板
```

## 环境要求

- macOS（定时任务依赖 LaunchAgents；Linux 下监控脚本可手动运行，定时需自行改用 cron）
- Python 3 + `requests` + `beautifulsoup4`（安装脚本会自动检查并安装）
- （可选）Claude Code，用于对话式使用技能

## 快速开始

```bash
# 1. 克隆仓库
git clone https://github.com/maomaodjj/brand-reputation-monitor.git
cd brand-reputation-monitor

# 2. 一键安装（监控系统 + Claude 技能 + 路径自动适配）
bash install.sh

# 3. 立即跑一次试试
cd ~/brand-monitor-scripts && ./manage.sh start

# 4. (可选) 安装定时任务：周一至周五 早上 10:00 自动监控
./manage.sh install
```

安装后**重启 Claude Code**，对话中说「检查一下品牌负面信息」「设置自动监控」即可触发技能。

## 手动安装（不用脚本）

```bash
# 监控系统
cp -R monitor/ ~/brand-monitor-scripts/
chmod +x ~/brand-monitor-scripts/manage.sh

# 修改定时任务配置里的两处绝对路径（换成你电脑的实际路径）：
#   1. python3 路径        → 终端执行 which python3 查看
#   2. /Users/你的用户名/   → 终端执行 echo $HOME 查看
vi ~/brand-monitor-scripts/com.brandmonitor.daily.plist

# Claude 技能
mkdir -p ~/.claude/skills/brand-reputation-monitor
cp -R skill/ ~/.claude/skills/brand-reputation-monitor/
```

## 日常使用

### 对话式（Claude Code）

| 你说 | Claude 会做 |
|---|---|
| 「检查一下品牌负面信息」 | 立即执行监控并汇报关键发现 |
| 「设置自动监控」 | 安装定时任务并确认 |
| 「查看监控状态」 | 检查定时任务运行状态 |
| 「停止自动监控」 | 卸载/禁用定时任务 |

### 命令行

```bash
cd ~/brand-monitor-scripts
./manage.sh start        # 立即执行一次监控
./manage.sh install      # 安装定时任务（周一至五 10:00）
./manage.sh status       # 查看定时任务状态
./manage.sh logs         # 查看最近运行日志
./manage.sh disable      # 暂停定时任务
./manage.sh enable       # 恢复定时任务
./manage.sh uninstall    # 卸载定时任务
```

## 自定义配置

编辑 `~/brand-monitor-scripts/brand_reputation_monitor.py`：

| 配置项 | 位置 | 说明 |
|---|---|---|
| `MONITORED_KEYWORDS` | 文件头部 | 监控的品牌关键词列表（子品牌/产品名也建议加进去） |
| `NEGATIVE_KEYWORDS` | 文件头部 | 负面词库（6 类，可按行业增删） |
| `SUGGESTION_NEGATIVE_KEYWORDS` | 文件头部 | 下拉词/相关搜索专用敏感词（建议保持比主词库更敏感） |
| `REPORT_DIR` | 文件头部 | 报告保存目录 |

修改后如已安装定时任务，重新执行 `./manage.sh uninstall && ./manage.sh install` 生效。

## 踩坑经验（重要）

以下是长期运行沉淀的实战经验，遇到问题先对照：

1. **报告生成了但数据全空** → 十有八九是系统代理问题。抓包工具（如 MonoProxy）会把 macOS 系统代理指向自己，转发一坏所有 Python 联网请求集体失败，且 `env` 里看不到。排查：`scutil --proxy` 看系统代理。脚本已内置 `NO_PROXY` 强制直连，一般不会遇到。
2. **早上过早运行会失败** → 网络未就绪导致 DNS 解析失败（9:00/9:30 都失败过），所以定时设在了 10:00。
3. **定时任务不跑** → 用 `./manage.sh status` 检查是否加载；macOS 定时任务用 LaunchAgents 不用 cron；改动 plist 后必须 `launchctl unload` + `load` 才生效。
4. **百度相关搜索抓不到** → 相关搜索是 JS 动态渲染内容，脚本内置多策略提取；单独调试可用 `check_related_searches.py`。

## 版本历史

- **v2.2** Markdown + HTML 双报告（模板化、风险颜色、目录导航）
- **v2.1** 新增百度下拉词 + 相关搜索专项监控（独立敏感词库）
- **v2.0** 新增下拉词监控、子品牌监控
- **v1.0** 百度搜索 + 微信搜一搜基础监控、61 词负面词库、LaunchAgents 定时
