#!/bin/bash
# 品牌声誉监控技能 - 一键安装脚本
# 用法: bash install.sh
# 作用: 1) 部署监控系统到 ~/brand-monitor-scripts/
#       2) 部署 Claude Code 技能到 ~/.claude/skills/brand-reputation-monitor/
#       3) 修正定时任务配置中的路径（自动适配当前电脑）

set -e

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MONITOR_DIR="$HOME/brand-monitor-scripts"
SKILL_DIR="$HOME/.claude/skills/brand-reputation-monitor"

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo "======================================"
echo "  品牌声誉监控技能 - 一键安装"
echo "======================================"
echo ""

# ---------- 0. 环境检查 ----------
echo "[0/4] 检查运行环境..."

PYTHON3_PATH="$(command -v python3 || true)"
if [ -z "$PYTHON3_PATH" ]; then
    echo -e "${RED}❌ 未找到 python3，请先安装 Python 3${NC}"
    echo "   macOS 推荐: brew install python3"
    exit 1
fi
echo "  ✓ python3: $PYTHON3_PATH"

# 检查 Python 依赖
if ! "$PYTHON3_PATH" -c "import requests, bs4" 2>/dev/null; then
    echo -e "${YELLOW}  ⚠ 缺少 Python 依赖 (requests / beautifulsoup4)${NC}"
    echo "  正在尝试安装..."
    "$PYTHON3_PATH" -m pip install --user requests beautifulsoup4 || {
        echo -e "${RED}❌ 自动安装失败，请手动执行:${NC}"
        echo "   $PYTHON3_PATH -m pip install --user requests beautifulsoup4"
        exit 1
    }
fi
echo "  ✓ Python 依赖完整 (requests + beautifulsoup4)"

OS_TYPE="$(uname -s)"
if [ "$OS_TYPE" != "Darwin" ]; then
    echo -e "${YELLOW}  ⚠ 当前系统不是 macOS，定时任务(LaunchAgents)功能不可用${NC}"
    echo "    监控脚本仍可手动运行"
fi
echo ""

# ---------- 1. 部署监控系统 ----------
echo "[1/4] 部署监控系统到 ~/brand-monitor-scripts/ ..."
mkdir -p "$MONITOR_DIR"
cp -R "$REPO_DIR/monitor/." "$MONITOR_DIR/"
chmod +x "$MONITOR_DIR/manage.sh" "$MONITOR_DIR/brand_reputation_monitor.py" 2>/dev/null || true

# 修正 plist 里的绝对路径（模板里是作者机器的路径，必须换成当前电脑的）
PLIST_FILE="$MONITOR_DIR/com.brandmonitor.daily.plist"
sed -i '' "s|/Library/Frameworks/Python.framework/Versions/[0-9.]*/bin/python3|$PYTHON3_PATH|g" "$PLIST_FILE"
sed -i '' "s|/Users/[^/]*/|$HOME/|g" "$PLIST_FILE"
echo -e "  ${GREEN}✓ 监控脚本已部署，定时任务路径已适配当前电脑${NC}"
echo ""

# ---------- 2. 部署 Claude Code 技能 ----------
echo "[2/4] 部署 Claude Code 技能到 ~/.claude/skills/ ..."
if [ -d "$HOME/.claude/skills" ] || [ -d "$HOME/.claude" ]; then
    mkdir -p "$SKILL_DIR"
    cp -R "$REPO_DIR/skill/." "$SKILL_DIR/"
    echo -e "  ${GREEN}✓ 技能已部署 (重启 Claude Code 后生效)${NC}"
else
    echo -e "  ${YELLOW}⚠ 未检测到 ~/.claude 目录，已跳过技能部署${NC}"
    echo "    (安装 Claude Code 后重新运行本脚本，或手动复制 skill/ 目录)"
fi
echo ""

# ---------- 3. 试运行验证 ----------
echo "[3/4] 验证监控系统可运行..."
cd "$MONITOR_DIR"
if "$PYTHON3_PATH" -c "
import sys; sys.path.insert(0, '.')
import brand_reputation_monitor
print('  keywords:', ', '.join(brand_reputation_monitor.MONITORED_KEYWORDS))
"; then
    echo -e "  ${GREEN}✓ 脚本加载正常${NC}"
else
    echo -e "${RED}❌ 脚本加载失败，请检查上方报错信息${NC}"
    exit 1
fi
echo ""

# ---------- 4. 完成提示 ----------
echo "[4/4] 安装完成！"
echo ""
echo "后续可选操作:"
echo "  1. 修改监控关键词: 编辑 $MONITOR_DIR/brand_reputation_monitor.py 里的 MONITORED_KEYWORDS"
echo "  2. 立即跑一次监控: cd ~/brand-monitor-scripts && ./manage.sh start"
echo "  3. 安装工作日定时任务(周一至五 10:00): ./manage.sh install"
echo ""
echo "在 Claude Code 中使用: 对话里说 \"检查一下品牌负面信息\" 即可触发技能"
