# 品牌声誉监控系统

自动监控品牌在百度搜索和微信搜一搜中的负面信息，支持定时自动执行。

## 📁 文件结构

```
~/brand-monitor-scripts/
├── brand_reputation_monitor.py    # 主监控脚本
├── manage.sh                       # 管理脚本
├── com.brandmonitor.daily.plist    # 定时任务配置
├── README.md                       # 本文档
├── monitor.log                     # 运行日志
└── monitor.error.log               # 错误日志

~/Desktop/品牌监控报告/
└── 监控报告-YYYYMMDD/
    └── 品牌监控报告-YYYYMMDD.md    # 监控报告
```

## 🚀 快速开始

### 1. 手动运行监控

```bash
cd ~/brand-monitor-scripts
./manage.sh start
```

### 2. 安装定时任务（每天早上9点自动运行）

```bash
cd ~/brand-monitor-scripts
./manage.sh install
```

### 3. 查看定时任务状态

```bash
cd ~/brand-monitor-scripts
./manage.sh status
```

## 📋 管理命令

| 命令 | 说明 |
|------|------|
| `./manage.sh install` | 安装定时任务 |
| `./manage.sh uninstall` | 卸载定时任务 |
| `./manage.sh start` | 立即启动一次监控 |
| `./manage.sh status` | 查看定时任务状态 |
| `./manage.sh logs` | 查看运行日志 |
| `./manage.sh enable` | 启用定时任务 |
| `./manage.sh disable` | 禁用定时任务 |
| `./manage.sh help` | 显示帮助信息 |

## ⚙️ 自定义配置

编辑 `brand_reputation_monitor.py` 中的配置：

```python
# 监控关键词
MONITORED_KEYWORDS = ["盈米基金", "盈米", "且慢"]

# 报告保存目录
REPORT_DIR = os.path.expanduser("~/Desktop/品牌监控报告")
```

### 修改定时时间

编辑 `manage.sh` 中的 `StartCalendarInterval` 部分：

```xml
<key>StartCalendarInterval</key>
<dict>
    <key>Hour</key>
    <integer>9</integer>      <!-- 修改小时 -->
    <key>Minute</key>
    <integer>0</integer>      <!-- 修改分钟 -->
</dict>
```

修改后需要重新安装：
```bash
./manage.sh uninstall
./manage.sh install
```

## 📊 监控内容

### 百度搜索
- 搜索结果标题和摘要
- 相关搜索词
- 前3页（约30条）结果

### 微信搜一搜
- 公众号文章标题和摘要
- 前2页（约20条）结果

### 负面词汇分类

| 类别 | 风险等级 | 关键词示例 |
|------|----------|------------|
| 高风险 | 高 | 骗局、诈骗、传销、跑路、倒闭 |
| 中风险 | 中 | 投诉、维权、曝光、违规、违法 |
| 质疑类 | 低 | 靠谱吗、可信吗、怎么样、避坑 |
| 问题类 | 低 | 风险、警告、差评、后悔、被坑 |

## 📈 报告说明

监控报告包含以下内容：

1. **负面信息概览** - 各品牌的风险等级和负面信息数量
2. **百度搜索详细分析** - 负面搜索结果和相关搜索词
3. **微信搜一搜详细分析** - 负面文章列表
4. **总体风险评估** - 统计汇总和建议措施

## 🔍 查看报告

报告保存在 `~/Desktop/品牌监控报告/监控报告-YYYYMMDD/` 目录下。

每次运行后会自动打开报告目录。

## 🛠️ 故障排除

### 定时任务未运行

1. 检查任务状态：
   ```bash
   ./manage.sh status
   ```

2. 查看日志：
   ```bash
   ./manage.sh logs
   ```

3. 检查错误日志：
   ```bash
   cat ~/brand-monitor-scripts/monitor.error.log
   ```

### 手动测试

如果定时任务有问题，可以手动运行测试：

```bash
cd ~/brand-monitor-scripts
python3 brand_reputation_monitor.py
```

## 📝 注意事项

1. **网络要求**：需要能够访问百度和搜狗微信搜索
2. **报告保留**：建议定期清理旧报告
3. **关键词维护**：定期更新监控关键词列表
4. **负面词库**：根据实际情况调整负面词汇库

## 🔄 更新日志

### 2026-03-14
- ✅ 添加微信搜一搜监控
- ✅ 支持定时任务（每天早上9点）
- ✅ 完善负面词汇库
- ✅ 生成结构化报告

## 💡 使用建议

1. **首次使用**：先手动运行几次，确认监控结果符合预期
2. **定期检查**：建议每周查看一次监控报告
3. **关键词调整**：根据品牌活动及时调整监控关键词
4. **紧急响应**：如发现高风险负面信息，及时启动应急预案

## 📞 支持

如有问题或建议，请联系系统管理员。
