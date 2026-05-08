我也只能说这玩意儿随便乱搞这于源码为什么没公布，因为纯粹就是觉得这玩意儿不够成熟太垃圾了



SafeC：安全C语言编译器工具链

---

1. 概述

SafeC 是一个面向 C 语言的编译器工具链，旨在在不修改源代码的前提下，为现有 C 代码提供 Rust 级别的内存安全保证。它将静态分析与运行时检查相结合，自动检测并防止所有权、借用、生命周期和数据竞争等内存安全错误。SafeC 可作为 gcc/clang 的直接替代品，通过简单的命令 safec a.c -o a 即可生成安全增强的可执行文件。

核心理念：

· 零侵入：开发者无需更改代码，直接编译即可获得安全保障。
· 透明替换：设置 CC=safec，现有构建系统（Makefile、CMake）无需修改。
· 分级安全：默认启用全面检查，可通过选项调整安全级别或生成无检查的“验证通过”二进制。

---

2. 设计哲学

SafeC 遵循以下原则：

1. 安全优先：所有内存操作均被监控，任何违规立即终止并报告。
2. 性能可接受：通过静态分析消除不必要的运行时检查，关键路径可接近原生性能。
3. 兼容性：完全兼容标准 C（C11/C17）及常用 GNU 扩展。
4. 模块化：前端、分析器、后端、运行时库可独立替换和升级。

---

3. 整体架构

SafeC 工具链由以下组件构成，它们协同工作以实现安全编译：

```
+---------------------+      +----------------------+
|   C 源代码           | ---> |   前端 (基于 Clang)   |
|  (a.c, b.c)          |      |   词法/语法/语义分析  |
+---------------------+      +----------------------+
                                      |
                                      v
+---------------------+      +----------------------+
|  LLVM IR (带调试信息) | <--> |   全局静态分析引擎    |
|                     |      |   (所有权/借用/生命周期)|
+---------------------+      +----------------------+
                                      |
                                      v
+---------------------+      +----------------------+
|  安全代码生成器       | ---> |   LLVM 后端           |
|  (插入检查/优化)      |      |   生成目标文件        |
+---------------------+      +----------------------+
                                      |
                                      v
+---------------------+      +----------------------+
|  链接器               | ---> |   最终可执行文件      |
|  (链接运行时库)       |      |   (带安全检查)        |
+---------------------+      +----------------------+
```

3.1 组件说明

· 前端：基于 Clang 的 C 编译器前端，将源码转换为 LLVM IR，并保留完整的调试信息（变量名、作用域、源码位置）。前端还负责识别标准库函数和内置函数，以便后续分析。
· 全局静态分析引擎：一组 LLVM Pass，执行全程序、上下文敏感、路径敏感的指针分析、所有权推断、借用检查和生命周期验证。分析结果以安全注解的形式附加到 IR 指令上。
· 安全代码生成器：根据分析结果，选择性地插入运行时检查函数调用。对于静态证明安全的操作，不插入检查；否则保留检查。然后调用 LLVM 后端生成目标代码。
· 链接器：链接安全运行时库 libsafec-rt.a，该库提供了内存管理、边界检查、借用计数等底层函数。同时，链接器还处理标准库的重定向（通过符号包装或链接时替换）。

---

4. 核心伪代码

本节以伪代码形式描述 SafeC 的关键逻辑，包括主函数、静态分析 Pass 和运行时库核心函数。

4.1 主编译器驱动程序 (safec)

```c
// safec 主程序（简化伪代码）
int main(int argc, char** argv) {
    // 解析命令行参数，提取源文件、目标文件、链接选项等
    parse_args(argc, argv);

    // 第一阶段：对每个源文件调用 Clang 生成 LLVM IR
    for each source_file in sources {
        llvm_ir = run_clang_to_ir(source_file);
        // 保存 IR 供后续分析
        ir_files.append(llvm_ir);
    }

    // 第二阶段：运行全局静态分析
    AnalysisResult analysis = run_global_analysis(ir_files);

    // 第三阶段：生成带安全检查的目标文件
    for each ir_file in ir_files {
        // 根据分析结果插入运行时检查
        ir_file_with_checks = insert_runtime_checks(ir_file, analysis);
        // 调用 LLVM 后端生成目标文件
        object_file = llvm_backend(ir_file_with_checks);
        object_files.append(object_file);
    }

    // 第四阶段：链接
    if (link_mode) {
        // 链接所有目标文件 + 运行时库
        run_linker(object_files, output_executable, "-lsafec-rt -pthread");
    }

    return 0;
}
```

4.2 静态分析 Pass（所有权/借用分析）

```c
// 伪代码：所有权分析 Pass
void run_ownership_analysis(Module& M) {
    // 1. 识别所有分配点（malloc, calloc 等调用）
    for each instruction in M {
        if (is_alloc_call(inst)) {
            AllocationPoint* ap = new AllocationPoint(inst);
            allocations.push_back(ap);
        }
    }

    // 2. 执行指针分析（流敏感 Andersen 风格）
    PointerGraph pg = build_pointer_graph(M);

    // 3. 对每个分配点，追踪其所有权
    for each AllocationPoint* ap in allocations {
        // 找到所有指向该分配点的指针
        Set<Value*> pointers = pg.get_points_to(ap);
        // 如果只有一个指针，则其拥有所有权；否则为共享
        if (pointers.size() == 1) {
            mark_as_owned(ap, *pointers.begin());
        } else {
            mark_as_shared(ap);
        }
    }

    // 4. 借用检查
    for each function in M {
        // 构建控制流图
        CFG cfg = build_cfg(function);
        // 数据流分析：计算每个程序点的活跃借用
        BorrowState state;
        for each block in cfg {
            for each instruction in block {
                if (is_read(inst)) {
                    // 增加不可变借用计数
                    state.add_borrow(inst, IMMUT);
                } else if (is_write(inst)) {
                    // 检查是否已有其他借用
                    if (state.has_conflict(inst, MUT)) {
                        report_error("conflicting borrow", inst);
                    }
                    state.set_mut_borrow(inst);
                }
                // 处理借用结束（如变量作用域结束）
                if (is_end_of_scope(inst)) {
                    state.remove_borrows_for_scope(inst);
                }
            }
        }
    }

    // 5. 将分析结果以元数据形式附加到指令
    for each instruction in M {
        if (can_prove_safe(instruction)) {
            instruction.setMetadata("safe.no_check", true);
        } else {
            instruction.setMetadata("safe.needs_check", true);
        }
    }
}
```

4.3 运行时检查插入

```c
// 伪代码：插入运行时检查
void insert_checks(Function& F) {
    for each instruction in F {
        if (isa<LoadInst>(inst) || isa<StoreInst>(inst)) {
            Value* ptr = get_pointer_operand(inst);
            // 获取该指令的安全元数据
            if (inst.getMetadata("safe.no_check")) {
                continue;  // 无需检查
            }
            // 插入指针有效性检查
            CallInst::Create(check_ptr_func, {ptr, file, line}, before(inst));
            // 如果是写操作，插入写检查
            if (isa<StoreInst>(inst)) {
                CallInst::Create(check_write_func, {ptr, file, line}, before(inst));
            } else {
                CallInst::Create(check_read_func, {ptr, file, line}, before(inst));
                // 在指令后插入 read_done（需要复杂生命周期跟踪，此处简化）
            }
        } else if (isa<CallInst>(inst) && is_memcpy(inst)) {
            // 对 memcpy 插入边界检查等
            Value* dest = inst.getArgOperand(0);
            Value* src = inst.getArgOperand(1);
            Value* n = inst.getArgOperand(2);
            if (!inst.getMetadata("safe.no_check")) {
                CallInst::Create(check_write_func, {dest, file, line}, before(inst));
                CallInst::Create(check_read_func, {src, file, line}, before(inst));
                CallInst::Create(check_bounds_func, {dest, 0, n, file, line}, before(inst));
                CallInst::Create(check_bounds_func, {src, 0, n, file, line}, before(inst));
            }
            // 替换为内置 memcpy（或不替换，直接使用原函数）
        }
        // 类似地处理其他函数...
    }
}
```

4.4 运行时库核心函数（前面已给出，此处仅列关键接口）

```c
// 内存管理
void* __safe_malloc(size_t size, const char* file, int line);
void  __safe_free(void* ptr, const char* file, int line);
void* __safe_calloc(size_t nmemb, size_t size, const char* file, int line);
void* __safe_realloc(void* ptr, size_t size, const char* file, int line);

// 指针检查
void __safe_check_ptr(void* ptr, const char* file, int line);
void __safe_check_write(void* ptr, const char* file, int line);
void __safe_check_read(void* ptr, const char* file, int line);
void __safe_check_bounds(void* ptr, size_t offset, size_t access_size,
                         const char* file, int line);
void __safe_read_done(void* ptr);

// panic
void __safe_panic(const char* msg, const char* file, int line) __attribute__((noreturn));
```

---

5. 使用方法

5.1 基本用法

SafeC 提供与 gcc/clang 完全兼容的命令行接口。例如：

```bash
# 编译单个源文件
safec -c hello.c -o hello.o

# 链接多个目标文件
safec hello.o -o hello

# 一步生成可执行文件
safec hello.c -o hello

# 启用优化
safec -O2 -o prog prog.c

# 调试信息
safec -g -o prog prog.c
```

5.2 替代系统默认编译器

将 SafeC 设置为默认 C 编译器：

```bash
export CC=safec
export CXX=safec++   # 如果支持 C++
```

然后在 Makefile 或 CMake 中无需修改，直接使用：

```makefile
CC = safec
CFLAGS = -Wall -O2
```

5.3 安全级别控制

SafeC 提供额外选项以调整安全检查的严格程度：

· --safe-level=full：启用所有检查（默认）。
· --safe-level=fast：仅进行静态分析，不插入运行时检查（若分析失败则报错）。
· --safe-level=none：完全禁用安全检查（等同于普通编译器）。
· --safe-allow-unsafe：允许在代码中使用 __attribute__((safe(off))) 局部关闭检查。

5.4 静态验证模式

仅验证代码安全性，不生成二进制：

```bash
safec --verify-only program.c
```

若验证通过，返回 0；否则输出错误信息并返回非零。

---

6. 与现有构建系统的集成

6.1 Makefile 示例

```makefile
CC = safec
CFLAGS = -O2 -Wall
LDFLAGS = -lm

prog: main.o utils.o
	$(CC) $(LDFLAGS) -o $@ $^

%.o: %.c
	$(CC) $(CFLAGS) -c $< -o $@
```

6.2 CMake 集成

在 CMakeLists.txt 中指定编译器：

```cmake
set(CMAKE_C_COMPILER "safec")
project(MyProject C)
```

或在命令行中：

```bash
cmake -DCMAKE_C_COMPILER=safec /path/to/source
```

6.3 自动检测 SafeC 的存在

构建脚本可通过检查 safec --version 来确定是否可用，并据此设置安全选项。

---

7. 运行时库实现细节

运行时库 libsafec-rt.a 提供了所有安全检查所需的底层函数。其核心数据结构已在前面文档中定义。这里补充几点关键实现：

· 内存块元数据存储：每个分配的内存块头部包含 memory_block_t 结构，用户指针指向紧随其后的内存区域。通过 user_ptr - sizeof(memory_block_t) 可获取元数据。
· 线程安全：全局链表使用互斥锁保护；引用计数和写者 ID 使用原子操作，确保多线程安全。
· 性能优化：
  · 对频繁检查的指针（如局部变量）可缓存元数据。
  · 边界检查通过快速哈希表或红黑树查找。
  · 使用 __builtin_expect 优化检查分支。

7.1 内存布局示意图

```
+---------------------------+ <-- 实际分配起始地址
| memory_block_t            |
| - next                    |
| - user_ptr                |
| - size                    |
| - alloc_file/line         |
| - freed                   |
| - ref_count (atomic)      |
| - writer_tid (atomic)     |
+---------------------------+ <-- user_ptr (返回给用户)
| 用户数据区域 (size 字节)   |
+---------------------------+
```

7.2 线程局部存储初始化

每个线程首次调用检查函数时，自动初始化 __safe_tid：

```c
static inline void ensure_tid(void) {
    if (__builtin_expect(__safe_tid == 0, 0)) {
        __safe_tid = (uint32_t)(uintptr_t)pthread_self();
    }
}
```

---

8. 静态分析引擎详细设计

静态分析引擎是 SafeC 的核心竞争力，其设计目标是在编译时尽可能多地证明安全性，从而减少运行时开销。以下是对引擎关键模块的详细描述。

8.1 指针分析

采用 流敏感、上下文敏感的指针分析，基于 LLVM 的 PointerMayAlias 等分析，但增强为全程序分析。主要步骤：

1. 构建调用图：识别所有函数调用，包括间接调用（通过函数指针）。
2. 处理间接调用：对于每个间接调用点，通过指针分析确定可能的被调用函数集合。若集合为空，则报错；若集合过大（超过阈值），则保守处理并在运行时验证。
3. 过程间分析：为每个函数生成摘要，包括：
   · 修改的全局变量
   · 参数的借用类型（读/写）
   · 返回值与参数的生命周期关系
4. 流敏感更新：在基本块内，根据指令顺序更新指针指向信息，而非合并所有可能。

8.2 所有权分析

· 每个分配点（malloc 等）视为一个抽象内存对象。
· 通过指针分析，找到所有指向该对象的指针。若只有一个，则该指针拥有所有权；否则为共享对象，需运行时引用计数。
· 跟踪所有权的转移：赋值 p = q 时，若 p 原指向对象的所有权被转移，则 p 的原对象可能变为无主（需检查是否仍有其他指针指向它）。

8.3 借用检查

采用 非词法生命周期 (NLL) 算法，但扩展至跨函数：

· 为每个内存对象维护一个借用状态机，状态包括：
  · Unborrowed：无活跃借用
  · ImmutBorrowed(n)：有 n 个不可变借用
  · MutBorrowed(tid)：被线程 tid 可变借用
· 在程序点，根据指令类型更新状态，并检查冲突。
· 对于函数调用，根据被调用函数的摘要更新状态。

8.4 生命周期分析

· 识别指针的来源：局部变量、全局变量、堆分配、函数参数。
· 对于返回指针的函数，检查其返回的指针是否可能指向局部变量（通过定义-使用链）。
· 对于跨函数调用，确保传入的指针在其被使用期间不会被释放。

8.5 与运行时库的协作

静态分析结果指导运行时检查的插入。对于静态证明安全的操作，不插入任何检查；对于无法证明的操作，插入检查。此外，分析器还会生成一些元数据（如每个内存对象的预期大小），供运行时库验证。

---

9. 示例

9.1 安全代码示例

```c
// example_safe.c
#include <stdlib.h>

int main() {
    int *p = (int*)malloc(sizeof(int) * 10);
    if (!p) return 1;
    for (int i = 0; i < 10; i++) {
        p[i] = i;
    }
    free(p);
    return 0;
}
```

编译：

```bash
safec -o example_safe example_safe.c
```

静态分析将证明：

· p 是唯一所有者。
· 循环访问均在边界内。
· free 时无其他借用。

因此，生成的二进制可能不包含任何运行时检查（若优化级别允许），性能与原生相同。

9.2 有漏洞代码

```c
// example_unsafe.c
#include <stdlib.h>

int main() {
    int *p = (int*)malloc(sizeof(int) * 10);
    int *q = p;
    free(p);
    *q = 42;  // use after free
    return 0;
}
```

编译：

```bash
safec -o example_unsafe example_unsafe.c
```

静态分析将捕获 use-after-free，并输出错误：

```
error[E0502]: use after free
  --> example_unsafe.c:6:5
   |
3  |     int *p = (int*)malloc(sizeof(int) * 10);
   |              - allocation occurs here
4  |     int *q = p;
   |              - value moved here
5  |     free(p);
   |     ------- p freed
6  |     *q = 42;
   |     ^^^^^^^ use after free
```

若用户强制编译（如使用 --safe-level=fast 并忽略错误），运行时库将在执行到第6行时触发 panic：

```
SafeC panic: use after free at example_unsafe.c:6
```
