"""
核心协调逻辑模块
"""

import os
import sys
from pathlib import Path
from typing import Optional, Tuple, List
from .formats import FormatDetector
from .handlers import ArchiveHandler
from .display import DisplayManager
from .java import JavaDecompiler
from .search import SearchManager
from .stats import StatsManager
from .utils import Colors


class DZipCore:
    """dzip核心协调器"""
    
    @staticmethod
    def separate_archive_path(path: str) -> Tuple[str, Optional[str]]:
        """分离压缩包路径和内部路径"""
        if '/' in path and os.path.isfile(path.split('/')[0]):
            parts = path.split('/', 1)
            archive_path = parts[0]
            filter_path = parts[1] if len(parts) > 1 else None
            return archive_path, filter_path
        return path, None
    
    @staticmethod
    def validate_archive(archive_path: str) -> bool:
        """验证压缩包文件是否存在"""
        if not os.path.exists(archive_path):
            print(f"{Colors.RED}错误: 文件不存在: {archive_path}{Colors.RESET}")
            return False
        return True
    
    @staticmethod
    def handle_info(archive_path: str, filter_path: Optional[str] = None, verbose: bool = False):
        """处理info命令"""
        info = ArchiveHandler.get_info(archive_path)
        DisplayManager.show_info(info, verbose)
    
    @staticmethod
    def handle_list(archive_path: str, filter_path: Optional[str] = None, 
                   max_items: int = 10, max_depth: int = 3):
        """处理list/tree命令"""
        entries = ArchiveHandler.list_entries(archive_path, filter_path)
        
        if not entries:
            print(f"{Colors.YELLOW}压缩包为空或无法读取{Colors.RESET}")
            return
        
        info = ArchiveHandler.get_info(archive_path)
        print(f"{Colors.BOLD}文件: {archive_path}{Colors.RESET}")
        if filter_path:
            print(f"{Colors.YELLOW}过滤: {filter_path}{Colors.RESET}")
        print()
        
        DisplayManager.show_tree(entries, max_items, max_depth)
    
    @staticmethod
    def handle_ls(archive_path: str, filter_path: Optional[str] = None,
                 long_format: bool = False, human_readable: bool = True,
                 show_all: bool = False, sort_by: str = 'name',
                 reverse: bool = False):
        """处理ls命令"""
        entries = ArchiveHandler.list_entries(archive_path, filter_path)
        
        if not entries:
            print(f"{Colors.YELLOW}压缩包为空或无法读取{Colors.RESET}")
            return
        
        info = ArchiveHandler.get_info(archive_path)
        print(f"{Colors.BOLD}文件: {archive_path}{Colors.RESET}")
        if filter_path:
            print(f"{Colors.YELLOW}过滤: {filter_path}{Colors.RESET}")
        print()
        
        DisplayManager.show_ls(
            entries,
            long_format,
            human_readable,
            show_all,
            sort_by,
            reverse
        )
        print()
    
    @staticmethod
    def handle_extract(archive_path: str, output_dir: str = ".", 
                      filter_path: Optional[str] = None, flatten: bool = False) -> bool:
        """处理extract命令"""
        print(f"{Colors.CYAN}正在处理: {archive_path}{Colors.RESET}")
        
        if filter_path:
            print(f"{Colors.YELLOW}仅解压: {filter_path}{Colors.RESET}")
        
        if flatten:
            print(f"{Colors.YELLOW}扁平化解压: 不保留目录结构{Colors.RESET}")
        
        if ArchiveHandler.extract(archive_path, output_dir, filter_path, flatten):
            print(f"{Colors.GREEN}✓ 解压成功{Colors.RESET}")
            return True
        else:
            print(f"{Colors.RED}✗ 解压失败{Colors.RESET}")
            return False
    
    @staticmethod
    def handle_decompile(archive_path: str, output_dir: str = None,
                        tool: str = 'auto', verbose: bool = False) -> bool:
        """处理decompile命令"""
        primary, secondary, _ = FormatDetector.detect(archive_path)
        
        if secondary not in ['jar', 'apk']:
            print(f"{Colors.RED}错误: 不支持反编译的文件格式: {secondary}{Colors.RESET}")
            return False
        
        if not output_dir:
            output_dir = f"{Path(archive_path).stem}_decompiled"
        
        return JavaDecompiler.decompile(archive_path, output_dir, tool, verbose)
    
    @staticmethod
    def show_formats():
        """显示支持格式列表"""
        print(f"{Colors.BOLD}支持格式列表{Colors.RESET}")
        print()
        
        categories = {
            '压缩格式': ['ZIP', 'RAR', '7Z', 'TAR', 'GZ', 'BZ2', 'XZ', 'ZSTD', 'LZ4', 'LZMA'],
            'Java相关': ['JAR', 'WAR', 'EAR', 'CLASS', 'APK'],
            '苹果相关': ['IPA', 'DMG'],
            '文档格式': ['DOCX', 'XLSX', 'PPTX', 'ODT', 'EPUB', 'PDF'],
            '镜像格式': ['ISO', 'IMG'],
            '可执行文件': ['EXE', 'DLL', 'SO', 'DYLIB'],
            '媒体格式': ['MP3', 'MP4', 'AVI', 'MKV', 'JPG', 'PNG', 'GIF'],
        }
        
        for category, formats in categories.items():
            print(f"{Colors.GREEN}{category}:{Colors.RESET}")
            print(f"  {Colors.CYAN}{', '.join(formats)}{Colors.RESET}")
        
        print()
    
    @staticmethod
    def handle_create(archive_path: str, source_paths: List[str], 
                     compress_level: int = 6, password: Optional[str] = None) -> bool:
        """处理create命令"""
        print(f"{Colors.CYAN}正在创建压缩包: {archive_path}{Colors.RESET}")
        
        # 验证源文件/目录是否存在
        missing_paths = []
        for source in source_paths:
            if not os.path.exists(source):
                missing_paths.append(source)
        
        if missing_paths:
            print(f"{Colors.RED}错误: 以下路径不存在:{Colors.RESET}")
            for path in missing_paths:
                print(f"  - {path}")
            return False
        
        # 创建压缩包
        if ArchiveHandler.create_archive(archive_path, source_paths, compress_level, password):
            print(f"{Colors.GREEN}✓ 压缩包创建成功: {archive_path}{Colors.RESET}")
            
            # 显示创建后的信息
            try:
                info = ArchiveHandler.get_info(archive_path)
                print(f"{Colors.YELLOW}文件数:{Colors.RESET} {info['file_count']:,}")
                print(f"{Colors.YELLOW}总大小:{Colors.RESET} {info['human_size']}")
                if info['compression_ratio'] > 0:
                    print(f"{Colors.YELLOW}压缩率:{Colors.RESET} {info['compression_ratio']:.1f}%")
            except:
                pass
            
            return True
        else:
            print(f"{Colors.RED}✗ 压缩包创建失败{Colors.RESET}")
            return False
    
    @staticmethod
    def handle_preview(archive_path: str, file_path: str, lines: int = 10) -> bool:
        """处理preview命令"""
        print(f"{Colors.CYAN}预览文件: {archive_path}/{file_path}{Colors.RESET}")
        
        content = ArchiveHandler.preview_file(archive_path, file_path, lines)
        
        if content is None:
            print(f"{Colors.RED}✗ 预览文件失败{Colors.RESET}")
            return False
        
        print(f"{Colors.BOLD}文件内容 (前{lines}行):{Colors.RESET}")
        print()
        print(content)
        
        if content.count('\n') >= lines:
            print(f"{Colors.DIM}... (仅显示前{lines}行，使用 -n 参数查看更多){Colors.RESET}")
        
        print()
        return True
    
    @staticmethod
    def show_decompilers():
        """显示可用反编译工具"""
        available = JavaDecompiler.detect_available()
        
        print(f"{Colors.BOLD}可用反编译工具{Colors.RESET}")
        print()
        
        if available:
            for tool in available:
                info = JavaDecompiler.TOOLS[tool]
                print(f"{Colors.GREEN}✓ {info['name']}{Colors.RESET}")
                print(f"  功能: {', '.join(info['features'])}")
                print(f"  网址: {info['url']}")
        else:
            print(f"{Colors.YELLOW}未找到可用的反编译工具{Colors.RESET}")
        
        print()
    
    @staticmethod
    def handle_search(archive_path: str, pattern: str, filter_path: Optional[str] = None,
                     search_name: bool = True, search_content: bool = True,
                     ignore_case: bool = False) -> bool:
        """处理search命令"""
        print(f"{Colors.CYAN}搜索: {archive_path}{Colors.RESET}")
        if filter_path:
            print(f"{Colors.YELLOW}过滤: {filter_path}{Colors.RESET}")
        
        matches = SearchManager.search_archive(
            archive_path, pattern, search_name, search_content, ignore_case, filter_path
        )
        
        SearchManager.show_search_results(
            archive_path, pattern, matches, search_name, search_content, ignore_case
        )
        
        return len(matches) > 0
    
    @staticmethod
    def handle_stats(archive_path: str, filter_path: Optional[str] = None) -> bool:
        """处理stats命令"""
        print(f"{Colors.CYAN}统计: {archive_path}{Colors.RESET}")
        if filter_path:
            print(f"{Colors.YELLOW}过滤: {filter_path}{Colors.RESET}")
        
        entries = ArchiveHandler.list_entries(archive_path, filter_path)
        
        if not entries:
            print(f"{Colors.YELLOW}压缩包为空或无法读取{Colors.RESET}")
            return False
        
        StatsManager.show_stats(archive_path, entries, filter_path)
        return True