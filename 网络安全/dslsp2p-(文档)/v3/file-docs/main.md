# `dslsp2p/main.py`

## 文件概述

CLI 入口点。使用 `argparse` 解析命令参数，启动 P2PNode，支持配置加载、端口覆写、bootstrap 节点指定、URL 匿名抓取和性能统计模式。

## 核心函数

| 函数 | 用途 |
|------|------|
| `main()` | 解析命令行参数，进入 `asyncio.run(run())` |
| `run()` (async) | 构造 `P2PNode`，启动节点，根据参数决定行为（URL 抓取、stats 循环、等待 Ctrl+C） |

## 关键流程

- `--url URL` 模式：启动节点 → bootstrap → 通过匿名网络抓取 URL → 输出响应体 → 退出
- `--stats` 模式：每隔 10 秒打印性能指标
- 默认模式：启动节点并进入无限 sleep，等待 Ctrl+C 信号

## 对外接口

**调用**: `P2PNode`、`PerformanceMonitor`
**被调用**: 直接作为 `python3 -m dslsp2p.main` 入口
