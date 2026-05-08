"""
APK解析器模块
提供对APK文件的基础信息提取，包括包名、版本、权限、组件等。
支持二进制 AndroidManifest.xml 的解析和文本回退。
"""

import zipfile
import re
import struct
from typing import Dict, List, Optional


class APKParser:
    """APK文件解析器"""

    @staticmethod
    def parse_android_manifest(xml_data: bytes) -> Dict:
        """
        解析二进制 AndroidManifest.xml

        :param xml_data: 原始字节数据
        :return: 包含包名、版本、权限等信息的字典
        """
        result = {
            'package': None,
            'version_code': None,
            'version_name': None,
            'min_sdk': None,
            'target_sdk': None,
            'app_name': None,
            'permissions': [],
            'activities': [],
            'services': [],
            'receivers': [],
            'providers': []
        }

        # 优先尝试二进制XML解析
        binary_result = APKParser._parse_binary_axml(xml_data)
        if any([
            binary_result['package'],
            binary_result['version_code'],
            binary_result['permissions'],
            binary_result['activities']
        ]):
            return binary_result

        # 二进制解析失败，回退到文本解析
        APKParser._fallback_text_parse(xml_data, result)
        return result

    @staticmethod
    def _parse_binary_axml(xml_data: bytes) -> Dict:
        """
        解析Android二进制XML (AXML) 格式
        重点提取字符串池中的关键信息
        """
        result = {
            'package': None,
            'version_code': None,
            'version_name': None,
            'min_sdk': None,
            'target_sdk': None,
            'app_name': None,
            'permissions': [],
            'activities': [],
            'services': [],
            'receivers': [],
            'providers': []
        }

        try:
            if len(xml_data) < 36:
                return result

            # 检查魔数 (XML Chunk Type)
            magic, file_size = struct.unpack('<HH', xml_data[:4])
            if magic != 0x0003:  # 0x0003 表示 XML 资源类型
                return result

            # 解析字符串池 (StringChunk)
            strings = APKParser._extract_string_pool(xml_data)
            if not strings:
                # 如果无法提取字符串池，尝试简单模式匹配
                APKParser._simple_pattern_match(xml_data, result)
                return result

            # 从字符串池中识别关键属性
            # 常见属性名称的标识 (在二进制中通过索引关联，这里采用启发式匹配)
            for s in strings:
                if not s:
                    continue
                # 包名识别 (包含点且类似反向域名)
                if not result['package'] and APKParser._is_package_name(s):
                    result['package'] = s

                # 版本号 (纯数字，且之前出现过 versionCode 标识)
                if s.isdigit():
                    # 暂存数字，等后续结合上下文确定
                    pass

                # 权限识别
                if s.startswith('android.permission.') or (
                        '.' in s and 'permission' in s.lower()):
                    if s not in result['permissions']:
                        result['permissions'].append(s)

                # 组件识别 (Activity/Service/Receiver/Provider)
                if s.startswith('android.intent.action.') or s.startswith('android.intent.category.'):
                    continue  # 这些不是组件名
                if '.' in s and not s.startswith('android.'):
                    # 可能是自定义组件
                    if 'Activity' in s:
                        if s not in result['activities']:
                            result['activities'].append(s)
                    elif 'Service' in s:
                        if s not in result['services']:
                            result['services'].append(s)
                    elif 'Receiver' in s:
                        if s not in result['receivers']:
                            result['receivers'].append(s)
                    elif 'Provider' in s:
                        if s not in result['providers']:
                            result['providers'].append(s)

            # 进一步精确提取版本信息 (通过搜索属性名称在字符串池中的位置)
            # 这里简化处理：寻找紧跟在 'versionCode' 字符串后面的数字
            for i, s in enumerate(strings):
                if s == 'versionCode' and i + 1 < len(strings):
                    next_str = strings[i + 1]
                    if next_str.isdigit():
                        result['version_code'] = next_str
                elif s == 'versionName' and i + 1 < len(strings):
                    result['version_name'] = strings[i + 1]
                elif s == 'minSdkVersion' and i + 1 < len(strings):
                    next_str = strings[i + 1]
                    if next_str.isdigit():
                        result['min_sdk'] = next_str
                elif s == 'targetSdkVersion' and i + 1 < len(strings):
                    next_str = strings[i + 1]
                    if next_str.isdigit():
                        result['target_sdk'] = next_str

            # 限制数量避免过大数据
            for key in ['permissions', 'activities', 'services', 'receivers', 'providers']:
                if len(result[key]) > 50:
                    result[key] = result[key][:50]

        except Exception:
            pass

        return result

    @staticmethod
    def _extract_string_pool(data: bytes) -> List[str]:
        """
        从二进制XML中提取字符串池 (简化实现)
        返回所有UTF-16LE编码的字符串列表
        """
        strings = []
        try:
            # 查找 StringChunk 魔数 0x001C0001
            offset = 8  # 跳过 XML 头
            while offset < len(data) - 8:
                chunk_type, chunk_size = struct.unpack('<II', data[offset:offset+8])
                if chunk_type == 0x001C0001:  # StringChunk
                    string_count = struct.unpack('<I', data[offset+8:offset+12])[0]
                    style_count = struct.unpack('<I', data[offset+12:offset+16])[0]
                    # 字符串偏移表在 chunk 头之后
                    string_start = offset + 28 + (string_count + style_count) * 4
                    string_offsets = struct.unpack(
                        f'<{string_count}I',
                        data[offset+28:offset+28+string_count*4]
                    )
                    for str_offset in string_offsets:
                        abs_offset = string_start + str_offset
                        # 读取 UTF-16LE 字符串直到双 null
                        end = abs_offset
                        while end + 1 < len(data) and not (data[end] == 0 and data[end+1] == 0):
                            end += 2
                        if end > abs_offset:
                            raw = data[abs_offset:end]
                            try:
                                # 解码 UTF-16LE (去除 BOM 如果有)
                                s = raw.decode('utf-16-le')
                                strings.append(s)
                            except:
                                pass
                    break  # 只处理第一个字符串池
                offset += chunk_size
                if chunk_size == 0:
                    break
        except Exception:
            pass
        return strings

    @staticmethod
    def _simple_pattern_match(data: bytes, result: Dict) -> None:
        """当无法解析字符串池时的简单模式匹配"""
        try:
            text = data.decode('utf-8', errors='ignore')
        except:
            return

        # 包名匹配
        pkg_match = re.search(r'package="([^"]+)"', text)
        if pkg_match:
            result['package'] = pkg_match.group(1)

        # 版本号
        vc_match = re.search(r'versionCode="([^"]+)"', text)
        if vc_match:
            result['version_code'] = vc_match.group(1)

        vn_match = re.search(r'versionName="([^"]+)"', text)
        if vn_match:
            result['version_name'] = vn_match.group(1)

        # SDK版本
        min_match = re.search(r'minSdkVersion="([^"]+)"', text)
        if min_match:
            result['min_sdk'] = min_match.group(1)

        target_match = re.search(r'targetSdkVersion="([^"]+)"', text)
        if target_match:
            result['target_sdk'] = target_match.group(1)

        # 权限
        perms = re.findall(r'<uses-permission[^>]+android:name="([^"]+)"', text)
        result['permissions'] = list(set(perms))[:20]

        # 组件
        activities = re.findall(r'<activity[^>]+android:name="([^"]+)"', text)
        result['activities'] = list(set(activities))[:10]

    @staticmethod
    def _is_package_name(s: str) -> bool:
        """判断字符串是否像包名"""
        if not s or len(s) < 5 or len(s) > 100:
            return False
        if not re.match(r'^[a-zA-Z][a-zA-Z0-9_.]*[a-zA-Z0-9]$', s):
            return False
        return '.' in s and '..' not in s

    @staticmethod
    def _fallback_text_parse(xml_data: bytes, result: Dict) -> None:
        """文本解析回退 (尝试多种编码)"""
        for encoding in ['utf-8', 'utf-16', 'utf-16-le', 'utf-16-be', 'latin-1']:
            try:
                text = xml_data.decode(encoding)
                # 包名
                pkg = re.search(r'package="([^"]+)"', text)
                if pkg:
                    result['package'] = pkg.group(1)

                # 版本
                vc = re.search(r'versionCode="([^"]+)"', text)
                if vc:
                    result['version_code'] = vc.group(1)

                vn = re.search(r'versionName="([^"]+)"', text)
                if vn:
                    result['version_name'] = vn.group(1)

                # SDK
                min_sdk = re.search(r'minSdkVersion="([^"]+)"', text)
                if min_sdk:
                    result['min_sdk'] = min_sdk.group(1)

                target_sdk = re.search(r'targetSdkVersion="([^"]+)"', text)
                if target_sdk:
                    result['target_sdk'] = target_sdk.group(1)

                # 权限
                perms = re.findall(r'<uses-permission[^>]+android:name="([^"]+)"', text)
                result['permissions'] = list(set(perms))[:20]

                # 组件
                acts = re.findall(r'<activity[^>]+android:name="([^"]+)"', text)
                result['activities'] = list(set(acts))[:10]

                break
            except UnicodeDecodeError:
                continue

    @staticmethod
    def analyze_apk(apk_path: str) -> Dict:
        """
        分析APK文件，返回结构化信息

        :param apk_path: APK文件路径
        :return: 包含详细信息的字典
        """
        info = {
            'is_apk': False,
            'package_name': None,
            'version_code': None,
            'version_name': None,
            'min_sdk': None,
            'target_sdk': None,
            'app_name': None,
            'permissions': [],
            'activities': [],
            'signatures': [],
            'native_libs': [],
            'dex_files': [],
            'asset_count': 0,
            'resource_count': 0,
            'total_classes': 0,
            'certificate_info': {}
        }

        try:
            with zipfile.ZipFile(apk_path, 'r') as apk:
                # 检查是否为有效APK
                manifest_candidates = [n for n in apk.namelist() if 'AndroidManifest.xml' in n]
                if not manifest_candidates:
                    return info

                info['is_apk'] = True

                # 解析 Manifest
                manifest_data = apk.read(manifest_candidates[0])
                manifest_info = APKParser.parse_android_manifest(manifest_data)

                info.update({
                    'package_name': manifest_info['package'],
                    'version_code': manifest_info['version_code'],
                    'version_name': manifest_info['version_name'],
                    'min_sdk': manifest_info['min_sdk'],
                    'target_sdk': manifest_info['target_sdk'],
                    'app_name': manifest_info['app_name'],
                    'permissions': manifest_info['permissions'],
                    'activities': manifest_info['activities'],
                })

                # 收集统计信息
                for name in apk.namelist():
                    if name.startswith('META-INF/') and name.upper().endswith(('.RSA', '.DSA', '.EC', '.SF')):
                        info['signatures'].append(name)
                    elif name.startswith('lib/') and name.endswith('.so'):
                        info['native_libs'].append(name)
                    elif name.endswith('.dex'):
                        info['dex_files'].append(name)
                    elif name.startswith('assets/'):
                        info['asset_count'] += 1
                    elif name.startswith('res/'):
                        info['resource_count'] += 1

                # 粗略估算类总数 (每个dex平均约3000个类)
                info['total_classes'] = len(info['dex_files']) * 3000

        except Exception:
            # 保持原始状态返回
            pass

        return info