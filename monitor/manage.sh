#!/bin/bash
# 品牌监控系统管理脚本

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLIST_FILE="$SCRIPT_DIR/com.brandmonitor.daily.plist"
LAUNCH_AGENT_DIR="$HOME/Library/LaunchAgents"
LAUNCH_AGENT_PLIST="$LAUNCH_AGENT_DIR/com.brandmonitor.daily.plist"

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 显示帮助
show_help() {
    echo "品牌声誉监控系统管理脚本"
    echo ""
    echo "用法: ./manage.sh [命令]"
    echo ""
    echo "命令:"
    echo "  install    安装定时任务（周一至周五早上10点执行）"
    echo "  uninstall  卸载定时任务"
    echo "  start      立即启动一次监控"
    echo "  status     查看定时任务状态"
    echo "  logs       查看运行日志"
    echo "  enable     启用定时任务"
    echo "  disable    禁用定时任务"
    echo "  help       显示此帮助信息"
    echo ""
}

# 检查是否已安装
check_installed() {
    if [ -f "$LAUNCH_AGENT_PLIST" ]; then
        return 0
    else
        return 1
    fi
}

# 安装定时任务
install_task() {
    echo "📦 正在安装定时任务..."

    # 创建 LaunchAgents 目录
    mkdir -p "$LAUNCH_AGENT_DIR"

    # 复制 plist 文件
    cp "$PLIST_FILE" "$LAUNCH_AGENT_PLIST"

    # 加载到 launchd
    launchctl load "$LAUNCH_AGENT_PLIST" 2>/dev/null

    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✅ 定时任务安装成功！${NC}"
        echo ""
        echo "定时任务将在每周一至周五早上 10:00 自动运行"
        echo "报告将保存到: ~/Desktop/品牌监控报告/"
        echo ""
        echo "使用 './manage.sh status' 查看状态"
        echo "使用 './manage.sh logs' 查看日志"
    else
        echo -e "${RED}❌ 安装失败${NC}"
        exit 1
    fi
}

# 卸载定时任务
uninstall_task() {
    if ! check_installed; then
        echo -e "${YELLOW}⚠️  定时任务未安装${NC}"
        exit 0
    fi

    echo "🗑️  正在卸载定时任务..."

    # 卸载
    launchctl unload "$LAUNCH_AGENT_PLIST" 2>/dev/null

    # 删除文件
    rm -f "$LAUNCH_AGENT_PLIST"

    echo -e "${GREEN}✅ 定时任务已卸载${NC}"
}

# 立即启动监控
run_now() {
    echo "🚀 正在启动监控..."
    echo ""

    cd "$SCRIPT_DIR"
    python3 brand_reputation_monitor.py
}

# 查看状态
show_status() {
    echo "📊 定时任务状态"
    echo ""

    if check_installed; then
        echo -e "${GREEN}✓ 定时任务已安装${NC}"

        # 检查是否正在运行
        if launchctl list | grep -q "com.brandmonitor.daily"; then
            echo -e "${GREEN}✓ 任务已加载${NC}"
        else
            echo -e "${YELLOW}⚠️  任务未加载${NC}"
            echo "  使用 './manage.sh enable' 启用任务"
        fi

        echo ""
        echo "定时设置: 周一至周五早上 10:00"
        echo "脚本位置: $SCRIPT_DIR/brand_reputation_monitor.py"
        echo "报告位置: ~/Desktop/品牌监控报告/"
        echo ""
    else
        echo -e "${YELLOW}✗ 定时任务未安装${NC}"
        echo "  使用 './manage.sh install' 安装"
        echo ""
    fi
}

# 查看日志
show_logs() {
    echo "📋 最近运行日志:"
    echo ""

    if [ -f "$SCRIPT_DIR/monitor.log" ]; then
        tail -n 30 "$SCRIPT_DIR/monitor.log"
    else
        echo "暂无日志"
    fi

    echo ""
    echo "完整日志位置: $SCRIPT_DIR/monitor.log"
    echo "错误日志: $SCRIPT_DIR/monitor.error.log"
}

# 启用任务
enable_task() {
    if ! check_installed; then
        echo -e "${RED}❌ 定时任务未安装，请先使用 './manage.sh install' 安装${NC}"
        exit 1
    fi

    launchctl load "$LAUNCH_AGENT_PLIST" 2>/dev/null

    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✅ 定时任务已启用${NC}"
    else
        echo -e "${RED}❌ 启用失败${NC}"
        exit 1
    fi
}

# 禁用任务
disable_task() {
    if ! check_installed; then
        echo -e "${YELLOW}⚠️  定时任务未安装${NC}"
        exit 0
    fi

    launchctl unload "$LAUNCH_AGENT_PLIST" 2>/dev/null

    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✅ 定时任务已禁用${NC}"
    else
        echo -e "${RED}❌ 禁用失败${NC}"
        exit 1
    fi
}

# 主程序
case "$1" in
    install)
        install_task
        ;;
    uninstall)
        uninstall_task
        ;;
    start)
        run_now
        ;;
    status)
        show_status
        ;;
    logs)
        show_logs
        ;;
    enable)
        enable_task
        ;;
    disable)
        disable_task
        ;;
    help|--help|-h|"")
        show_help
        ;;
    *)
        echo -e "${RED}未知命令: $1${NC}"
        echo ""
        show_help
        exit 1
        ;;
esac
