这玩意儿说实话就是纯粹看现在的解压工具不太爽，所以说直接一键搞定



dzip - 终极压缩文件管理器

dzip 是一个功能强大的命令行压缩文件管理器，支持超百种格式的识别、树状显示、列表显示、解压、Java反编译、APK解析等。它集成了压缩创建、文件预览、内容搜索、统计报告、批量处理、密码支持等实用功能，让压缩文件管理更加得心应手。

---

✨ 功能亮点

· 支持超百种格式：ZIP、RAR、7z、TAR、GZ、BZ2、XZ、Zstd、LZ4、ARJ、CAB、DEB、RPM、ISO、DMG 等。
· 多模式显示：
  · 树状结构显示（类似 tree）
  · 列表显示（类似 ls -l）
· 解压灵活：
  · 指定解压目录
  · 扁平化解压（不保留目录结构）
  · 仅解压包内特定文件/目录
· Java 反编译：集成 JADX、CFR、FernFlower，支持 JAR、APK、DEX、CLASS 文件，并提供丰富的反编译选项。
· APK 深度解析：提取包名、版本、权限、Activity、DEX 数量、原生库等信息。
· 创建压缩包：从目录或文件创建 ZIP、TAR（含压缩变体）压缩包。
· 预览文件内容：直接查看压缩包内文本文件的前几行。
· 搜索功能：在压缩包内按文件名或文件内容搜索。
· 统计报告：生成压缩包内文件类型分布、大小分布等统计信息。
· 批量处理：同时处理多个压缩包（批量解压、批量显示信息等）。
· 密码支持：解压加密 ZIP 时提供密码。
· 进度显示：解压/创建时显示简单进度条。
· 彩色输出：根据文件类型使用不同颜色高亮显示，支持禁用颜色。
· 智能格式检测：基于文件头 + 扩展名双重识别，准确判断文件类型。
· 文件图标：根据文件类型显示 Unicode 图标（如 📁、🐍、📦 等）。
· 权限和时间格式化：显示 Unix 权限字符串和可读时间。
· 支持内部路径过滤：可直接操作压缩包内特定目录或文件。

---

📦 安装

直接运行（无需安装）

```bash
# 下载脚本
wget https://example.com/dzip.py
chmod +x dzip.py
./dzip.py --help
```

使用 pip 安装（推荐）

```bash
pip install dzip
```

可选依赖

为支持更多格式，建议安装以下库：

```bash
pip install rarfile py7zr   # 支持 RAR 和 7z
```

---

🚀 快速上手

0. 通用格式：dzip <命令> [选项] <压缩文件> [内部路径]

1. 查看压缩包信息

```bash
dzip info archive.zip
```

输出示例：

```
文件: archive.zip

格式: ZIP (ZIP档案)
大小: 1.2M
文件数: 42
总大小: 4.5M
压缩率: 73.3%
加密: 否
注释: 无

APK信息:
包名: com.example.app
版本: 1.2.3
最低SDK: 21
目标SDK: 30
DEX文件: 2个
原生库: 4个
权限: 12个
  - INTERNET
  - ACCESS_NETWORK_STATE
  ... 还有 10 个权限

```

2. 树状显示包内内容

```bash
dzip tree archive.zip
dzip tree archive.zip -m 5 -D 2   # 每层最多5项，深度2层
```

输出示例：

```
内容结构: (42个条目)
├── 📁 META-INF/ (5项, 12.3K)
│   ├── 📄 MANIFEST.MF (1.2K)
│   └── 📄 CERT.SF (2.1K)
├── 📁 com/ (20项, 2.1M)
│   ├── 📁 example/ (20项, 2.1M)
│   │   ├── 📄 Main.class (4.5K)
│   │   ├── 📄 Utils.class (2.3K)
│   │   └── ...
└── 📄 AndroidManifest.xml (5.6K)
```

3. 列表显示（类似 ls）

```bash
dzip ls archive.zip
dzip ls archive.zip -lh          # 长格式（显示权限、大小、时间）
dzip ls archive.zip -t            # 按时间排序
dzip ls archive.zip -S -r         # 按大小排序并反向
dzip ls archive.zip -a            # 显示隐藏文件（以 . 开头）
```

长格式输出示例：

```
总计: 42 个条目
-rw-r--r--  1.2K Mar 12 10:30 📄 MANIFEST.MF
-rw-r--r--  2.1K Mar 12 10:30 📄 CERT.SF
drwxr-xr-x     0 Mar 12 10:30 📁 com/
-rw-r--r--  4.5K Mar 12 10:31 📄 Main.class [37.2%]
...
```

4. 解压

```bash
dzip extract archive.zip                   # 解压到当前目录
dzip extract archive.zip -d ./output       # 解压到指定目录
dzip extract archive.zip images/            # 仅解压 images 目录
dzip extract archive.zip file.txt -f        # 扁平化提取单个文件（不建目录）
dzip extract archive.zip --password 123     # 解压加密 ZIP
```

5. 创建压缩包

```bash
dzip create archive.zip /path/to/dir        # 创建 ZIP 包
dzip create archive.tar.gz /path/to/dir     # 创建 tar.gz 包
dzip create archive.zip file1.txt file2.jpg # 指定多个文件
```

6. 预览文件内容

```bash
dzip preview archive.zip README.md          # 显示 README.md 前10行
dzip preview archive.zip data.csv -n 20     # 显示前20行
```

7. 搜索

```bash
dzip search archive.zip "TODO"              # 在所有文本文件中搜索字符串
dzip search archive.zip "*.py" --name       # 按文件名模式搜索（.py 文件）
dzip search archive.zip "error" --content   # 仅搜索文件内容
dzip search archive.zip "config" -i         # 忽略大小写
```

8. 统计报告

```bash
dzip stats archive.zip                      # 显示文件类型、大小分布
```

输出示例：

```
文件类型统计：
  .class: 15 个 (35.7%)  ███████████████░░░░░  1.8M
  .xml:   8 个  (19.0%)  ████████░░░░░░░░░░░░  456K
  .png:   5 个  (11.9%)  █████░░░░░░░░░░░░░░░  2.1M
  .properties: 4 个 (9.5%)  ████░░░░░░░░░░░░░░░  12K
  其他:   10 个 (23.8%)  ██████████░░░░░░░░░░  123K

大小分布：
  < 1K:   12 个 (28.6%)  ████████████░░░░░░░░
  1K-10K: 18 个 (42.9%)  ██████████████████░░
  10K-100K: 8 个 (19.0%)  ████████░░░░░░░░░░░░
  >100K:   4 个 (9.5%)   ████░░░░░░░░░░░░░░░░
```

9. 批量处理

```bash
dzip extract *.zip -d ./extracted           # 批量解压所有 zip
dzip info *.7z                              # 批量显示多个 7z 包信息
```

10. Java 反编译（丰富选项）

```bash
dzip decompile app.jar                       # 使用自动检测工具反编译
dzip decompile app.apk --decompiler jadx     # 指定使用 JADX
dzip decompile app.jar --output-dir ./src    # 指定输出目录
dzip decompile app.apk --resources            # 提取资源文件（APK）
dzip decompile app.jar --decompiler-args "--silent --comments"  # 传递额外参数给工具
dzip decompile app.dex --threads 4            # 使用多线程
dzip decompile app.class --show-version       # 显示反编译工具版本
dzip decompile app.jar --list-decompilers     # 列出可用工具
dzip decompile app.jar --keep-temp            # 保留临时文件
```

11. 查看支持格式和可用工具

```bash
dzip --formats                               # 列出所有支持的格式
dzip --decompilers                            # 显示已安装的反编译工具
```

---

📖 命令行参考

dzip 采用子命令结构，所有操作均通过子命令调用。

```
usage: dzip <command> [<args>]

可用命令：
    info        显示压缩包详细信息
    tree        树状显示压缩包内容
    ls          列表显示压缩包内容（类似 ls）
    extract     解压压缩包（默认命令）
    create      创建压缩包
    preview     预览压缩包内文本文件内容
    search      在压缩包内搜索文件名或文件内容
    stats       显示压缩包统计信息
    decompile   反编译 JAR/APK/DEX/CLASS 文件
    help        显示帮助信息

全局选项：
    --no-color            禁用彩色输出
    -v, --verbose         详细输出
    --formats             列出所有支持的格式
    --decompilers         列出可用反编译工具

使用 dzip <command> -h 查看具体命令的帮助。
```

各子命令详细选项

dzip info <archive> [内部路径]

· 显示压缩包元数据、APK 额外信息、RAR 注释等。

dzip tree <archive> [内部路径]

· -m, --max-items：每层最大显示项数（默认10）
· -D, --depth：最大显示深度（默认3）

dzip ls <archive> [内部路径]

· -l, --long：长格式显示（权限、大小、时间）
· -a, --all：显示所有文件（包括隐藏文件）
· -t, --time：按时间排序
· -S, --size：按大小排序
· -r, --reverse：反向排序
· --human：以人类可读格式显示大小（长格式默认开启）

dzip extract <archive> [内部路径]

· -d, --directory：解压目标目录（默认当前目录）
· -f, --flatten：扁平化解压（不保留目录结构）
· --password：解压密码（仅 ZIP 加密支持）

dzip create <archive> <源路径...>

· -c, --compress-level：压缩级别（0-9，默认6）
· --password：创建加密 ZIP（仅 ZIP 格式支持）

dzip preview <archive> <文件路径>

· -n, --lines：显示行数（默认10）

dzip search <archive> <模式>

· --name：按文件名模式搜索（支持通配符 * ?）
· --content：按文件内容搜索文本（默认同时搜索名称和内容，文本文件才搜索内容）
· -i, --ignore-case：忽略大小写

dzip stats <archive>

· 显示文件类型统计、大小分布图（字符直方图）

dzip decompile <archive>

· -d, --output-dir：输出目录（默认 <文件名>_decompiled）
· --decompiler：指定工具 {auto,jadx,cfr,fernflower}（默认 auto）
· --resources：提取资源文件（适用于 APK，默认不提取）
· --no-res：禁用资源提取（即使工具默认提取也强制关闭）
· --threads：指定使用的线程数（仅支持多线程工具，如 jadx）
· --decompiler-args：传递额外参数给反编译工具（字符串形式，如 "--silent --comments"）
· --jadx-args：专门传递给 JADX 的参数（覆盖通用参数）
· --cfr-args：专门传递给 CFR 的参数
· --fernflower-args：专门传递给 FernFlower 的参数
· --show-version：显示所选反编译工具的版本信息
· --list-decompilers：列出所有可用的反编译工具并退出
· --keep-temp：保留反编译过程中生成的临时文件（用于调试）

---

🧩 支持格式一览（完整）

类别 格式
压缩档案 ZIP, RAR, 7z, TAR, GZ, BZ2, XZ, Zstd, LZ4, LZMA, ARJ, CAB, ACE, ZOO
安装包 APK, IPA, DEB, RPM
Java相关 JAR, WAR, EAR, CLASS, DEX
文档 PDF, DOCX, XLSX, PPTX, ODT, ODS, ODP, EPUB
镜像 ISO, IMG, DMG
可执行文件 EXE, DLL, SO, DYLIB, ELF, Mach-O
媒体 MP3, MP4, AVI, MKV, MOV, JPG, PNG, GIF, BMP, SVG

注：部分格式（如 RAR、7z）需要安装可选依赖 rarfile 和 py7zr 才能完整支持。对于未安装依赖的格式，dzip 仍可通过文件头检测识别类型，但无法列出内容或解压。

---

🔧 高级功能详解

APK 深度解析

当检测到 APK 文件时，info 命令会额外显示：

· 包名、版本号、版本名称
· 最低 SDK、目标 SDK
· 应用名称
· 权限列表（可简略或详细）
· Activity 数量、Service 数量
· DEX 文件数量、原生库数量
· 资源文件统计

Java 反编译工具集成

dzip 会自动检测系统中是否安装了以下工具：

· JADX（支持 APK、DEX、JAR）
· CFR（支持 JAR、CLASS）
· FernFlower（支持 JAR、CLASS）

可通过 --decompiler 指定使用哪个工具，默认优先使用 JADX。反编译选项丰富，支持资源提取、多线程、工具专属参数等，满足各种反编译需求。当系统中安装了多个工具时，可以通过 --list-decompilers 查看并选择。

智能格式检测

dzip 使用双重检测机制：

1. 文件头签名：读取文件前 32 字节，匹配已知格式的魔数（如 PK 开头为 ZIP，\x1f\x8b 为 GZIP）。
2. 扩展名回退：若文件头无法识别，则根据文件扩展名推断格式。

这确保了即使文件扩展名错误或缺失，也能正确识别大多数压缩格式。

文件图标和颜色

根据文件类型显示对应的 Unicode 图标和颜色：

· 目录：📁 蓝色加粗
· 压缩文件：📦 红色
· Python 文件：🐍 黄色
· Java 文件：☕ 黄色
· 图片：🖼️ 洋红色
· 音频：🎵 紫色
· 视频：🎬 紫色
· 文档：📄 绿色
· 可执行文件：⚙️ 红色加粗

智能过滤路径

在指定压缩包路径时，可以在后面加上内部路径，例如 archive.zip/images/logo.png，dzip 会自动识别并只操作该路径下的内容（列出、解压、预览、搜索等）。例如：

```bash
dzip ls archive.zip/images/          # 只列出 images 目录下的文件
dzip extract archive.zip/images/      # 只解压 images 目录
dzip preview archive.zip/README.md    # 预览 README.md 文件
```

批量处理

dzip 支持在命令中指定多个压缩包（使用通配符或空格分隔），对所有包执行相同操作。例如：

```bash
dzip info *.zip *.rar                # 显示所有 zip 和 rar 包的信息
dzip extract *.tar.gz -d ./extracted # 批量解压所有 tar.gz 包
```

密码支持

对于加密的 ZIP 文件，可以通过 --password 选项提供密码。对于其他加密格式（如 RAR、7z），若安装了相应库且支持密码，也可尝试使用密码。

进度显示

在执行解压或创建大文件时，dzip 会显示简单的进度条，包含已处理大小和百分比，让用户了解操作进度。

---

📂 项目结构（开发版）

```
dzip/
├── src/
│   ├── __init__.py
│   ├── cli.py              # 命令行解析与主流程
│   ├── core.py             # 核心协调逻辑
│   ├── formats.py          # 格式检测器（文件头签名、扩展名映射）
│   ├── handlers.py         # 各压缩格式处理（ZIP、TAR、RAR、7z 等）
│   ├── display.py          # 树状/列表显示模块（支持颜色、图标）
│   ├── apk.py              # APK 解析器（提取 AndroidManifest 信息）
│   ├── java.py             # Java 反编译集成（支持 JADX、CFR、FernFlower 和丰富选项）
│   ├── preview.py          # 文件预览模块（读取压缩包内文本文件）
│   ├── search.py           # 搜索模块（按文件名和内容搜索）
│   ├── stats.py            # 统计模块（文件类型、大小分布）
│   └── utils.py            # 工具函数（大小转换、权限、图标、进度条等）
├── tests/                  # 单元测试
├── docs/                    # 文档源文件
├── requirements.txt         # 依赖列表
├── setup.py                 # 安装脚本
├── README.md                # 项目介绍
└── LICENSE                  # 许可证（MIT）
```

---

🤝 贡献指南

欢迎提交 Issue 和 Pull Request！在贡献代码前，请确保：

1. 代码符合 PEP 8 规范。
2. 添加适当的单元测试。
3. 更新相关文档。

开发环境准备：

```bash
git clone https://github.com/yourname/dzip.git
cd dzip
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements-dev.txt  # 包含 pytest、flake8 等
```

---

📄 许可证

本项目采用 MIT 许可证，详情请见 LICENSE 文件。

---

让压缩文件管理变得简单而强大！