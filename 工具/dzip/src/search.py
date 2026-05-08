"""
搜索模块
"""

import os
import re
import fnmatch
import zipfile
import tarfile
import datetime
from pathlib import Path
from typing import List, Tuple, Optional
from .formats import FormatDetector
from .models import ArchiveEntry
from .utils import Colors


class SearchManager:
    """搜索管理器"""
    
    @staticmethod
    def search_archive(archive_path: str, pattern: str, 
                      search_name: bool = True, search_content: bool = True,
                      ignore_case: bool = False, filter_path: Optional[str] = None) -> List[Tuple[ArchiveEntry, Optional[str]]]:
        """搜索压缩包
        
        Args:
            archive_path: 压缩包路径
            pattern: 搜索模式（文件名模式或文本内容）
            search_name: 是否按文件名搜索
            search_content: 是否按内容搜索
            ignore_case: 是否忽略大小写
            filter_path: 内部路径过滤
        
        Returns:
            匹配的条目列表，每个条目包含ArchiveEntry和匹配行（如果按内容搜索）
        """
        primary, secondary, _ = FormatDetector.detect(archive_path)
        matches = []
        
        # 准备正则表达式（用于内容搜索）
        content_regex = None
        if search_content:
            flags = re.IGNORECASE if ignore_case else 0
            try:
                content_regex = re.compile(pattern, flags)
            except re.error:
                # 如果正则表达式无效，作为普通文本处理
                content_regex = re.compile(re.escape(pattern), flags)
        
        # 准备文件名模式（用于文件名搜索）
        name_pattern = pattern if search_name else None
        
        try:
            if primary in ['zip', 'jar', 'apk', 'ipa', 'epub', 'odt']:
                with zipfile.ZipFile(archive_path, 'r') as zf:
                    for info in zf.infolist():
                        if filter_path and not info.filename.startswith(filter_path.rstrip('/')):
                            continue
                        
                        # 跳过目录
                        if info.filename.endswith('/'):
                            continue
                        
                        # 创建ArchiveEntry
                        entry = ArchiveEntry(
                            name=info.filename,
                            size=info.file_size,
                            compressed_size=info.compress_size,
                            is_dir=False,
                            is_symlink=False,
                            permissions=info.external_attr >> 16 if info.external_attr else None,
                            timestamp=datetime.datetime(*info.date_time).timestamp() if info.date_time else None,
                            extra_info={}
                        )
                        
                        # 文件名匹配
                        name_match = False
                        if search_name and name_pattern:
                            if ignore_case:
                                name_match = fnmatch.fnmatch(info.filename.lower(), name_pattern.lower())
                            else:
                                name_match = fnmatch.fnmatch(info.filename, name_pattern)
                        
                        # 内容匹配
                        content_match_line = None
                        if search_content and content_regex:
                            # 只搜索文本文件（基于扩展名）
                            ext = Path(info.filename).suffix.lower()
                            text_exts = ['.txt', '.md', '.rst', '.py', '.java', '.js', '.ts', '.html', '.css', 
                                        '.xml', '.json', '.yaml', '.yml', '.ini', '.conf', '.cfg', '.properties',
                                        '.c', '.cpp', '.h', '.go', '.rs', '.php', '.rb', '.sh', '.bash']
                            
                            if ext in text_exts:
                                try:
                                    with zf.open(info) as f:
                                        content = f.read()
                                    
                                    # 尝试解码
                                    try:
                                        text = content.decode('utf-8')
                                    except UnicodeDecodeError:
                                        try:
                                            text = content.decode('gbk')
                                        except UnicodeDecodeError:
                                            continue  # 无法解码，跳过
                                    
                                    # 搜索内容
                                    for line_num, line in enumerate(text.splitlines(), 1):
                                        if content_regex.search(line):
                                            content_match_line = f"第{line_num}行: {line.strip()[:100]}"
                                            break
                                except:
                                    continue
                        
                        # 如果匹配则添加
                        if name_match or content_match_line:
                            matches.append((entry, content_match_line))
            
            elif primary in ['tar', 'tar.gz', 'tar.bz2', 'tar.xz']:
                mode = 'r'
                if 'gz' in primary:
                    mode = 'r:gz'
                elif 'bz2' in primary:
                    mode = 'r:bz2'
                elif 'xz' in primary:
                    mode = 'r:xz'
                
                with tarfile.open(archive_path, mode) as tf:
                    for member in tf.getmembers():
                        if filter_path and not member.name.startswith(filter_path.rstrip('/')):
                            continue
                        
                        # 跳过目录
                        if not member.isfile():
                            continue
                        
                        # 创建ArchiveEntry
                        entry = ArchiveEntry(
                            name=member.name,
                            size=member.size,
                            compressed_size=member.size,
                            is_dir=False,
                            is_symlink=member.issym(),
                            permissions=member.mode if hasattr(member, 'mode') else None,
                            timestamp=member.mtime if hasattr(member, 'mtime') else None,
                            extra_info={}
                        )
                        
                        # 文件名匹配
                        name_match = False
                        if search_name and name_pattern:
                            if ignore_case:
                                name_match = fnmatch.fnmatch(member.name.lower(), name_pattern.lower())
                            else:
                                name_match = fnmatch.fnmatch(member.name, name_pattern)
                        
                        # 内容匹配
                        content_match_line = None
                        if search_content and content_regex:
                            # 只搜索文本文件
                            ext = Path(member.name).suffix.lower()
                            text_exts = ['.txt', '.md', '.rst', '.py', '.java', '.js', '.ts', '.html', '.css',
                                        '.xml', '.json', '.yaml', '.yml', '.ini', '.conf', '.cfg', '.properties',
                                        '.c', '.cpp', '.h', '.go', '.rs', '.php', '.rb', '.sh', '.bash']
                            
                            if ext in text_exts:
                                try:
                                    f = tf.extractfile(member)
                                    if f:
                                        content = f.read()
                                        
                                        # 尝试解码
                                        try:
                                            text = content.decode('utf-8')
                                        except UnicodeDecodeError:
                                            try:
                                                text = content.decode('gbk')
                                            except UnicodeDecodeError:
                                                continue
                                        
                                        # 搜索内容
                                        for line_num, line in enumerate(text.splitlines(), 1):
                                            if content_regex.search(line):
                                                content_match_line = f"第{line_num}行: {line.strip()[:100]}"
                                                break
                                except:
                                    continue
                        
                        # 如果匹配则添加
                        if name_match or content_match_line:
                            matches.append((entry, content_match_line))
            
            else:
                print(f"{Colors.YELLOW}警告: 不支持搜索的压缩格式: {primary}{Colors.RESET}")
        
        except Exception as e:
            print(f"{Colors.RED}搜索失败: {e}{Colors.RESET}")
        
        return matches
    
    @staticmethod
    def show_search_results(archive_path: str, pattern: str, matches: List[Tuple[ArchiveEntry, Optional[str]]],
                           search_name: bool, search_content: bool, ignore_case: bool):
        """显示搜索结果"""
        if not matches:
            print(f"{Colors.YELLOW}未找到匹配项{Colors.RESET}")
            return
        
        print(f"{Colors.BOLD}搜索结果: {archive_path}{Colors.RESET}")
        print(f"{Colors.YELLOW}搜索模式: {pattern}{Colors.RESET}")
        
        if search_name and search_content:
            search_type = "文件名和内容"
        elif search_name:
            search_type = "文件名"
        else:
            search_type = "内容"
        
        print(f"{Colors.YELLOW}搜索类型: {search_type}{Colors.RESET}")
        if ignore_case:
            print(f"{Colors.YELLOW}忽略大小写: 是{Colors.RESET}")
        
        print(f"{Colors.YELLOW}找到 {len(matches)} 个匹配项{Colors.RESET}")
        print()
        
        for i, (entry, match_line) in enumerate(matches, 1):
            icon = entry.icon
            color = Colors.GREEN if entry.is_dir else Colors.WHITE
            
            print(f"{Colors.BOLD}{i}. {color}{icon} {entry.name}{Colors.RESET}")
            print(f"   {Colors.DIM}大小: {entry.human_size}  压缩率: {entry.compression_ratio:.1f}%{Colors.RESET}")
            
            if match_line:
                print(f"   {Colors.CYAN}内容匹配: {match_line}{Colors.RESET}")
            
            if i < len(matches):
                print()