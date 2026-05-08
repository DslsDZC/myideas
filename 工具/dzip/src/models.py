"""
数据模型模块
"""

from dataclasses import dataclass
from typing import Optional, Dict
from pathlib import Path
from .utils import human_readable_size, format_permissions, get_file_icon, format_timestamp


@dataclass
class ArchiveEntry:
    """压缩文件条目"""
    name: str
    size: int
    compressed_size: int
    is_dir: bool
    is_symlink: bool
    permissions: Optional[int]
    timestamp: Optional[float]
    extra_info: Dict
    
    @property
    def human_size(self) -> str:
        """人类可读大小"""
        return human_readable_size(self.size)
    
    @property
    def human_compressed_size(self) -> str:
        """人类可读压缩大小"""
        return human_readable_size(self.compressed_size)
    
    @property
    def perm_string(self) -> str:
        """权限字符串"""
        return format_permissions(self.permissions) if self.permissions else "??? ???????"
    
    @property
    def date_string(self) -> str:
        """日期字符串"""
        return format_timestamp(self.timestamp) if self.timestamp else "未知时间"
    
    @property
    def icon(self) -> str:
        """文件图标"""
        if self.is_dir:
            return '📁'
        elif self.is_symlink:
            return '🔗'
        else:
            return get_file_icon(self.name)
    
    @property
    def compression_ratio(self) -> float:
        """压缩率"""
        if self.size > 0 and self.compressed_size > 0:
            return (1 - self.compressed_size / self.size) * 100
        return 0.0