"""
dzip - 终极压缩文件管理器
"""

__version__ = "1.0.0"
__author__ = "dzip Team"

# 导出核心类
from .core import DZipCore
from .formats import FormatDetector
from .handlers import ArchiveHandler
from .display import DisplayManager
from .apk import APKParser
from .java import JavaDecompiler
from .search import SearchManager
from .stats import StatsManager
from .models import ArchiveEntry
from .utils import Colors, Config, human_readable_size, format_permissions, get_file_icon, format_timestamp

# 导出主要函数
__all__ = [
    'DZipCore',
    'FormatDetector',
    'ArchiveHandler',
    'DisplayManager',
    'APKParser',
    'JavaDecompiler',
    'SearchManager',
    'StatsManager',
    'ArchiveEntry',
    'Colors',
    'Config',
    'human_readable_size',
    'format_permissions',
    'get_file_icon',
    'format_timestamp',
]