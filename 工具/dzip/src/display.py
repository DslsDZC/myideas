"""
显示模块
"""

import os
from pathlib import Path
from typing import List, Dict
from .models import ArchiveEntry
from .utils import Colors, Config, human_readable_size


class DisplayManager:
    """显示管理器"""
    
    @staticmethod
    def show_info(info: Dict, verbose: bool = False):
        """显示压缩包信息"""
        print(f"{Colors.BOLD}文件: {info['path']}{Colors.RESET}")
        print()
        
        print(f"{Colors.YELLOW}格式:{Colors.RESET} {info['primary_format'].upper()} ({info['description']})")
        print(f"{Colors.YELLOW}大小:{Colors.RESET} {info['human_size']}")
        
        if info['file_count'] > 0:
            print(f"{Colors.YELLOW}文件数:{Colors.RESET} {info['file_count']:,}")
            print(f"{Colors.YELLOW}总大小:{Colors.RESET} {human_readable_size(info['total_size'])}")
            print(f"{Colors.YELLOW}压缩率:{Colors.RESET} {info['compression_ratio']:.1f}%")
        
        if info['is_encrypted']:
            print(f"{Colors.YELLOW}加密:{Colors.RESET} {Colors.RED}是{Colors.RESET}")
        
        if info['comment']:
            print(f"{Colors.YELLOW}注释:{Colors.RESET} {info['comment']}")
        
        # APK额外信息
        if info['secondary_format'] == 'apk' and info['extra_info'].get('is_apk'):
            extra = info['extra_info']
            print()
            print(f"{Colors.BOLD}APK信息:{Colors.RESET}")
            
            if extra.get('package_name'):
                print(f"{Colors.YELLOW}包名:{Colors.RESET} {extra['package_name']}")
            
            if extra.get('version_name'):
                print(f"{Colors.YELLOW}版本:{Colors.RESET} {extra['version_name']}")
            
            if extra.get('min_sdk'):
                print(f"{Colors.YELLOW}最低SDK:{Colors.RESET} {extra['min_sdk']}")
            
            if extra.get('target_sdk'):
                print(f"{Colors.YELLOW}目标SDK:{Colors.RESET} {extra['target_sdk']}")
            
            if extra.get('dex_files'):
                print(f"{Colors.YELLOW}DEX文件:{Colors.RESET} {len(extra['dex_files'])}个")
            
            if extra.get('native_libs'):
                print(f"{Colors.YELLOW}原生库:{Colors.RESET} {len(extra['native_libs'])}个")
            
            if extra.get('permissions'):
                print(f"{Colors.YELLOW}权限:{Colors.RESET} {len(extra['permissions'])}个")
                if verbose:
                    for perm in extra['permissions'][:5]:
                        perm_simple = perm.split('.')[-1] if '.' in perm else perm
                        print(f"  - {perm_simple}")
                    if len(extra['permissions']) > 5:
                        print(f"  ... 还有 {len(extra['permissions']) - 5} 个权限")
        
        print()
    
    @staticmethod
    def show_tree(entries: List[ArchiveEntry], max_items: int = 10, max_depth: int = 3):
        """显示树状结构"""
        # 构建树
        tree = {'dirs': {}, 'files': [], 'size': 0, 'count': 0}
        
        for entry in entries:
            parts = [p for p in entry.name.strip('/').split('/') if p]
            if not parts:
                continue
            
            current = tree
            
            for i, part in enumerate(parts):
                if i == len(parts) - 1:
                    # 文件
                    current['files'].append({
                        'name': part,
                        'entry': entry,
                        'size': entry.size,
                        'is_dir': False
                    })
                    current['count'] += 1
                    current['size'] += entry.size
                else:
                    # 目录
                    if part not in current['dirs']:
                        current['dirs'][part] = {'dirs': {}, 'files': [], 'size': 0, 'count': 0}
                    
                    current['count'] += 1
                    if not entry.is_dir:
                        current['size'] += entry.size
                    
                    current = current['dirs'][part]
        
        # 递归计算大小和数量
        def calculate_stats(node):
            total_size = sum(f['size'] for f in node['files'])
            total_count = len(node['files'])
            
            for dir_name, subdir in node['dirs'].items():
                sub_size, sub_count = calculate_stats(subdir)
                total_size += sub_size
                total_count += sub_count
            
            node['size'] = total_size
            node['count'] = total_count
            return total_size, total_count
        
        calculate_stats(tree)
        
        # 打印树
        print(f"{Colors.BOLD}内容结构:{Colors.RESET} ({len(entries)}个条目)")
        DisplayManager._print_tree_node(tree, max_items, max_depth)
        print()
    
    @staticmethod
    def _print_tree_node(node: Dict, max_items: int, max_depth: int, 
                        prefix: str = '', is_last: bool = True, depth: int = 0):
        """递归打印树节点"""
        if depth >= max_depth:
            return
        
        dir_items = sorted(node['dirs'].items())
        file_items = sorted(node['files'], key=lambda x: x['name'])
        
        # 限制显示数量
        if depth > 0:
            dir_items = dir_items[:max_items]
            file_items = file_items[:max_items]
        
        # 打印目录
        for i, (dir_name, sub_node) in enumerate(dir_items):
            is_last_item = (i == len(dir_items) - 1) and not file_items
            connector = Config.TREE_CONNECTORS['last'] if is_last_item else Config.TREE_CONNECTORS['branch']
            
            # 统计信息
            file_count = sub_node['count']
            size_str = human_readable_size(sub_node['size'])
            icon = '📁'
            
            if file_count > 0:
                count_str = f" ({file_count}项, {size_str})"
            else:
                count_str = " (空目录)"
            
            print(f"{prefix}{connector}{Colors.GREEN}{icon} {dir_name}/{Colors.RESET}{Colors.CYAN}{count_str}{Colors.RESET}")
            
            new_prefix = prefix + (Config.TREE_CONNECTORS['space'] if is_last_item else Config.TREE_PREFIX)
            DisplayManager._print_tree_node(sub_node, max_items, max_depth, new_prefix, is_last_item, depth + 1)
        
        # 打印文件
        for i, file_info in enumerate(file_items):
            is_last_item = (i == len(file_items) - 1)
            connector = Config.TREE_CONNECTORS['last'] if is_last_item else Config.TREE_CONNECTORS['branch']
            
            entry = file_info['entry']
            color = DisplayManager._get_entry_color(entry)
            icon = entry.icon
            size_str = human_readable_size(entry.size)
            
            print(f"{prefix}{connector}{color}{icon} {entry.name}{Colors.RESET} {Colors.DIM}({size_str}){Colors.RESET}")
    
    @staticmethod
    def show_ls(entries: List[ArchiveEntry], long_format: bool = False, 
                human_readable: bool = True, show_all: bool = False,
                sort_by: str = 'name', reverse: bool = False):
        """显示类似ls的输出"""
        # 过滤隐藏文件（以.开头）
        if not show_all:
            entries = [e for e in entries if not Path(e.name).name.startswith('.')]
        
        # 排序
        if sort_by == 'name':
            entries.sort(key=lambda x: x.name.lower(), reverse=reverse)
        elif sort_by == 'size':
            entries.sort(key=lambda x: x.size, reverse=reverse)
        elif sort_by == 'time':
            entries.sort(key=lambda x: x.timestamp or 0, reverse=reverse)
        
        if long_format:
            # 长格式输出
            max_size_len = 0
            for entry in entries:
                if human_readable:
                    size_str = entry.human_size
                else:
                    size_str = str(entry.size)
                max_size_len = max(max_size_len, len(size_str))
            
            print(f"{Colors.BOLD}总计: {len(entries)} 个条目{Colors.RESET}")
            
            for entry in entries:
                # 权限
                perm_str = entry.perm_string
                
                # 大小
                if human_readable:
                    size_str = entry.human_size.rjust(max_size_len)
                else:
                    size_str = str(entry.size).rjust(max_size_len)
                
                # 时间
                time_str = entry.date_string
                
                # 名称和图标
                icon = entry.icon
                color = DisplayManager._get_entry_color(entry)
                name = entry.name + ('/' if entry.is_dir else '')
                
                # 压缩信息
                comp_info = ''
                if entry.compressed_size > 0 and entry.size > 0:
                    ratio = entry.compression_ratio
                    if ratio > 0:
                        comp_info = f" [{ratio:.1f}%]"
                
                print(f"{perm_str} {size_str} {Colors.DIM}{time_str}{Colors.RESET} {color}{icon} {name}{Colors.RESET}{comp_info}")
        else:
            # 简短格式输出（类似ls）
            # 计算终端宽度
            try:
                terminal_width = os.get_terminal_size().columns
            except:
                terminal_width = 80
            
            # 找到最长文件名
            max_name_len = max(len(e.name) + 3 for e in entries)  # +3 给图标和空格
            
            # 计算列数
            columns = max(1, terminal_width // (max_name_len + 2))
            column_width = terminal_width // columns
            
            # 按列输出
            total = len(entries)
            rows = (total + columns - 1) // columns
            
            for row in range(rows):
                line = ""
                for col in range(columns):
                    idx = row + col * rows
                    if idx < total:
                        entry = entries[idx]
                        icon = entry.icon
                        color = DisplayManager._get_entry_color(entry)
                        name = entry.name + ('/' if entry.is_dir else '')
                        
                        cell = f"{color}{icon} {name}{Colors.RESET}"
                        line += cell.ljust(column_width)
                
                print(line.rstrip())
    
    @staticmethod
    def _get_entry_color(entry: ArchiveEntry):
        """根据条目类型获取颜色"""
        if entry.is_dir:
            return Colors.BLUE + Colors.BOLD
        elif entry.is_symlink:
            return Colors.CYAN
        else:
            ext = Path(entry.name).suffix.lower()
            
            # 压缩文件（扩展列表）
            compression_exts = [
                '.zip', '.rar', '.7z', '.tar', '.gz', '.bz2', '.xz', '.zst',
                '.lz4', '.lzma', '.lzo', '.lzip', '.lzh', '.lha', '.arc',
                '.z', '.Z', '.uue', '.b64', '.xxe', '.b1', '.alz', '.egg',
                '.zpaq', '.lzx', '.sz', '.uha', '.rz', '.sfx', '.zoo', '.uca',
                '.ace', '.pmd', '.bz', '.cpio', '.deb', '.rpm', '.iso', '.nrg',
                '.mdf', '.img', '.dmg', '.vhd', '.vhdx', '.vmdk', '.vdi',
                '.qcow2', '.msi', '.msm', '.msp', '.lzf', '.lzop', '.zlib',
                '.pkg', '.app', '.bundle', '.pax', '.shar', '.wim', '.swm',
                '.esd', '.ppkg', '.appx', '.appxbundle', '.msix', '.msixbundle',
                '.xap', '.xpi', '.crx', '.safariextz', '.oxt',
                # TAR变体
                '.tgz', '.tbz2', '.tbz', '.txz', '.tzst', '.tlz4', '.tlzma', '.tzo',
                # 分卷文件
                '.r00', '.r01', '.r99', '.a01', '.a99', '.7z.001',
            ]
            
            if ext in compression_exts:
                return Colors.RED
            # 代码文件
            elif ext in ['.py', '.java', '.js', '.ts', '.cpp', '.c', '.h', '.go', '.rs', '.php', '.rb', '.swift', '.kt']:
                return Colors.YELLOW
            # 配置文件
            elif ext in ['.json', '.yaml', '.yml', '.xml', '.ini', '.conf', '.toml', '.env', '.properties']:
                return Colors.CYAN
            # 文档文件
            elif ext in ['.txt', '.md', '.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', '.rtf', '.odt', '.ods', '.odp', '.epub']:
                return Colors.GREEN
            # 图片文件
            elif ext in ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.svg', '.webp', '.heic', '.heif', '.ico', '.tiff', '.tif', '.psd', '.raw']:
                return Colors.MAGENTA
            # 媒体文件
            elif ext in ['.mp3', '.mp4', '.avi', '.mkv', '.mov', '.wav', '.flac', '.ogg', '.webm', '.flv', '.wmv']:
                return Colors.PURPLE
            # 可执行文件
            elif ext in ['.exe', '.dll', '.so', '.dylib', '.sh', '.bash', '.cmd', '.bat', '.ps1', '.class', '.dex']:
                return Colors.RED + Colors.BOLD
            # 数据库文件
            elif ext in ['.sqlite', '.db', '.db3', '.sqlitedb', '.sql', '.mdb', '.accdb']:
                return Colors.YELLOW + Colors.BOLD
            # 存档/备份文件
            elif ext in ['.bak', '.backup', '.old', '.tmp', '.temp', '.cache', '.log']:
                return Colors.DIM + Colors.WHITE
            else:
                return Colors.WHITE