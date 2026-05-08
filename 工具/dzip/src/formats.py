"""
格式检测器模块
"""

import os
import struct
from pathlib import Path
from typing import Tuple, Dict


class FormatDetector:
    """高级格式检测器"""
    
    # 文件头签名
    SIGNATURES = {
        # ZIP系列
        b'PK\x03\x04': ('zip', 'ZIP档案'),
        b'PK\x05\x06': ('zip', 'ZIP空档案'),
        b'PK\x07\x08': ('zip', 'ZIP分卷档案'),
        
        # RAR系列
        b'Rar!': ('rar', 'RAR档案v4'),
        b'\x52\x61\x72\x21\x1A\x07\x00': ('rar', 'RAR档案v5'),
        
        # 7-Zip
        b'7z\xBC\xAF\x27\x1C': ('7z', '7-Zip档案'),
        b'\x37\x7A\xBC\xAF\x27\x1C': ('7z', '7-Zip档案'),
        
        # GZIP/BZIP2/XZ系列
        b'\x1f\x8b': ('gzip', 'GZIP压缩文件'),
        b'BZh': ('bzip2', 'BZIP2压缩文件'),
        b'\xFD7zXZ\x00': ('xz', 'XZ压缩文件'),
        
        # LZ系列
        b'\x5D\x00\x00': ('lzma', 'LZMA压缩文件'),
        b'\x4C\x5A\x49\x50': ('lzip', 'LZIP压缩文件'),
        b'\x28\xB5\x2F\xFD': ('zstd', 'ZSTD压缩文件'),
        b'\x04\x22\x4D\x18': ('lz4', 'LZ4压缩文件'),
        b'\x02\x21\x4C\x18': ('l4', 'LZ4压缩文件'),
        b'\x1F\x9D': ('compress', 'Unix压缩文件'),
        b'\x1F\xA0': ('compress', 'Unix压缩文件'),
        
        # ARJ系列
        b'\x60\xEA': ('arj', 'ARJ档案'),
        
        # CAB系列
        b'MSCF': ('cab', '微软CAB档案'),
        
        # Unix归档
        b'!<arch>': ('ar', 'Unix档案'),
        b'<ar>': ('deb', 'Debian包'),
        
        # RPM包
        b'\xed\xab\xee\xdb': ('rpm', 'RPM包'),
        
        # LZH/LHA压缩格式
        b'-lh0-': ('lzh', 'LZH压缩档案'),
        b'-lh1-': ('lzh', 'LZH压缩档案'),
        b'-lh2-': ('lzh', 'LZH压缩档案'),
        b'-lh3-': ('lzh', 'LZH压缩档案'),
        b'-lh4-': ('lzh', 'LZH压缩档案'),
        b'-lh5-': ('lzh', 'LZH压缩档案'),
        b'-lh6-': ('lzh', 'LZH压缩档案'),
        b'-lh7-': ('lzh', 'LZH压缩档案'),
        b'-lhd-': ('lzh', 'LZH目录'),
        b'-lzs-': ('lzs', 'LZS压缩档案'),
        b'-lz4-': ('lz4', 'LZ4压缩档案'),
        
        # ARC压缩格式
        b'\x1A\x0A': ('arc', 'ARC压缩档案'),
        b'\x1A\x0B': ('arc', 'ARC压缩档案'),
        b'\x1A\x0C': ('arc', 'ARC压缩档案'),
        
        # PAK格式
        b'PACK': ('pak', 'PAK档案'),
        b'\x1A\x0D': ('pak', 'Quake PAK档案'),
        
        # Z格式
        b'\x1F\x9D': ('z', 'Unix压缩文件Z'),
        b'\x1F\xA0': ('z', 'Unix压缩文件Z'),
        
        # UUE/XXE编码文件
        b'begin ': ('uue', 'UUE编码文件'),
        b'begin-base64 ': ('b64', 'Base64编码文件'),
        b'xxencode ': ('xxe', 'XXE编码文件'),
        
        # B1压缩格式
        b'B1\x00\x00': ('b1', 'B1压缩档案'),
        
        # ALZ压缩格式
        b'ALZ\x00': ('alz', 'ALZ压缩档案'),
        
        # EGG压缩格式
        b'EGG\x00': ('egg', 'EGG压缩档案'),
        
        # ZPAQ压缩格式
        b'zPQ\x01': ('zpaq', 'ZPAQ压缩档案'),
        
        # LZX压缩格式
        b'LZX\x00': ('lzx', 'LZX压缩档案'),
        
        # SZ压缩格式
        b'SZ\x00\x00': ('sz', 'SZ压缩档案'),
        
        # UHA压缩格式
        b'UHA\x00': ('uha', 'UHA压缩档案'),
        
        # RZ压缩格式
        b'RZ\x00\x00': ('rz', 'RZ压缩档案'),
        
        # SFX自解压文件
        b'MZ': ('sfx', 'Windows自解压文件'),
        b'\x4D\x5A': ('sfx', 'Windows自解压文件'),
        
        # ZOO压缩格式
        b'\xDC\xDC': ('zoo', 'ZOO压缩档案'),
        
        # UCA压缩格式
        b'UCA\x00': ('uca', 'UCA压缩档案'),
        
        # ACE压缩格式
        b'**ACE**': ('ace', 'ACE压缩档案'),
        b'\x2A\x2A\x41\x43\x45\x2A\x2A': ('ace', 'ACE压缩档案'),
        
        # ZOO压缩格式（另一种）
        b'ZOO\x00': ('zoo', 'ZOO压缩档案'),
        
        # LZO压缩格式
        b'\x89\x4C\x5A\x4F\x00\x0D\x0A\x1A\x0A': ('lzo', 'LZO压缩文件'),
        
        # PMD压缩格式
        b'PMD\x00': ('pmd', 'PMD压缩档案'),
        
        # Z压缩格式（另一种）
        b'\x1F\x9E': ('z', 'Unix压缩文件Z'),
        
        # BZ压缩格式
        b'BZ\x00': ('bz', 'BZ压缩文件'),
        
        # 光盘映像格式
        b'\x01\xCD\x01\xCD': ('iso', 'ISO 9660光盘映像'),
        b'\x43\x44\x30\x30\x31': ('iso', 'ISO 9660光盘映像'),
        b'\x45\x52\x02\x00\x00\x00': ('iso', 'UDF光盘映像'),
        b'\x4E\x52\x47\x00': ('nrg', 'Nero光盘映像'),
        b'\x4D\x43\x45\x00': ('mdf', 'Alcohol 120%光盘映像'),
        b'\x42\x41\x4B\x00': ('bak', '光盘备份文件'),
        
        # 磁盘映像格式
        b'\x45\x52\x02\x00\x00\x00': ('dmg', '苹果磁盘映像'),
        b'\x6B\x6F\x6C\x79': ('dmg', '苹果磁盘映像'),
        b'\x78\x01\x73\x0D\x62\x62\x60': ('dmg', '苹果磁盘映像'),
        
        # IMG磁盘映像
        b'\xEB\x3C\x90': ('img', '磁盘映像'),
        b'\xFA\x90\x90': ('img', '磁盘映像'),
        
        # VHD/VMDK虚拟磁盘
        b'conectix': ('vhd', '虚拟硬盘'),
        b'KDMV': ('vmdk', 'VMware虚拟磁盘'),
        
        # 媒体格式（保持原有）
        b'\x1A\x45\xDF\xA3': ('mkv', 'Matroska媒体'),
        b'ID3': ('mp3', 'MP3音频'),
        b'\xFF\xFB': ('mp3', 'MP3音频'),
        b'\x49\x44\x33': ('mp3', 'MP3音频'),
        b'ftyp': ('mp4', 'MP4视频'),
        b'BM': ('bmp', 'BMP图像'),
        b'GIF': ('gif', 'GIF图像'),
        b'\x89PNG\r\n\x1a\n': ('png', 'PNG图像'),
        b'\xFF\xD8\xFF': ('jpg', 'JPEG图像'),
        b'%PDF': ('pdf', 'PDF文档'),
        b'\x00\x00\x01\xBA': ('mpeg', 'MPEG视频'),
        b'\x00\x00\x01\xB3': ('mpeg', 'MPEG视频'),
        b'II\x2A\x00': ('tiff', 'TIFF图像'),
        b'MM\x00\x2A': ('tiff', 'TIFF图像'),
        b'RIFF': ('avi', 'AVI视频'),
        
        # 可执行文件格式
        b'\xCA\xFE\xBA\xBE': ('class', 'Java类文件'),
        b'\xFE\xED\xFA\xCE': ('macho', 'Mach-O可执行文件'),
        b'\xFE\xED\xFA\xCF': ('macho', 'Mach-O 64位'),
        b'\xCE\xFA\xED\xFE': ('macho', 'Mach-O小端'),
        b'\xCF\xFA\xED\xFE': ('macho', 'Mach-O 64位小端'),
        b'MZ': ('exe', 'Windows可执行文件'),
        b'\x4D\x5A': ('exe', 'Windows可执行文件'),
        b'\x7FELF': ('elf', 'ELF可执行文件'),
        b'#!': ('script', '脚本文件'),
        
        # 文档格式
        b'{\\rtf': ('rtf', '富文本格式'),
        b'<!DOCTYPE': ('html', 'HTML文档'),
        b'<html': ('html', 'HTML文档'),
        b'<?xml': ('xml', 'XML文档'),
        b'---': ('yaml', 'YAML文档'),
        b'# ': ('yaml', 'YAML文档'),
        b'{': ('json', 'JSON文档'),
        b'[': ('json', 'JSON文档'),
        b'#!': ('script', '脚本文件'),
        
        # 数据库格式
        b'SQLite format 3': ('sqlite', 'SQLite数据库'),
        b'\x53\x51\x4C\x69\x74\x65\x20\x66\x6F\x72\x6D\x61\x74\x20\x33\x00': ('sqlite', 'SQLite数据库'),
        
        # 更多压缩格式签名
        b'\x00\x00\x00\x00\x00\x00\x00\x00': ('lzf', 'LZF压缩数据'),
        b'\x89LZO\x00\x0D\x0A\x1A\x0A': ('lzop', 'LZOP压缩文件'),
        b'\x78\x01': ('zlib', 'zlib压缩数据'),
        b'\x78\x9C': ('zlib', 'zlib压缩数据'),
        b'\x78\xDA': ('zlib', 'zlib压缩数据'),
        b'MSWIM\x00\x00\x00': ('wim', 'Windows映像'),
        b'\x4D\x53\x57\x49\x4D\x00\x00\x00': ('wim', 'Windows映像'),
        b'\x50\x4B\x47\x00': ('pkg', '软件包文件'),
        b'\x50\x41\x58': ('pax', 'PAX归档'),
        b'#! /bin/sh': ('shar', 'Shell归档'),
        b'#! /bin/bash': ('shar', 'Shell归档'),
        
        # 种子文件
        b'd8:announce': ('torrent', 'BitTorrent种子'),
        b'd10:created': ('torrent', 'BitTorrent种子'),
    }
    
    # 扩展名映射
    EXT_MAP = {
        # ZIP系列
        '.zip': ('zip', 'ZIP档案', True),
        '.jar': ('jar', 'Java档案', True),
        '.war': ('jar', 'Web应用档案', True),
        '.ear': ('jar', '企业应用档案', True),
        '.apk': ('apk', 'Android应用', True),
        '.ipa': ('ipa', 'iOS应用', True),
        '.xpi': ('xpi', 'Firefox扩展', True),
        '.crx': ('crx', 'Chrome扩展', True),
        '.docx': ('docx', 'Word文档', True),
        '.xlsx': ('xlsx', 'Excel文档', True),
        '.pptx': ('pptx', 'PowerPoint文档', True),
        '.odt': ('odt', 'OpenDocument文本', True),
        '.ods': ('ods', 'OpenDocument表格', True),
        '.odp': ('odp', 'OpenDocument演示', True),
        '.epub': ('epub', '电子书', True),
        
        # RAR系列
        '.rar': ('rar', 'RAR档案', True),
        '.rev': ('rev', 'RAR恢复卷', True),
        '.r00': ('rar', 'RAR分卷', True),
        '.r01': ('rar', 'RAR分卷', True),
        '.r99': ('rar', 'RAR分卷', True),
        
        # 7-Zip系列
        '.7z': ('7z', '7-Zip档案', True),
        '.7z.001': ('7z', '7-Zip分卷', True),
        
        # TAR系列
        '.tar': ('tar', 'TAR档案', True),
        '.tar.gz': ('tar.gz', 'GZIP压缩TAR', True),
        '.tgz': ('tar.gz', 'GZIP压缩TAR', True),
        '.tar.bz2': ('tar.bz2', 'BZIP2压缩TAR', True),
        '.tbz2': ('tar.bz2', 'BZIP2压缩TAR', True),
        '.tbz': ('tar.bz2', 'BZIP2压缩TAR', True),
        '.tar.xz': ('tar.xz', 'XZ压缩TAR', True),
        '.txz': ('tar.xz', 'XZ压缩TAR', True),
        '.tar.zst': ('tar.zst', 'ZSTD压缩TAR', True),
        '.tzst': ('tar.zst', 'ZSTD压缩TAR', True),
        '.tar.lz4': ('tar.lz4', 'LZ4压缩TAR', True),
        '.tlz4': ('tar.lz4', 'LZ4压缩TAR', True),
        '.tar.lzma': ('tar.lzma', 'LZMA压缩TAR', True),
        '.tlzma': ('tar.lzma', 'LZMA压缩TAR', True),
        '.tar.lzo': ('tar.lzo', 'LZO压缩TAR', True),
        '.tzo': ('tar.lzo', 'LZO压缩TAR', True),
        
        # GZIP/BZIP2/XZ系列
        '.gz': ('gzip', 'GZIP压缩', True),
        '.bz2': ('bzip2', 'BZIP2压缩', True),
        '.xz': ('xz', 'XZ压缩', True),
        '.zst': ('zstd', 'ZSTD压缩', True),
        '.lz4': ('lz4', 'LZ4压缩', True),
        '.lzma': ('lzma', 'LZMA压缩', True),
        '.lzo': ('lzo', 'LZO压缩', True),
        '.lzip': ('lzip', 'LZIP压缩', True),
        '.lz': ('lzip', 'LZIP压缩', True),
        
        # ARJ系列
        '.arj': ('arj', 'ARJ档案', True),
        '.a01': ('arj', 'ARJ分卷', True),
        '.a99': ('arj', 'ARJ分卷', True),
        
        # CAB系列
        '.cab': ('cab', 'CAB档案', True),
        
        # LZH/LHA系列
        '.lzh': ('lzh', 'LZH压缩档案', True),
        '.lha': ('lzh', 'LZH压缩档案', True),
        
        # ARC系列
        '.arc': ('arc', 'ARC压缩档案', True),
        
        # PAK系列
        '.pak': ('pak', 'PAK档案', True),
        
        # Z系列
        '.z': ('z', 'Unix压缩文件Z', True),
        '.Z': ('z', 'Unix压缩文件Z', True),
        
        # UUE/XXE系列
        '.uue': ('uue', 'UUE编码文件', True),
        '.b64': ('b64', 'Base64编码文件', True),
        '.xxe': ('xxe', 'XXE编码文件', True),
        
        # B1系列
        '.b1': ('b1', 'B1压缩档案', True),
        
        # ALZ系列
        '.alz': ('alz', 'ALZ压缩档案', True),
        
        # EGG系列
        '.egg': ('egg', 'EGG压缩档案', True),
        
        # ZPAQ系列
        '.zpaq': ('zpaq', 'ZPAQ压缩档案', True),
        
        # LZX系列
        '.lzx': ('lzx', 'LZX压缩档案', True),
        
        # SZ系列
        '.sz': ('sz', 'SZ压缩档案', True),
        
        # UHA系列
        '.uha': ('uha', 'UHA压缩档案', True),
        
        # RZ系列
        '.rz': ('rz', 'RZ压缩档案', True),
        
        # SFX系列
        '.sfx': ('sfx', '自解压文件', True),
        '.exe': ('sfx', '自解压文件', True),
        
        # ZOO系列
        '.zoo': ('zoo', 'ZOO压缩档案', True),
        
        # UCA系列
        '.uca': ('uca', 'UCA压缩档案', True),
        
        # ACE系列
        '.ace': ('ace', 'ACE压缩档案', True),
        
        # LZO系列
        '.lzo': ('lzo', 'LZO压缩文件', True),
        
        # PMD系列
        '.pmd': ('pmd', 'PMD压缩档案', True),
        
        # BZ系列
        '.bz': ('bz', 'BZ压缩文件', True),
        
        # CPIO系列
        '.cpio': ('cpio', 'CPIO档案', True),
        
        # DEB/RPM系列
        '.deb': ('deb', 'Debian包', True),
        '.rpm': ('rpm', 'RPM包', True),
        
        # 光盘映像系列
        '.iso': ('iso', 'ISO光盘映像', True),
        '.nrg': ('nrg', 'Nero光盘映像', True),
        '.mdf': ('mdf', 'Alcohol光盘映像', True),
        '.mds': ('mds', 'Alcohol光盘映像', True),
        '.ccd': ('ccd', 'CloneCD映像', True),
        '.img': ('img', '光盘映像', True),
        '.bin': ('bin', '光盘映像', True),
        '.cue': ('cue', '光盘映像索引', True),
        '.dmg': ('dmg', '苹果磁盘映像', True),
        '.toast': ('toast', 'Toast光盘映像', True),
        '.vcd': ('vcd', '虚拟光盘', True),
        
        # 磁盘映像系列
        '.vhd': ('vhd', '虚拟硬盘', True),
        '.vhdx': ('vhdx', '虚拟硬盘扩展', True),
        '.vmdk': ('vmdk', 'VMware虚拟磁盘', True),
        '.vdi': ('vdi', 'VirtualBox虚拟磁盘', True),
        '.qcow2': ('qcow2', 'QEMU虚拟磁盘', True),
        '.hdd': ('hdd', '硬盘映像', True),
        '.hds': ('hds', '硬盘映像', True),
        
        # 文档格式（非压缩）
        '.pdf': ('pdf', 'PDF文档', False),
        '.doc': ('doc', 'Word文档', False),
        '.xls': ('xls', 'Excel文档', False),
        '.ppt': ('ppt', 'PowerPoint文档', False),
        '.rtf': ('rtf', '富文本格式', False),
        '.txt': ('txt', '文本文件', False),
        '.html': ('html', 'HTML文档', False),
        '.htm': ('htm', 'HTML文档', False),
        '.xml': ('xml', 'XML文档', False),
        '.json': ('json', 'JSON文档', False),
        '.yaml': ('yaml', 'YAML文档', False),
        '.yml': ('yml', 'YAML文档', False),
        '.csv': ('csv', 'CSV文件', False),
        '.tsv': ('tsv', 'TSV文件', False),
        '.md': ('md', 'Markdown文档', False),
        '.rst': ('rst', 'reStructuredText文档', False),
        
        # 可执行文件
        '.dll': ('dll', '动态链接库', False),
        '.so': ('so', '共享库', False),
        '.dylib': ('dylib', 'macOS动态库', False),
        '.class': ('class', 'Java类文件', False),
        '.dex': ('dex', 'Android Dex文件', False),
        '.msi': ('msi', 'Windows安装包', True),
        '.msm': ('msm', 'Windows合并模块', True),
        '.msp': ('msp', 'Windows补丁包', True),
        
        # 媒体文件
        '.mp3': ('mp3', 'MP3音频', False),
        '.mp4': ('mp4', 'MP4视频', False),
        '.avi': ('avi', 'AVI视频', False),
        '.mkv': ('mkv', 'Matroska视频', False),
        '.jpg': ('jpg', 'JPEG图像', False),
        '.jpeg': ('jpeg', 'JPEG图像', False),
        '.png': ('png', 'PNG图像', False),
        '.gif': ('gif', 'GIF图像', False),
        '.bmp': ('bmp', 'BMP图像', False),
        '.wav': ('wav', 'WAV音频', False),
        '.flac': ('flac', 'FLAC音频', False),
        '.ogg': ('ogg', 'OGG音频', False),
        '.webm': ('webm', 'WebM视频', False),
        '.flv': ('flv', 'Flash视频', False),
        '.wmv': ('wmv', 'Windows媒体视频', False),
        '.tiff': ('tiff', 'TIFF图像', False),
        '.tif': ('tif', 'TIFF图像', False),
        '.webp': ('webp', 'WebP图像', False),
        '.heic': ('heic', 'HEIC图像', False),
        '.heif': ('heif', 'HEIF图像', False),
        '.ico': ('ico', '图标文件', False),
        '.svg': ('svg', '矢量图形', False),
        '.psd': ('psd', 'Photoshop文档', False),
        '.raw': ('raw', '原始图像', False),
        
        # 数据库文件
        '.sqlite': ('sqlite', 'SQLite数据库', False),
        '.db': ('db', '数据库文件', False),
        '.db3': ('db3', '数据库文件', False),
        '.sqlitedb': ('sqlite', 'SQLite数据库', False),
        
        # 种子文件
        '.torrent': ('torrent', 'BitTorrent种子', False),
        
        # 更多压缩格式
        '.lzf': ('lzf', 'LZF压缩文件', True),
        '.lzop': ('lzop', 'LZOP压缩文件', True),
        '.zlib': ('zlib', 'zlib压缩数据', True),
        '.pkg': ('pkg', '软件包文件', True),
        '.app': ('app', '应用程序包', True),
        '.bundle': ('bundle', '捆绑包', True),
        '.pax': ('pax', 'PAX归档', True),
        '.shar': ('shar', 'Shell归档', True),
        '.wim': ('wim', 'Windows映像', True),
        '.swm': ('swm', 'Windows分卷映像', True),
        '.esd': ('esd', 'Windows电子软件下载', True),
        '.ppkg': ('ppkg', 'Windows预配包', True),
        '.appx': ('appx', 'Windows应用包', True),
        '.appxbundle': ('appxbundle', 'Windows应用捆绑包', True),
        '.msix': ('msix', 'MSIX应用包', True),
        '.msixbundle': ('msixbundle', 'MSIX应用捆绑包', True),
        '.xap': ('xap', 'Silverlight应用包', True),
        '.xpi': ('xpi', 'Firefox扩展', True),
        '.crx': ('crx', 'Chrome扩展', True),
        '.safariextz': ('safariextz', 'Safari扩展', True),
        '.oxt': ('oxt', 'OpenOffice扩展', True),
        
        # 日志/缓存文件
        '.log': ('log', '日志文件', False),
        '.cache': ('cache', '缓存文件', False),
        '.tmp': ('tmp', '临时文件', False),
        '.bak': ('bak', '备份文件', False),
    }
    
    @staticmethod
    def detect(filename: str) -> Tuple[str, str, Dict]:
        """检测文件格式并返回详细信息"""
        path = Path(filename)
        
        # 获取所有后缀并尝试匹配最长的组合
        suffixes = path.suffixes
        matched_ext = None
        matched_primary = None
        
        # 从最长组合开始尝试匹配（例如 .tar.gz 优先于 .gz）
        for i in range(len(suffixes)):
            # 构建扩展名组合（从最后一个后缀开始向前组合）
            ext_combo = ''.join(suffixes[i:]).lower()
            if ext_combo in FormatDetector.EXT_MAP:
                matched_ext = ext_combo
                matched_primary, description, is_archive = FormatDetector.EXT_MAP[ext_combo]
                break
        
        # 如果没有匹配到组合，使用最后一个后缀
        if matched_ext is None and suffixes:
            single_ext = suffixes[-1].lower()
            if single_ext in FormatDetector.EXT_MAP:
                matched_ext = single_ext
                matched_primary, description, is_archive = FormatDetector.EXT_MAP[single_ext]
        
        ext = matched_ext if matched_ext else (suffixes[-1].lower() if suffixes else '')
        
        # 初始化结果
        result = {
            'primary': 'unknown',
            'secondary': 'unknown',
            'description': '未知格式',
            'is_archive': False,
            'is_media': False,
            'is_document': False,
            'is_executable': False,
            'is_compressed': False,
            'ext': ext,
            'size': os.path.getsize(filename) if os.path.exists(filename) else 0
        }
        
        # 扩展名映射
        
        
        # 先尝试扩展名检测
        if ext in FormatDetector.EXT_MAP:
            primary, description, is_archive = FormatDetector.EXT_MAP[ext]
            result.update({
                'primary': primary,
                'secondary': primary,
                'description': description,
                'is_archive': is_archive,
                'is_compressed': is_archive,
                'is_media': ext in ['.mp3', '.mp4', '.avi', '.mkv', '.jpg', '.jpeg', '.png', '.gif', '.bmp', '.wav', '.flac', '.ogg', '.webm', '.flv', '.wmv', '.tiff', '.tif', '.webp', '.heic', '.heif', '.ico', '.svg', '.psd', '.raw'],
                'is_document': ext in ['.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', '.odt', '.ods', '.odp', '.epub', '.rtf', '.txt', '.html', '.htm', '.xml', '.json', '.yaml', '.yml', '.csv', '.tsv', '.md', '.rst'],
                'is_executable': ext in ['.exe', '.dll', '.so', '.dylib', '.class', '.dex', '.msi', '.msm', '.msp', '.pkg', '.app', '.bundle', '.appx', '.appxbundle', '.msix', '.msixbundle', '.xap'],
            })
            return result['primary'], result['secondary'], result
        
        # 尝试文件头检测
        try:
            with open(filename, 'rb') as f:
                header = f.read(32)
                
                for sig, (fmt, desc) in FormatDetector.SIGNATURES.items():
                    if header.startswith(sig):
                        result.update({
                            'primary': fmt,
                            'secondary': fmt,
                            'description': desc,
                            'is_archive': fmt in ['zip', 'rar', '7z', 'tar', 'gzip', 'bzip2', 'xz', 'zstd', 'lz4', 'lzma', 'arj', 'cab', 'deb', 'rpm', 'lzh', 'lzs', 'arc', 'pak', 'z', 'uue', 'b64', 'xxe', 'b1', 'alz', 'egg', 'zpaq', 'lzx', 'sz', 'uha', 'rz', 'sfx', 'zoo', 'uca', 'ace', 'lzo', 'pmd', 'bz', 'cpio', 'iso', 'nrg', 'mdf', 'img', 'dmg', 'vhd', 'vmdk', 'lzf', 'lzop', 'zlib', 'pkg', 'app', 'bundle', 'pax', 'shar', 'wim', 'swm', 'esd', 'ppkg', 'appx', 'appxbundle', 'msix', 'msixbundle', 'xap', 'xpi', 'crx', 'safariextz', 'oxt'],
                            'is_compressed': fmt in ['gzip', 'bzip2', 'xz', 'zstd', 'lz4', 'lzma', 'lzip', 'compress', 'z', 'lzo', 'bz', 'lzh', 'arc', 'zpaq', 'lzx', 'sz', 'uha', 'rz', 'zoo', 'uca', 'ace', 'pmd', 'lzf', 'lzop', 'zlib'],
                            'is_media': fmt in ['mp3', 'mp4', 'mkv', 'bmp', 'gif', 'png', 'jpg', 'mpeg', 'tiff', 'avi', 'wav', 'flac', 'ogg', 'webm', 'flv', 'wmv', 'webp', 'heic', 'heif', 'ico', 'svg', 'psd', 'raw'],
                            'is_document': fmt in ['pdf', 'rtf', 'html', 'xml', 'yaml', 'json'],
                            'is_executable': fmt in ['exe', 'macho', 'elf', 'class', 'sfx', 'pkg', 'app', 'bundle', 'msi', 'msm', 'msp', 'appx', 'msix'],
                        })
                        return result['primary'], result['secondary'], result
                        
        except:
            pass
        
        # 检查TAR格式
        try:
            with open(filename, 'rb') as f:
                f.seek(257)
                if f.read(5) in [b'ustar', b'GNUtar']:
                    result.update({
                        'primary': 'tar',
                        'secondary': 'tar',
                        'description': 'TAR档案',
                        'is_archive': True,
                        'is_compressed': False,
                    })
                    return result['primary'], result['secondary'], result
        except:
            pass
        
        return result['primary'], result['secondary'], result
