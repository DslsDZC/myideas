"""
Java反编译器模块
"""

import os
import shutil
import subprocess
from typing import List


class JavaDecompiler:
    """Java反编译器管理器"""
    
    TOOLS = {
        'jadx': {
            'name': 'JADX',
            'url': 'https://github.com/skylot/jadx',
            'check': lambda: shutil.which('jadx'),
            'decompile': lambda jar, outdir: f'jadx -d "{outdir}" "{jar}"',
            'features': ['apk', 'dex', 'jar', 'java']
        },
        'cfr': {
            'name': 'CFR',
            'url': 'https://github.com/leibnitz27/cfr',
            'check': lambda: shutil.which('cfr') or os.path.exists('cfr.jar'),
            'decompile': lambda jar, outdir: f'cfr "{jar}" --outputdir "{outdir}"',
            'features': ['jar', 'class', 'java']
        },
        'fernflower': {
            'name': 'FernFlower',
            'url': 'https://github.com/fesh0r/fernflower',
            'check': lambda: os.path.exists('fernflower.jar'),
            'decompile': lambda jar, outdir: f'java -jar fernflower.jar "{jar}" "{outdir}"',
            'features': ['jar', 'class', 'java']
        }
    }
    
    @staticmethod
    def detect_available() -> List[str]:
        """检测可用的反编译工具"""
        available = []
        for name, info in JavaDecompiler.TOOLS.items():
            try:
                if info['check']():
                    available.append(name)
            except:
                continue
        return available
    
    @staticmethod
    def decompile(jar_path: str, output_dir: str = None, 
                  tool: str = 'auto', verbose: bool = False) -> bool:
        """反编译Java文件"""
        if not output_dir:
            output_dir = f"{os.path.basename(jar_path).rsplit('.', 1)[0]}_decompiled"
        
        available = JavaDecompiler.detect_available()
        if not available:
            print(f"错误: 没有可用的Java反编译工具")
            return False
        
        if tool == 'auto':
            # 优先使用JADX
            if 'jadx' in available:
                tool = 'jadx'
            else:
                tool = available[0]
        
        if tool not in available:
            print(f"错误: 反编译工具 {tool} 不可用")
            return False
        
        info = JavaDecompiler.TOOLS[tool]
        cmd = info['decompile'](jar_path, output_dir)
        
        print(f"使用 {info['name']} 反编译...")
        
        try:
            result = subprocess.run(
                cmd,
                shell=True,
                capture_output=True,
                text=True,
                timeout=300
            )
            
            if result.returncode == 0:
                print(f"✓ 反编译成功到: {output_dir}")
                
                # 统计结果
                java_files = []
                for root, dirs, files in os.walk(output_dir):
                    for file in files:
                        if file.endswith('.java'):
                            java_files.append(os.path.join(root, file))
                
                print(f"生成了 {len(java_files)} 个Java源文件")
                return True
            else:
                if verbose:
                    print(f"反编译输出:")
                    print(result.stderr)
                return False
                
        except subprocess.TimeoutExpired:
            print(f"错误: 反编译超时")
            return False
        except Exception as e:
            print(f"反编译失败: {e}")
            return False