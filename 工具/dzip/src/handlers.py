"""
压缩文件处理器模块
"""

import os
import zipfile
import tarfile
import datetime
from pathlib import Path
from typing import List, Dict, Optional
from .formats import FormatDetector
from .apk import APKParser
from .models import ArchiveEntry
from .utils import human_readable_size


class ArchiveHandler:
    """压缩文件处理器"""
    
    @staticmethod
    def get_info(filename: str) -> Dict:
        """获取压缩包信息"""
        primary, secondary, format_info = FormatDetector.detect(filename)
        
        info = {
            'path': filename,
            'name': Path(filename).name,
            'primary_format': primary,
            'secondary_format': secondary,
            'description': format_info['description'],
            'size': format_info['size'],
            'human_size': human_readable_size(format_info['size']),
            'is_archive': format_info['is_archive'],
            'is_compressed': format_info['is_compressed'],
            'file_count': 0,
            'total_size': 0,
            'total_compressed_size': 0,
            'compression_ratio': 0,
            'is_encrypted': False,
            'has_comment': False,
            'comment': '',
            'extra_info': {},
            'capabilities': []
        }
        
        # 确定支持的能力
        if primary in ['zip', 'jar', 'apk', 'ipa', 'epub', 'odt']:
            info['capabilities'] = ['detect', 'list', 'extract', 'create', 'preview']
        elif primary in ['tar', 'tar.gz', 'tar.bz2', 'tar.xz', 'tar.zst', 'tar.lz4', 'tar.lzma', 'tar.lzo']:
            info['capabilities'] = ['detect', 'list', 'extract', 'create']
        elif primary == 'rar':
            info['capabilities'] = ['detect', 'list', 'extract']  # 需要rarfile
        elif primary == '7z':
            info['capabilities'] = ['detect', 'list', 'extract']  # 需要py7zr
        elif format_info['is_archive']:
            info['capabilities'] = ['detect']
        else:
            info['capabilities'] = ['detect']
        
        try:
            if primary in ['zip', 'jar', 'apk', 'ipa', 'epub', 'odt']:
                with zipfile.ZipFile(filename, 'r') as zf:
                    info['file_count'] = len(zf.namelist())
                    
                    total_size = 0
                    total_compressed = 0
                    for file_info in zf.infolist():
                        total_size += file_info.file_size
                        total_compressed += file_info.compress_size
                    
                    info['total_size'] = total_size
                    info['total_compressed_size'] = total_compressed
                    info['is_encrypted'] = any(f.flag_bits & 0x1 for f in zf.infolist())
                    info['has_comment'] = bool(zf.comment)
                    info['comment'] = zf.comment.decode('utf-8', errors='ignore')[:500]
                    
                    if total_size > 0:
                        info['compression_ratio'] = (1 - total_compressed / total_size) * 100
                    
                    # APK额外信息
                    if secondary == 'apk':
                        info['extra_info'] = APKParser.analyze_apk(filename)
            
            elif primary in ['tar', 'tar.gz', 'tar.bz2', 'tar.xz', 'tar.zst', 'tar.lz4', 'tar.lzma', 'tar.lzo']:
                mode = 'r'
                if 'gz' in primary:
                    mode = 'r:gz'
                elif 'bz2' in primary:
                    mode = 'r:bz2'
                elif 'xz' in primary:
                    mode = 'r:xz'
                elif 'zst' in primary:
                    mode = 'r:zst'
                elif 'lz4' in primary:
                    mode = 'r:lz4'
                elif 'lzma' in primary:
                    mode = 'r:xz'  # lzma使用xz模式
                elif 'lzo' in primary:
                    mode = 'r:lzo'
                
                with tarfile.open(filename, mode) as tf:
                    members = tf.getmembers()
                    info['file_count'] = len(members)
                    info['total_size'] = sum(m.size for m in members if m.isfile())
            
            elif primary == 'rar':
                try:
                    import rarfile
                    with rarfile.RarFile(filename, 'r') as rf:
                        info['file_count'] = len(rf.infolist())
                        info['total_size'] = sum(f.file_size for f in rf.infolist())
                        info['is_encrypted'] = rf.needs_password()
                        info['comment'] = rf.comment
                except ImportError:
                    print(f"注意: 需要 rarfile 库来获取 RAR 格式的详细信息")
                    print("请安装: pip install rarfile")
                except Exception as e:
                    print(f"读取 RAR 文件信息失败: {e}")
            
            elif primary == '7z':
                try:
                    import py7zr
                    with py7zr.SevenZipFile(filename, 'r') as sz:
                        files = sz.list()
                        info['file_count'] = len(files)
                        info['total_size'] = sum(f.uncompressed for f in files)
                except ImportError:
                    print(f"注意: 需要 py7zr 库来获取 7z 格式的详细信息")
                    print("请安装: pip install py7zr")
                except Exception as e:
                    print(f"读取 7z 文件信息失败: {e}")
        
        except Exception as e:
            pass
        
        return info
    
    @staticmethod
    def list_entries(filename: str, filter_path: str = None) -> List[ArchiveEntry]:
        """列出压缩包内容"""
        entries = []
        primary, secondary, _ = FormatDetector.detect(filename)
        
        # 检查格式支持
        supported_formats = ['zip', 'jar', 'apk', 'ipa', 'epub', 'odt',
                           'tar', 'tar.gz', 'tar.bz2', 'tar.xz',
                           'tar.zst', 'tar.lz4', 'tar.lzma', 'tar.lzo',
                           'rar', '7z']  # rar和7z需要额外库
        
        if primary not in supported_formats:
            print(f"警告: 格式 '{primary}' 不支持文件列表操作")
            return entries
        
        try:
            if primary in ['zip', 'jar', 'apk', 'ipa', 'epub', 'odt']:
                with zipfile.ZipFile(filename, 'r') as zf:
                    for info in zf.infolist():
                        if filter_path and not info.filename.startswith(filter_path.rstrip('/')):
                            continue
                        
                        # 解析外部属性获取权限
                        permissions = None
                        if info.external_attr:
                            permissions = info.external_attr >> 16
                        
                        # 解析时间
                        timestamp = None
                        if info.date_time:
                            try:
                                dt = datetime.datetime(*info.date_time)
                                timestamp = dt.timestamp()
                            except:
                                pass
                        
                        entry = ArchiveEntry(
                            name=info.filename,
                            size=info.file_size,
                            compressed_size=info.compress_size,
                            is_dir=info.filename.endswith('/'),
                            is_symlink=False,
                            permissions=permissions,
                            timestamp=timestamp,
                            extra_info={'comment': info.comment.decode('utf-8', errors='ignore') if info.comment else ''}
                        )
                        entries.append(entry)
            
            elif primary in ['tar', 'tar.gz', 'tar.bz2', 'tar.xz', 'tar.zst', 'tar.lz4', 'tar.lzma', 'tar.lzo']:
                mode = 'r'
                if 'gz' in primary:
                    mode = 'r:gz'
                elif 'bz2' in primary:
                    mode = 'r:bz2'
                elif 'xz' in primary:
                    mode = 'r:xz'
                elif 'zst' in primary:
                    mode = 'r:zst'
                elif 'lz4' in primary:
                    mode = 'r:lz4'
                elif 'lzma' in primary:
                    mode = 'r:xz'  # lzma使用xz模式
                elif 'lzo' in primary:
                    mode = 'r:lzo'
                
                with tarfile.open(filename, mode) as tf:
                    for member in tf.getmembers():
                        if filter_path and not member.name.startswith(filter_path.rstrip('/')):
                            continue
                        
                        entry = ArchiveEntry(
                            name=member.name,
                            size=member.size if member.isfile() else 0,
                            compressed_size=member.size if member.isfile() else 0,
                            is_dir=member.isdir(),
                            is_symlink=member.issym(),
                            permissions=member.mode if hasattr(member, 'mode') else None,
                            timestamp=member.mtime if hasattr(member, 'mtime') else None,
                            extra_info={}
                        )
                        entries.append(entry)
            
            elif primary == 'rar':
                try:
                    import rarfile
                    with rarfile.RarFile(filename, 'r') as rf:
                        for info in rf.infolist():
                            if filter_path and not info.filename.startswith(filter_path.rstrip('/')):
                                continue
                            
                            entry = ArchiveEntry(
                                name=info.filename,
                                size=info.file_size,
                                compressed_size=info.compress_size,
                                is_dir=info.isdir(),
                                is_symlink=False,
                                permissions=info.mode if hasattr(info, 'mode') else None,
                                timestamp=info.mtime if hasattr(info, 'mtime') else None,
                                extra_info={}
                            )
                            entries.append(entry)
                except ImportError:
                    print(f"错误: 需要 rarfile 库来处理 RAR 格式")
                    print("请安装: pip install rarfile")
                except Exception as e:
                    print(f"读取 RAR 文件失败: {e}")
            
            elif primary == '7z':
                try:
                    import py7zr
                    with py7zr.SevenZipFile(filename, 'r') as sz:
                        for info in sz.list():
                            if filter_path and not info.filename.startswith(filter_path.rstrip('/')):
                                continue
                            
                            entry = ArchiveEntry(
                                name=info.filename,
                                size=info.uncompressed,
                                compressed_size=info.compressed,
                                is_dir=info.is_directory,
                                is_symlink=False,
                                permissions=None,
                                timestamp=info.creationtime.timestamp() if hasattr(info, 'creationtime') else None,
                                extra_info={}
                            )
                            entries.append(entry)
                except ImportError:
                    print(f"错误: 需要 py7zr 库来处理 7z 格式")
                    print("请安装: pip install py7zr")
                except Exception as e:
                    print(f"读取 7z 文件失败: {e}")
        
        except Exception as e:
            print(f"警告: 读取文件列表失败: {e}")
        
        return entries
    
    @staticmethod
    def extract(filename: str, output_dir: str = ".", filter_path: str = None,
                flatten: bool = False) -> bool:
        """解压文件"""
        primary, secondary, _ = FormatDetector.detect(filename)
        
        # 检查格式支持
        supported_formats = ['zip', 'jar', 'apk', 'ipa', 'epub', 'odt', 
                           'tar', 'tar.gz', 'tar.bz2', 'tar.xz',
                           'tar.zst', 'tar.lz4', 'tar.lzma', 'tar.lzo']
        
        if primary not in supported_formats:
            print(f"错误: 格式 '{primary}' 不支持解压操作")
            print(f"当前仅支持以下格式的解压: {', '.join(supported_formats)}")
            
            # 提供建议
            if primary == 'rar':
                print("提示: 安装 rarfile 库以支持 RAR 格式: pip install rarfile")
            elif primary == '7z':
                print("提示: 安装 py7zr 库以支持 7z 格式: pip install py7zr")
            elif primary in ['iso', 'dmg', 'vhd', 'vmdk']:
                print(f"提示: '{primary}' 是磁盘映像格式，请使用专用工具挂载或提取")
            else:
                print(f"提示: '{primary}' 是仅检测支持的格式，请使用专用工具处理")
            return False
        
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        try:
            if primary in ['zip', 'jar', 'apk', 'ipa', 'epub', 'odt']:
                with zipfile.ZipFile(filename, 'r') as zf:
                    if filter_path:
                        for member in zf.infolist():
                            if member.filename.startswith(filter_path.rstrip('/')):
                                if flatten and not member.filename.endswith('/'):
                                    target_path = output_path / Path(member.filename).name
                                else:
                                    target_path = output_path / member.filename
                                
                                target_path.parent.mkdir(parents=True, exist_ok=True)
                                
                                if not member.filename.endswith('/'):
                                    with open(target_path, 'wb') as f:
                                        f.write(zf.read(member))
                                else:
                                    target_path.mkdir(exist_ok=True)
                    else:
                        zf.extractall(output_dir)
                return True
            
            elif primary in ['tar', 'tar.gz', 'tar.bz2', 'tar.xz', 'tar.zst', 'tar.lz4', 'tar.lzma', 'tar.lzo']:
                mode = 'r'
                if 'gz' in primary:
                    mode = 'r:gz'
                elif 'bz2' in primary:
                    mode = 'r:bz2'
                elif 'xz' in primary:
                    mode = 'r:xz'
                elif 'zst' in primary:
                    mode = 'r:zst'
                elif 'lz4' in primary:
                    mode = 'r:lz4'
                elif 'lzma' in primary:
                    mode = 'r:xz'  # lzma使用xz模式
                elif 'lzo' in primary:
                    mode = 'r:lzo'
                
                with tarfile.open(filename, mode) as tf:
                    if filter_path:
                        members = [m for m in tf.getmembers() 
                                  if m.name.startswith(filter_path.rstrip('/'))]
                        
                        for member in members:
                            if flatten:
                                member.name = Path(member.name).name
                            tf.extract(member, output_dir)
                    else:
                        tf.extractall(output_dir)
                return True
            
            else:
                print(f"错误: 不支持的文件格式: {primary}")
                return False
        
        except Exception as e:
            print(f"解压失败: {e}")
            return False
    
    @staticmethod
    def create_archive(archive_path: str, source_paths: List[str], 
                      compress_level: int = 6, password: Optional[str] = None) -> bool:
        """创建压缩包
        
        Args:
            archive_path: 压缩包路径
            source_paths: 源文件/目录路径列表
            compress_level: 压缩级别 (0-9)
            password: 加密密码（仅ZIP支持）
        
        Returns:
            是否创建成功
        """
        archive_path = Path(archive_path)
        ext = archive_path.suffix.lower()
        
        try:
            # ZIP格式
            if ext in ['.zip', '.jar', '.apk', '.epub', '.odt']:
                with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as zf:
                    # 设置压缩级别
                    zf.compression = zipfile.ZIP_DEFLATED
                    
                    # 添加文件
                    for source in source_paths:
                        source_path = Path(source)
                        if source_path.is_file():
                            # 添加单个文件
                            zf.write(source_path, source_path.name)
                        elif source_path.is_dir():
                            # 递归添加目录
                            for root, dirs, files in os.walk(source_path):
                                for file in files:
                                    file_path = Path(root) / file
                                    arcname = file_path.relative_to(source_path.parent if source_path.parent != source_path else source_path)
                                    zf.write(file_path, arcname)
                
                return True
            
            # TAR格式
            elif ext in ['.tar', '.tar.gz', '.tgz', '.tar.bz2', '.tbz2', '.tar.xz', '.txz']:
                # 确定压缩模式
                mode = 'w'
                if ext in ['.tar.gz', '.tgz']:
                    mode = 'w:gz'
                elif ext in ['.tar.bz2', '.tbz2']:
                    mode = 'w:bz2'
                elif ext in ['.tar.xz', '.txz']:
                    mode = 'w:xz'
                
                with tarfile.open(archive_path, mode) as tf:
                    for source in source_paths:
                        source_path = Path(source)
                        if source_path.is_file():
                            tf.add(source_path, source_path.name)
                        elif source_path.is_dir():
                            tf.add(source_path, source_path.name, recursive=True)
                
                return True
            
            else:
                print(f"错误: 不支持创建的压缩格式: {ext}")
                return False
        
        except Exception as e:
            print(f"创建压缩包失败: {e}")
            return False
    
    @staticmethod
    def preview_file(archive_path: str, file_path: str, lines: int = 10) -> Optional[str]:
        """预览压缩包内文本文件内容
        
        Args:
            archive_path: 压缩包路径
            file_path: 压缩包内文件路径
            lines: 要显示的行数
        
        Returns:
            文件内容字符串，如果失败则返回None
        """
        primary, secondary, _ = FormatDetector.detect(archive_path)
        
        try:
            if primary in ['zip', 'jar', 'apk', 'ipa', 'epub', 'odt']:
                with zipfile.ZipFile(archive_path, 'r') as zf:
                    # 查找文件
                    target_file = None
                    for name in zf.namelist():
                        if name == file_path or name.startswith(file_path.rstrip('/')):
                            target_file = name
                            break
                    
                    if not target_file:
                        print(f"错误: 压缩包内未找到文件: {file_path}")
                        return None
                    
                    # 读取文件内容
                    with zf.open(target_file) as f:
                        content = f.read()
                        
                    # 尝试解码为文本
                    try:
                        text = content.decode('utf-8')
                    except UnicodeDecodeError:
                        try:
                            text = content.decode('gbk')
                        except UnicodeDecodeError:
                            print(f"警告: 文件不是文本格式或编码无法识别")
                            return None
                    
                    # 返回前N行
                    lines_list = text.splitlines()[:lines]
                    return '\n'.join(lines_list)
            
            elif primary in ['tar', 'tar.gz', 'tar.bz2', 'tar.xz', 'tar.zst', 'tar.lz4', 'tar.lzma', 'tar.lzo']:
                mode = 'r'
                if 'gz' in primary:
                    mode = 'r:gz'
                elif 'bz2' in primary:
                    mode = 'r:bz2'
                elif 'xz' in primary:
                    mode = 'r:xz'
                elif 'zst' in primary:
                    mode = 'r:zst'
                elif 'lz4' in primary:
                    mode = 'r:lz4'
                elif 'lzma' in primary:
                    mode = 'r:xz'  # lzma使用xz模式
                elif 'lzo' in primary:
                    mode = 'r:lzo'
                
                with tarfile.open(archive_path, mode) as tf:
                    # 查找文件
                    target_member = None
                    for member in tf.getmembers():
                        if member.name == file_path or member.name.startswith(file_path.rstrip('/')):
                            target_member = member
                            break
                    
                    if not target_member:
                        print(f"错误: 压缩包内未找到文件: {file_path}")
                        return None
                    
                    # 读取文件内容
                    f = tf.extractfile(target_member)
                    if not f:
                        print(f"错误: 无法读取文件: {file_path}")
                        return None
                    
                    content = f.read()
                    
                    # 尝试解码为文本
                    try:
                        text = content.decode('utf-8')
                    except UnicodeDecodeError:
                        try:
                            text = content.decode('gbk')
                        except UnicodeDecodeError:
                            print(f"警告: 文件不是文本格式或编码无法识别")
                            return None
                    
                    # 返回前N行
                    lines_list = text.splitlines()[:lines]
                    return '\n'.join(lines_list)
            
            else:
                print(f"错误: 不支持预览的压缩格式: {primary}")
                return None
        
        except Exception as e:
            print(f"预览文件失败: {e}")
            return None