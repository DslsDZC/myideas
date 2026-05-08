#!/bin/bash
# 《心之连结》Termux构建脚本
# 用于在Android Termux环境中构建

set -e

echo "=================================="
echo "  心之连结 - Termux 构建"
echo "=================================="

# 检查依赖
check_deps() {
    echo "检查依赖..."
    
    # 检查SDL2
    if ! pkg-config --exists sdl2 2>/dev/null; then
        echo "安装SDL2..."
        pkg install -y sdl2 sdl2-image sdl2-ttf
    fi
    
    # 检查编译工具
    if ! command -v gcc &> /dev/null; then
        echo "安装编译工具..."
        pkg install -y clang
    fi
    
    echo "依赖检查完成"
}

# 构建
build() {
    echo ""
    echo "开始构建..."
    make clean 2>/dev/null || true
    make
}

# 运行
run() {
    if [ -f bin/heartwire ]; then
        echo ""
        echo "运行游戏..."
        ./bin/heartwire
    else
        echo "构建失败"
        exit 1
    fi
}

# 主流程
case "${1:-build}" in
    deps)
        check_deps
        ;;
    build)
        check_deps
        build
        ;;
    run)
        check_deps
        build
        run
        ;;
    clean)
        make clean
        ;;
    *)
        echo "用法: $0 {deps|build|run|clean}"
        exit 1
        ;;
esac

echo ""
echo "完成"
