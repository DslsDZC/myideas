"""
统计模块
"""

import os
from pathlib import Path
from typing import List, Dict, Tuple, Optional
from collections import defaultdict
from .models import ArchiveEntry
from .utils import Colors, human_readable_size


class StatsManager:
    """统计管理器"""
    
    @staticmethod
    def analyze_entries(entries: List[ArchiveEntry]) -> Dict:
        """分析条目统计信息
        
        Args:
            entries: ArchiveEntry列表
        
        Returns:
            统计信息字典
        """
        stats = {
            'total_files': 0,
            'total_dirs': 0,
            'total_size': 0,
            'total_compressed_size': 0,
            'file_types': defaultdict(int),
            'file_type_sizes': defaultdict(int),
            'size_distribution': defaultdict(int),
            'extensions': defaultdict(int),
        }
        
        for entry in entries:
            if entry.is_dir:
                stats['total_dirs'] += 1
            else:
                stats['total_files'] += 1
                stats['total_size'] += entry.size
                stats['total_compressed_size'] += entry.compressed_size
                
                # 文件类型统计
                ext = Path(entry.name).suffix.lower()
                if ext:
                    stats['file_types'][ext] += 1
                    stats['file_type_sizes'][ext] += entry.size
                    stats['extensions'][ext] += 1
                else:
                    stats['file_types']['无扩展名'] += 1
                    stats['file_type_sizes']['无扩展名'] += entry.size
                
                # 大小分布
                size_kb = entry.size / 1024
                if size_kb < 1:
                    stats['size_distribution']['< 1K'] += 1
                elif size_kb < 10:
                    stats['size_distribution']['1K-10K'] += 1
                elif size_kb < 100:
                    stats['size_distribution']['10K-100K'] += 1
                elif size_kb < 1024:
                    stats['size_distribution']['100K-1M'] += 1
                elif size_kb < 10240:
                    stats['size_distribution']['1M-10M'] += 1
                else:
                    stats['size_distribution']['>10M'] += 1
        
        # 计算压缩率
        if stats['total_size'] > 0:
            stats['compression_ratio'] = (1 - stats['total_compressed_size'] / stats['total_size']) * 100
        else:
            stats['compression_ratio'] = 0.0
        
        return stats
    
    @staticmethod
    def show_stats(archive_path: str, entries: List[ArchiveEntry], filter_path: Optional[str] = None):
        """显示统计信息"""
        if not entries:
            print(f"{Colors.YELLOW}压缩包为空或无法读取{Colors.RESET}")
            return
        
        stats = StatsManager.analyze_entries(entries)
        
        print(f"{Colors.BOLD}统计报告: {archive_path}{Colors.RESET}")
        if filter_path:
            print(f"{Colors.YELLOW}过滤: {filter_path}{Colors.RESET}")
        print()
        
        # 基本统计
        print(f"{Colors.BOLD}基本统计:{Colors.RESET}")
        print(f"  {Colors.YELLOW}文件总数:{Colors.RESET} {stats['total_files']:,}")
        print(f"  {Colors.YELLOW}目录总数:{Colors.RESET} {stats['total_dirs']:,}")
        print(f"  {Colors.YELLOW}总大小:{Colors.RESET} {human_readable_size(stats['total_size'])}")
        print(f"  {Colors.YELLOW}压缩后大小:{Colors.RESET} {human_readable_size(stats['total_compressed_size'])}")
        if stats['compression_ratio'] > 0:
            print(f"  {Colors.YELLOW}压缩率:{Colors.RESET} {stats['compression_ratio']:.1f}%")
        print()
        
        # 文件类型统计
        if stats['file_types']:
            print(f"{Colors.BOLD}文件类型统计:{Colors.RESET}")
            
            # 按数量排序
            sorted_types = sorted(stats['file_types'].items(), key=lambda x: x[1], reverse=True)
            total_files = stats['total_files']
            
            for ext, count in sorted_types[:15]:  # 显示前15种类型
                percentage = (count / total_files) * 100 if total_files > 0 else 0
                size = stats['file_type_sizes'][ext]
                size_str = human_readable_size(size)
                
                # 生成进度条
                bar_length = 30
                filled_length = int(bar_length * percentage / 100)
                bar = '█' * filled_length + '░' * (bar_length - filled_length)
                
                ext_display = ext if ext != '无扩展名' else '无扩展名'
                print(f"  {Colors.CYAN}{ext_display}:{Colors.RESET} {count:4d} 个 ({percentage:5.1f}%)  {bar}  {size_str}")
            
            if len(sorted_types) > 15:
                other_count = sum(count for _, count in sorted_types[15:])
                print(f"  {Colors.DIM}其他: {other_count} 个文件{Colors.RESET}")
            print()
        
        # 大小分布
        if stats['size_distribution']:
            print(f"{Colors.BOLD}大小分布:{Colors.RESET}")
            
            sorted_dist = sorted(stats['size_distribution'].items(), 
                               key=lambda x: ['< 1K', '1K-10K', '10K-100K', '100K-1M', '1M-10M', '>10M'].index(x[0]) 
                               if x[0] in ['< 1K', '1K-10K', '10K-100K', '100K-1M', '1M-10M', '>10M'] else 999)
            
            total_files = stats['total_files']
            
            for category, count in sorted_dist:
                percentage = (count / total_files) * 100 if total_files > 0 else 0
                
                # 生成进度条
                bar_length = 30
                filled_length = int(bar_length * percentage / 100)
                bar = '█' * filled_length + '░' * (bar_length - filled_length)
                
                print(f"  {Colors.CYAN}{category}:{Colors.RESET} {count:4d} 个 ({percentage:5.1f}%)  {bar}")
            print()
        
        # 扩展名统计（详细）
        if len(stats['extensions']) > 1:
            print(f"{Colors.BOLD}扩展名统计 (前10):{Colors.RESET}")
            
            sorted_exts = sorted(stats['extensions'].items(), key=lambda x: x[1], reverse=True)[:10]
            
            for ext, count in sorted_exts:
                percentage = (count / total_files) * 100 if total_files > 0 else 0
                size = stats['file_type_sizes'][ext]
                size_str = human_readable_size(size)
                
                print(f"  {Colors.CYAN}{ext}:{Colors.RESET} {count:4d} 个 ({percentage:5.1f}%)  总大小: {size_str}")
        
        print()
    
    @staticmethod
    def generate_bar_chart(percentage: float, length: int = 30) -> str:
        """生成文本进度条
        
        Args:
            percentage: 百分比 (0-100)
            length: 进度条长度
        
        Returns:
            进度条字符串
        """
        filled_length = int(length * percentage / 100)
        return '█' * filled_length + '░' * (length - filled_length)