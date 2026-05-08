# `dslsp2p/config/config_parser.py`

## 文件概述

`.dpdsls` 配置文件解析器，支持环境变量展开（`${VAR:-default}`）、嵌套键（`section.subkey=value`）、自动类型推断（bool/int/float/list）。

## 核心类/方法

| 方法 | 用途 |
|------|------|
| `ConfigParser.load(path)` | 从文件加载配置 |
| `ConfigParser.loads(text)` | 从字符串加载 |
| `ConfigParser.get(section, key, default)` | 按 section.key 取值 |
| `ConfigParser.build_default_config()` | 构建默认配置字典（含 network/security/routing/dht/bootstrap/performance/relay/rate_limit/congestion/floodfill/cover_traffic） |

## 关键流程

`loads()` → 逐行解析 → `[section]` 切换节 → `key=value` 赋值 → `_expand_env()` 展开环境变量 → `_infer_type()` 类型推断 → `_set_nested()` 存入嵌套字典

## 对外接口

**被调用**: `P2PNode._load_config()`
