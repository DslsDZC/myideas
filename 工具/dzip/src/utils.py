"""
工具函数模块
"""

import os
import stat
import datetime
from pathlib import Path

# ==================== 颜色定义 ====================
class Colors:
    RED = '\033[0;31m'
    GREEN = '\033[0;32m'
    YELLOW = '\033[1;33m'
    BLUE = '\033[0;34m'
    PURPLE = '\033[0;35m'
    CYAN = '\033[0;36m'
    MAGENTA = '\033[0;95m'
    WHITE = '\033[0;97m'
    BOLD = '\033[1m'
    DIM = '\033[2m'
    UNDERLINE = '\033[4m'
    RESET = '\033[0m'
    
    @staticmethod
    def disable():
        Colors.RED = Colors.GREEN = Colors.YELLOW = Colors.BLUE = ''
        Colors.PURPLE = Colors.CYAN = Colors.MAGENTA = Colors.WHITE = ''
        Colors.BOLD = Colors.DIM = Colors.UNDERLINE = Colors.RESET = ''


# ==================== 配置选项 ====================
class Config:
    DEFAULT_MAX_ITEMS = 10
    DEFAULT_MAX_DEPTH = 3
    DEFAULT_LS_COLUMNS = 1
    LS_DATE_FORMAT = "%Y-%m-%d %H:%M"
    TREE_PREFIX = "│   "
    TREE_CONNECTORS = {
        'branch': '├── ',
        'last': '└── ',
        'space': '    ',
    }


def human_readable_size(size: int) -> str:
    """将字节数转换为人类可读的格式"""
    if size < 0:
        return "0B"
    
    for unit in ['B', 'K', 'M', 'G', 'T', 'P']:
        if size < 1024.0:
            if unit == 'B':
                return f"{size:.0f}{unit}"
            else:
                return f"{size:.1f}{unit}"
        size /= 1024.0
    return f"{size:.1f}P"


def format_permissions(mode: int) -> str:
    """格式化权限字符串"""
    if mode is None:
        return "???"
    
    perm_str = ""
    # 文件类型
    if stat.S_ISDIR(mode):
        perm_str += 'd'
    elif stat.S_ISLNK(mode):
        perm_str += 'l'
    elif stat.S_ISREG(mode):
        perm_str += '-'
    else:
        perm_str += '?'
    
    # 用户权限
    perm_str += 'r' if mode & stat.S_IRUSR else '-'
    perm_str += 'w' if mode & stat.S_IWUSR else '-'
    perm_str += 'x' if mode & stat.S_IXUSR else '-'
    
    # 组权限
    perm_str += 'r' if mode & stat.S_IRGRP else '-'
    perm_str += 'w' if mode & stat.S_IWGRP else '-'
    perm_str += 'x' if mode & stat.S_IXGRP else '-'
    
    # 其他权限
    perm_str += 'r' if mode & stat.S_IROTH else '-'
    perm_str += 'w' if mode & stat.S_IWOTH else '-'
    perm_str += 'x' if mode & stat.S_IXOTH else '-'
    
    return perm_str


def get_file_icon(filename: str) -> str:
    """获取文件类型图标"""
    ext = Path(filename).suffix.lower()
    
    icons = {
        # 目录
        'dir': '📁',
        
        # 代码文件
        '.py': '🐍', '.java': '☕', '.js': '📜', '.ts': '📘',
        '.html': '🌐', '.css': '🎨', '.php': '🐘', '.rb': '💎',
        '.go': '🐹', '.rs': '🦀', '.cpp': '🔧', '.c': '🔧', '.h': '🔧',
        '.swift': '🐦', '.kt': '⚡', '.scala': '⚡',
        
        # 脚本文件
        '.sh': '🐚', '.bash': '🐚', '.zsh': '🐚', '.fish': '🐠',
        '.ps1': '🔋',
        
        # 配置文件
        '.json': '⚙️', '.yaml': '⚙️', '.yml': '⚙️', '.toml': '⚙️',
        '.xml': '📄', '.ini': '⚙️', '.conf': '⚙️', '.cfg': '⚙️',
        
        # 文档文件
        '.txt': '📄', '.md': '📖', '.rst': '📖', '.pdf': '📕',
        '.doc': '📘', '.docx': '📘', '.ppt': '📊', '.pptx': '📊',
        '.xls': '📈', '.xlsx': '📈', '.odt': '📄',
        
        # 压缩文件
        '.zip': '📦', '.rar': '🗃️', '.7z': '🗃️', '.tar': '📦',
        '.gz': '💨', '.bz2': '💨', '.xz': '💨', '.zst': '💨',
        '.apk': '📱', '.ipa': '🍎', '.jar': '☕', '.war': '☕',
        '.ear': '☕', '.deb': '🐧', '.rpm': '🐧', '.iso': '💿',
        
        # 图片文件
        '.jpg': '🖼️', '.jpeg': '🖼️', '.png': '🖼️', '.gif': '🖼️',
        '.bmp': '🖼️', '.svg': '🎨', '.ico': '🎯',
        
        # 音频视频
        '.mp3': '🎵', '.mp4': '🎬', '.avi': '🎬', '.mkv': '🎬',
        '.mov': '🎬', '.wav': '🎵', '.flac': '🎵', '.ogg': '🎵',
        
        # 可执行文件
        '.exe': '⚙️', '.dll': '🔧', '.so': '🔧', '.dylib': '🔧',
        '.bin': '💻', '.app': '🚀', '.class': '☕', '.dex': '🤖',
        
        # 数据文件
        '.csv': '📊', '.tsv': '📊', '.db': '🗄️', '.sqlite': '🗄️',
        '.jsonl': '📄',
    }
    
    return icons.get(ext, '📄')


def format_timestamp(timestamp: float) -> str:
    """格式化时间戳"""
    if not timestamp or timestamp <= 0:
        return "未知时间"
    
    try:
        dt = datetime.datetime.fromtimestamp(timestamp)
        now = datetime.datetime.now()
        
        # 如果是今年，不显示年份
        if dt.year == now.year:
            return dt.strftime("%b %d %H:%M")
        else:
            return dt.strftime("%b %d  %Y")
    except:
        return "未知时间"