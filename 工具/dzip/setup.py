#!/usr/bin/env python3
"""
dzip - 终极压缩文件管理器
支持超百种格式的识别、树状显示、列表显示、解压、Java反编译、APK解析等。
"""

from setuptools import setup, find_packages
import os

# 读取README内容
with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

# 读取requirements
def parse_requirements(filename):
    """从requirements文件读取依赖"""
    requirements = []
    if os.path.exists(filename):
        with open(filename, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):
                    requirements.append(line)
    return requirements

# 主要依赖
install_requires = [
    "androguard>=3.4.0",      # APK解析
    "rarfile>=4.0",           # RAR格式支持
    "py7zr>=0.20.0",          # 7z格式支持
]

# 可选依赖（用于增强功能）
extras_require = {
    'full': [
        "lxml>=4.9.0",        # XML处理
        "pillow>=10.0.0",     # 图像处理
        "python-magic>=0.4.27", # 文件类型检测
    ],
    'dev': [
        "pytest>=7.0.0",
        "black>=23.0.0",
        "flake8>=6.0.0",
    ],
}

setup(
    name="dzip",
    version="0.1.0",
    author="dzip开发者",
    author_email="",
    description="终极压缩文件管理器，支持超百种格式",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="",
    package_dir={"": "src"},
    packages=find_packages(where="src"),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: Console",
        "Intended Audience :: Developers",
        "Intended Audience :: System Administrators",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Topic :: System :: Archiving",
        "Topic :: Utilities",
    ],
    python_requires=">=3.8",
    install_requires=install_requires,
    extras_require=extras_require,
    entry_points={
        "console_scripts": [
            "dzip=cli:main",
        ],
    },
    include_package_data=True,
    zip_safe=False,
)