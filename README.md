# Brand Reputation Monitor Skill for Claude Code

品牌声誉监控技能 - 自动监控品牌在搜索引擎中的负面信息

## 简介

这是一个为 Claude Code 创建的技能，用于自动监控品牌关键词在百度搜索和微信搜一搜中的负面信息。

## 功能特性

- ✅ **百度搜索监控** - 自动搜索并分析前3页结果
- ✅ **微信搜一搜监控** - 通过搜狗微信搜索分析公众号文章
- ✅ **智能负面识别** - 61个负面词汇库，6个风险类别
- ✅ **自动风险评估** - 高/中/低/无风险自动评级
- ✅ **定时自动监控** - 支持每天定时执行（默认早上9点）
- ✅ **结构化报告** - 生成详细的 Markdown 报告
- ✅ **一键管理** - 简单的命令行管理工具

## 适用场景

- 品牌公关监控
- 舆情预警
- 危机管理
- 竞品分析
- 市场调研

## 安装

### 1. 安装技能

将 `brand-reputation-monitor` 文件夹复制到你的 Claude 技能目录：

```bash
# macOS
cp -r brand-reputation-monitor ~/.claude/skills/

# Linux
cp -r brand-reputation-monitor ~/.claude/skills/
```

### 2. 安装监控系统

```bash
# 复制监控脚本到用户目录
cp -r scripts/* ~/brand-monitor-scripts/

# 进入目录
cd ~/brand-monitor-scripts

# 安装定时任务（每天早上9点执行）
./manage.sh install
```

### 3. 验证安装

```bash
cd ~/brand-monitor-scripts
./manage.sh status
```

## 使用方法

### 在 Claude Code 中使用

直接对 Claude 说：

- "监控盈米基金的负面信息"
- "检查品牌声誉"
- "查看监控状态"

### 命令行使用

```bash
cd ~/brand-monitor-scripts

# 立即执行监控
./manage.sh start

# 安装定时任务
./manage.sh install

# 查看状态
./manage.sh status

# 查看日志
./manage.sh logs

# 禁用任务
./manage.sh disable

# 启用任务
./manage.sh enable

# 卸载任务
./manage.sh uninstall
```

## 自定义配置

### 修改监控关键词

编辑 `~/brand-monitor-scripts/brand_reputation_monitor.py`：

```python
# 监控关键词
MONITORED_KEYWORDS = ["你的品牌1", "你的品牌2", "你的品牌3"]
```

### 修改监控时间

编辑 `~/brand-monitor-scripts/com.brandmonitor.daily.plist`：

```xml
<key>StartCalendarInterval</key>
<dict>
    <key>Hour</key>
    <integer>9</integer>      <!-- 修改小时 (0-23) -->
    <key>Minute</key>
    <integer>0</integer>      <!-- 修改分钟 (0-59) -->
</dict>
```

修改后重新安装：
```bash
./manage.sh uninstall
./manage.sh install
```

## 负面词汇库

系统包含 61 个负面关键词，分为 6 个类别：

### 类别说明

| 类别 | 风险等级 | 关键词示例 |
|------|----------|------------|
| 高风险 | 高 | 骗局、诈骗、传销、跑路、倒闭、破产 |
| 中风险 | 中 | 投诉、维权、曝光、违规、违法、监管 |
| 质疑类 | 低 | 靠谱吗、可信吗、怎么样、避坑 |
| 问题类 | 低 | 风险、警告、差评、后悔、被坑 |
| 服务问题 | 低 | 服务差、不退款、客服差、拖延 |
| 产品问题 | 低 | 亏损、暴跌、套牢、暴雷 |

## 报告说明

### 报告位置

```
~/Desktop/品牌监控报告/
└── 监控报告-YYYYMMDD/
    └── 品牌监控报告-YYYYMMDD.md
```

### 报告内容

1. **负面信息概览** - 各品牌的风险等级和负面信息数量
2. **百度搜索详细分析** - 负面搜索结果列表和相关搜索词
3. **微信搜一搜详细分析** - 负面文章列表和公众号信息
4. **总体风险评估** - 统计汇总和建议措施

### 风险等级

| 风险等级 | 判断标准 |
|---------|---------|
| 高风险 | 负面信息 ≥ 5 条或包含高风险词汇 |
| 中风险 | 负面信息 2-4 条 |
| 低风险 | 负面信息 1 条 |
| 无风险 | 未发现负面信息 |

## 依赖要求

- Python 3.x
- requests 库 (`pip3 install requests`)
- BeautifulSoup4 库 (`pip3 install beautifulsoup4`)
- macOS LaunchAgents（定时任务）

### 安装依赖

```bash
pip3 install requests beautifulsoup4
```

## 文件结构

```
brand-reputation-monitor/
├── SKILL.md                 # Claude 技能文件
├── README.md                # 本文档
├── evals/                   # 测试用例
│   └── evals.json
└── scripts/                 # 监控脚本
    ├── brand_reputation_monitor.py    # 主监控脚本
    ├── manage.sh                        # 管理工具
    └── com.brandmonitor.daily.plist    # 定时任务配置
```

## 故障排除

### 脚本执行失败

1. 检查网络连接
2. 查看错误日志：`cat ~/brand-monitor-scripts/monitor.error.log`
3. 手动测试：`cd ~/brand-monitor-scripts && python3 brand_reputation_monitor.py`

### 定时任务未运行

1. 检查任务状态：`./manage.sh status`
2. 查看日志：`./manage.sh logs`
3. 重新安装：`./manage.sh uninstall && ./manage.sh install`

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！

## 作者

Created by maomao with Claude Code

## 更新日志

### v1.0.0 (2026-03-14)
- ✅ 初始版本发布
- ✅ 支持百度搜索和微信搜一搜监控
- ✅ 61个负面词汇库
- ✅ 定时自动监控功能
- ✅ 自动报告生成
