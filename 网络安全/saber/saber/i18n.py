import os
import importlib
from .config import get_lang

def _parse_loc_file(filepath):
    """解析 .loc 文件，返回字典 {key: value}"""
    strings = {}
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                key, _, value = line.partition("=")
                key = key.strip()
                value = value.strip()
                # 支持多行值用 \n 转义？简单起见先处理基本情况
                strings[key] = value
    return strings

class Messages:
    def __init__(self, strings):
        self._strings = strings

    def __getattr__(self, name):
        if name in self._strings:
            return self._strings[name]
        return name  # 没找到就用键名本身

    def __call__(self, key, *args):
        """也可以 msg('remote_file', 'http://...') 调用"""
        text = self._strings.get(key, key)
        if args:
            return text.format(*args)
        return text

def load_lang():
    lang = get_lang()
    # 判断是绝对路径还是语言名
    if os.path.isabs(lang) and os.path.isfile(lang):
        filepath = lang
    else:
        filepath = os.path.join(os.path.dirname(__file__), "locales", f"{lang}.loc")
        if not os.path.isfile(filepath):
            # 回退到 zh_cn
            filepath = os.path.join(os.path.dirname(__file__), "locales", "zh_cn.loc")
    strings = _parse_loc_file(filepath)
    return Messages(strings)

# 全局消息实例
msg = load_lang()
