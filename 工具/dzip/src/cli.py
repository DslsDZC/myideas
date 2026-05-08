"""
命令行接口模块（子命令版本）
"""

import argparse
import textwrap
import sys
import os
from pathlib import Path
from typing import List, Optional

# 处理导入，支持直接运行和模块导入
try:
    from .core import DZipCore
    from .utils import Colors
except ImportError:
    # 直接运行时，将当前目录添加到Python路径
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from src.core import DZipCore
    from src.utils import Colors


def create_parser():
    """创建命令行参数解析器（子命令版本）"""
    parser = argparse.ArgumentParser(
        description=f'{Colors.BOLD}dzip - 终极压缩文件管理器{Colors.RESET}',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent(f'''
        {Colors.BOLD}示例:{Colors.RESET}
          {Colors.CYAN}基本信息:{Colors.RESET}
            dzip info archive.zip                    显示压缩包信息
            dzip tree archive.zip                    树状显示内容
            dzip ls archive.zip                      列表显示内容
            dzip extract archive.zip                 解压到当前目录
        
          {Colors.CYAN}创建压缩包:{Colors.RESET}
            dzip create archive.zip /path/to/dir     创建ZIP包
            dzip create archive.tar.gz /path/to/dir  创建tar.gz包
        
          {Colors.CYAN}预览和搜索:{Colors.RESET}
            dzip preview archive.zip README.md       预览文件内容
            dzip search archive.zip "TODO"           搜索文本内容
            dzip stats archive.zip                   显示统计信息
        
          {Colors.CYAN}Java反编译:{Colors.RESET}
            dzip decompile app.jar                   反编译JAR文件
            dzip decompile app.apk                   反编译APK文件
        
          {Colors.CYAN}系统信息:{Colors.RESET}
            dzip --formats                           显示支持格式
            dzip --decompilers                       显示可用反编译工具
        ''')
    )
    
    # 全局选项
    parser.add_argument('--no-color', action='store_true', help='禁用彩色输出')
    parser.add_argument('-v', '--verbose', action='store_true', help='详细输出')
    parser.add_argument('--formats', action='store_true', help='显示支持格式列表')
    parser.add_argument('--decompilers', action='store_true', help='显示可用反编译工具')
    
    # 子命令
    subparsers = parser.add_subparsers(dest='command', help='可用命令', metavar='<command>')
    
    # info命令
    info_parser = subparsers.add_parser('info', help='显示压缩包详细信息')
    info_parser.add_argument('archive', help='压缩文件[内部路径]')
    info_parser.add_argument('-v', '--verbose', action='store_true', help='详细输出')
    
    # tree命令
    tree_parser = subparsers.add_parser('tree', help='树状显示压缩包内容')
    tree_parser.add_argument('archive', help='压缩文件[内部路径]')
    tree_parser.add_argument('-m', '--max-items', type=int, default=10, help='每层最大显示项数')
    tree_parser.add_argument('-D', '--depth', type=int, default=3, help='树状显示最大深度')
    
    # ls命令
    ls_parser = subparsers.add_parser('ls', help='列表显示压缩包内容（类似ls）')
    ls_parser.add_argument('archive', help='压缩文件[内部路径]')
    ls_parser.add_argument('-l', '--long', action='store_true', help='长格式显示')
    ls_parser.add_argument('-a', '--all', action='store_true', help='显示所有文件（包括隐藏文件）')
    ls_parser.add_argument('-t', '--time', action='store_true', help='按时间排序')
    ls_parser.add_argument('-S', '--size', action='store_true', help='按大小排序')
    ls_parser.add_argument('-r', '--reverse', action='store_true', help='反向排序')
    ls_parser.add_argument('--human', action='store_true', help='人类可读大小')
    
    # extract命令
    extract_parser = subparsers.add_parser('extract', help='解压压缩包', aliases=['x'])
    extract_parser.add_argument('archive', help='压缩文件[内部路径]')
    extract_parser.add_argument('-d', '--directory', default='.', help='解压目标目录')
    extract_parser.add_argument('-f', '--flatten', action='store_true', help='扁平化解压（不保留目录结构）')
    
    # create命令
    create_parser = subparsers.add_parser('create', help='创建压缩包', aliases=['c'])
    create_parser.add_argument('archive', help='压缩包路径')
    create_parser.add_argument('sources', nargs='+', help='源文件/目录路径')
    create_parser.add_argument('-c', '--compress-level', type=int, default=6, choices=range(0, 10),
                              help='压缩级别 (0-9，默认6)')
    create_parser.add_argument('--password', help='创建加密ZIP（仅ZIP格式支持）')
    
    # preview命令
    preview_parser = subparsers.add_parser('preview', help='预览压缩包内文本文件内容')
    preview_parser.add_argument('archive', help='压缩文件')
    preview_parser.add_argument('file', help='压缩包内文件路径')
    preview_parser.add_argument('-n', '--lines', type=int, default=10, help='显示行数')
    
    # search命令
    search_parser = subparsers.add_parser('search', help='在压缩包内搜索文件名或文件内容')
    search_parser.add_argument('archive', help='压缩文件[内部路径]')
    search_parser.add_argument('pattern', help='搜索模式（文件名模式或文本内容）')
    search_parser.add_argument('--name', action='store_true', help='按文件名模式搜索')
    search_parser.add_argument('--content', action='store_true', help='按文件内容搜索文本')
    search_parser.add_argument('-i', '--ignore-case', action='store_true', help='忽略大小写')
    
    # stats命令
    stats_parser = subparsers.add_parser('stats', help='显示压缩包统计信息')
    stats_parser.add_argument('archive', help='压缩文件[内部路径]')
    
    # decompile命令
    decompile_parser = subparsers.add_parser('decompile', help='反编译JAR/APK/DEX/CLASS文件')
    decompile_parser.add_argument('archive', help='Java/APK文件')
    decompile_parser.add_argument('-d', '--output-dir', help='输出目录')
    decompile_parser.add_argument('--decompiler', default='auto', 
                                 choices=['auto', 'jadx', 'cfr', 'fernflower'],
                                 help='指定反编译工具')
    decompile_parser.add_argument('--verbose', action='store_true', help='详细输出')
    
    return parser


def main():
    """主函数"""
    parser = create_parser()
    args = parser.parse_args()
    
    # 禁用颜色
    if args.no_color:
        Colors.disable()
    
    # 全局选项
    if args.formats:
        DZipCore.show_formats()
        return
    
    if args.decompilers:
        DZipCore.show_decompilers()
        return
    
    # 如果没有指定命令，显示帮助
    if not args.command:
        parser.print_help()
        return
    
    # 分离压缩包路径和内部路径（适用于需要内部路径的命令）
    archive_path = args.archive
    filter_path = None
    
    # 检查是否需要分离内部路径
    commands_with_filter = ['info', 'tree', 'ls', 'extract', 'search', 'stats']
    if args.command in commands_with_filter and '/' in args.archive:
        if '/' in args.archive and Path(args.archive.split('/')[0]).exists():
            parts = args.archive.split('/', 1)
            archive_path = parts[0]
            if len(parts) > 1:
                filter_path = parts[1]
    
    # 验证压缩包文件是否存在（除了create命令）
    if args.command != 'create':
        if not DZipCore.validate_archive(archive_path):
            sys.exit(1)
    
    # 根据命令调用相应的处理函数
    try:
        if args.command == 'info':
            DZipCore.handle_info(archive_path, filter_path, getattr(args, 'verbose', False))
        
        elif args.command == 'tree':
            DZipCore.handle_list(archive_path, filter_path, args.max_items, args.depth)
        
        elif args.command == 'ls':
            # 排序选项
            sort_by = 'name'
            if args.time:
                sort_by = 'time'
            elif args.size:
                sort_by = 'size'
            
            DZipCore.handle_ls(
                archive_path,
                filter_path,
                args.long,
                args.human or args.long,
                args.all,
                sort_by,
                args.reverse
            )
        
        elif args.command in ['extract', 'x']:
            if not DZipCore.handle_extract(archive_path, args.directory, filter_path, args.flatten):
                sys.exit(1)
        
        elif args.command in ['create', 'c']:
            if not DZipCore.handle_create(args.archive, args.sources, args.compress_level, args.password):
                sys.exit(1)
        
        elif args.command == 'preview':
            if not DZipCore.handle_preview(archive_path, args.file, args.lines):
                sys.exit(1)
        
        elif args.command == 'search':
            # 确定搜索类型
            search_name = args.name
            search_content = args.content
            # 如果未指定，默认同时搜索名称和内容
            if not search_name and not search_content:
                search_name = True
                search_content = True
            
            if not DZipCore.handle_search(archive_path, args.pattern, filter_path,
                                         search_name, search_content, args.ignore_case):
                sys.exit(1)
        
        elif args.command == 'stats':
            if not DZipCore.handle_stats(archive_path, filter_path):
                sys.exit(1)
        
        elif args.command == 'decompile':
            output_dir = args.output_dir
            if not output_dir:
                output_dir = f"{Path(archive_path).stem}_decompiled"
            
            if not DZipCore.handle_decompile(archive_path, output_dir, args.decompiler, args.verbose):
                sys.exit(1)
        
        else:
            print(f"{Colors.RED}错误: 未知命令: {args.command}{Colors.RESET}")
            parser.print_help()
            sys.exit(1)
    
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}操作已取消{Colors.RESET}")
        sys.exit(0)
    except Exception as e:
        print(f"{Colors.RED}错误: {e}{Colors.RESET}")
        sys.exit(1)


if __name__ == '__main__':
    main()