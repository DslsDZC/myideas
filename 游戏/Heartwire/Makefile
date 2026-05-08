# 《心之连结》Makefile
# Heartwire - The Heart's Connection

# ==================== 配置 ====================
CC = gcc
CFLAGS = -Wall -Wextra -O2 -std=c11
LDFLAGS = -lm

# SDL3 配置
SDL_CFLAGS = $(shell pkg-config --cflags sdl3 SDL3_image SDL3_ttf 2>/dev/null || echo "-I/usr/include/SDL3")
SDL_LDFLAGS = $(shell pkg-config --libs sdl3 SDL3_image SDL3_ttf 2>/dev/null || echo "-lSDL3 -lSDL3_image -lSDL3_ttf")

# 目录
SRC_DIR = src
INC_DIR = include
BUILD_DIR = build
BIN_DIR = bin
ASSET_DIR = assets

# 源文件
ENGINE_SRCS = $(wildcard $(SRC_DIR)/engine/*.c)
ENTITY_SRCS = $(wildcard $(SRC_DIR)/entities/*.c)
SCENE_SRCS = $(wildcard $(SRC_DIR)/scenes/*.c)
SYSTEM_SRCS = $(wildcard $(SRC_DIR)/systems/*.c)
MAIN_SRC = $(SRC_DIR)/main.c

ALL_SRCS = $(MAIN_SRC) $(ENGINE_SRCS) $(ENTITY_SRCS) $(SCENE_SRCS) $(SYSTEM_SRCS)

# 对象文件
OBJS = $(patsubst $(SRC_DIR)/%.c,$(BUILD_DIR)/%.o,$(ALL_SRCS))

# 输出
TARGET = $(BIN_DIR)/heartwire

# ==================== Termux 环境检测 ====================
IN_TERMUX := $(shell test -d /data/data/com.termux && echo yes || echo no)

# ==================== Android APK 配置 ====================
# Termux环境：使用本地NDK和系统工具
ifeq ($(IN_TERMUX),yes)
    ANDROID_NDK ?= $(HOME)/android-ndk-r29
    NDK_TOOLCHAIN = $(ANDROID_NDK)/toolchains/llvm/prebuilt/linux-aarch64
    
    # Termux安装的工具
    TERMUX_AAPT := $(shell which aapt 2>/dev/null || echo aapt)
    TERMUX_AAPT2 := $(shell which aapt2 2>/dev/null || echo aapt2)
    TERMUX_D8 := $(shell which d8 2>/dev/null || echo d8)
    TERMUX_APKSIGNER := $(shell which apksigner 2>/dev/null || echo apksigner)
else
    # 标准Linux环境
    ANDROID_SDK ?= $(HOME)/Android/Sdk
    ANDROID_NDK ?= $(ANDROID_SDK)/ndk/25.2.9519653
    NDK_TOOLCHAIN = $(ANDROID_NDK)/toolchains/llvm/prebuilt/linux-x86_64
endif

NDK_BUILD = $(ANDROID_NDK)/ndk-build

ANDROID_MANIFEST = android/AndroidManifest.xml
ANDROID_RES = android/res
ANDROID_LIB = android/lib
ANDROID_ASSETS = android/assets

KEYSTORE ?= release.keystore
KEY_ALIAS ?= heartwire

APK_NAME = heartwire-$(shell date +%Y%m%d).apk
UNSIGNED_APK = $(BUILD_DIR)/heartwire-unsigned.apk
SIGNED_APK = $(BUILD_DIR)/$(APK_NAME)

# ==================== 默认目标 ====================
.PHONY: all clean run debug release apk android-install

all: $(TARGET)

# ==================== 编译规则 ====================
$(BUILD_DIR)/%.o: $(SRC_DIR)/%.c
	@mkdir -p $(dir $@)
	$(CC) $(CFLAGS) $(SDL_CFLAGS) -I$(INC_DIR) -c $< -o $@

$(TARGET): $(OBJS)
	@mkdir -p $(BIN_DIR)
	$(CC) $(OBJS) -o $@ $(LDFLAGS) $(SDL_LDFLAGS)
	@echo "构建完成: $@"

# ==================== 清理 ====================
clean:
	rm -rf $(BUILD_DIR) $(BIN_DIR)
	@echo "清理完成"

# ==================== 运行 ====================
run: $(TARGET)
	./$(TARGET)

debug: CFLAGS += -g -DDEBUG
debug: clean $(TARGET)
	@echo "调试构建完成"

release: CFLAGS += -O3 -DNDEBUG
release: clean $(TARGET)
	@echo "发布构建完成"

# ==================== Android APK 构建 ====================
# 
# 使用方法:
#   make apk                    # 构建APK（需要配置ANDROID_SDK和ANDROID_NDK）
#   make android-ndk            # 仅构建Android原生库
#   make android-assets         # 复制资源到Android assets
#   make android-install        # 安装到设备（需要adb）
#
# 环境变量:
#   ANDROID_SDK - Android SDK路径（默认: ~/Android/Sdk）
#   ANDROID_NDK - Android NDK路径（默认: $(ANDROID_SDK)/ndk/25.2.9519653）
#   KEYSTORE    - 签名密钥库文件（默认: release.keystore）
#   KEY_ALIAS   - 密钥别名（默认: heartwire）
#

# 检查Android SDK
check-android:
ifndef ANDROID_SDK
	$(error ANDROID_SDK 未设置，请设置环境变量: export ANDROID_SDK=~/Android/Sdk)
endif
ifndef ANDROID_NDK
	$(error ANDROID_NDK 未设置，请设置环境变量: export ANDROID_NDK=~/Android/Sdk/ndk/25.2.9519653)
endif

# 复制游戏资源到Android assets
android-assets: android-prepare
	@mkdir -p $(ANDROID_ASSETS)/fonts
	@mkdir -p $(ANDROID_ASSETS)/images
	@mkdir -p $(ANDROID_ASSETS)/audio
	@if [ -d $(ASSET_DIR) ]; then \
		cp -r $(ASSET_DIR)/* $(ANDROID_ASSETS)/; \
	fi
	@echo "游戏资源已复制到Android assets"

# 检测主机架构
UNAME_M := $(shell uname -m)
ifeq ($(UNAME_M),aarch64)
    NDK_HOST_TAG = linux-arm64
else ifeq ($(UNAME_M),armv7l)
    NDK_HOST_TAG = linux-arm
else ifeq ($(UNAME_M),x86_64)
    NDK_HOST_TAG = linux-x86_64
else ifeq ($(UNAME_M),x86)
    NDK_HOST_TAG = linux-x86
else
    NDK_HOST_TAG = linux-x86_64
endif

# 检测是否在Termux环境
IN_TERMUX := $(shell test -f /data/data/com.termux && echo yes || echo no)

# 检查SDL库
check-sdl:
	@echo "检查SDL库..."
	@for lib in libSDL3.so libSDL3_image.so libSDL3_ttf.so; do \
		if [ ! -f "build/libs/arm64-v8a/$$lib" ]; then \
			echo "错误: 缺少 $$lib"; \
			exit 1; \
		fi \
	done
	@echo "✓ SDL库存在"

# 复制SDL库（用于NDK构建时的路径）
copy-sdl-libs:
	@mkdir -p android/libs/arm64-v8a
	@cp build/libs/arm64-v8a/libSDL3.so android/libs/arm64-v8a/
	@cp build/libs/arm64-v8a/libSDL3_image.so android/libs/arm64-v8a/
	@cp build/libs/arm64-v8a/libSDL3_ttf.so android/libs/arm64-v8a/
	@echo "✓ SDL库已复制"

# 编译heartwire.so
build-game-so: check-sdl
	@echo "编译 heartwire.so..."
	@cd android && ~/android-ndk-r29/ndk-build APP_BUILD_SCRIPT=./jni/Android.mk 2>&1 | grep -v "^JS: " || true
	@if [ -f "android/libs/arm64-v8a/libheartwire.so" ]; then \
		ls -lh android/libs/arm64-v8a/libheartwire.so; \
	else \
		echo "错误: heartwire.so 编译失败"; \
		exit 1; \
	fi

# 复制资源
android-assets:
	@mkdir -p android/assets/fonts android/assets/images android/assets/audio
	@cp assets/fonts/JetBrainsMonoNLNerdFontMono-SemiBold.ttf android/assets/fonts/ 2>/dev/null
	@cp -r assets/images/* android/assets/images/ 2>/dev/null || true
	@cp -r assets/audio/* android/assets/audio/ 2>/dev/null || true

# 打包APK
android-apk: build-game-so android-assets
	@echo "打包APK..."
	@mkdir -p build/apk
	@aapt package -f -M android/AndroidManifest.xml -S android/res -A android/assets -F build/apk/resources.ap_ 2>/dev/null
	@cd build/apk && zip -r heartwire-unsigned.apk lib/ resources.ap_ 2>/dev/null
	@if [ -f ../debug.keystore ] && command -v apksigner &> /dev/null; then \
		apksigner sign --ks ../debug.keystore --ks-key-alias heartwire --ks-pass pass:android --key-pass pass:android --in heartwire-unsigned.apk --out heartwire.apk 2>/dev/null && echo "已签名" || mv heartwire-unsigned.apk heartwire.apk; \
	else \
		mv heartwire-unsigned.apk heartwire.apk 2>/dev/null || echo "未签名"; \
	fi
	@echo "================================"
	@ls -lh build/apk/heartwire.apk
	@echo "================================"

# 完整APK构建
apk: android-apk
	@echo ""
	@echo "======================================"
	@echo "  APK 构建完成"
	@echo "======================================"
	@if [ -f $(SIGNED_APK) ]; then \
		echo "  输出: $(SIGNED_APK)"; \
		echo "  大小: $$(ls -lh $(SIGNED_APK) | awk '{print $$5}')"; \
	else \
		echo "  注意: APK构建需要完整的Android SDK配置"; \
		echo "  "; \
		echo "  环境变量:"; \
		echo "    export ANDROID_SDK=~/Android/Sdk"; \
		echo "    export ANDROID_NDK=\$$(ANDROID_SDK)/ndk/25.2.9519653"; \
		echo "  "; \
		echo "  步骤:"; \
		echo "    1. 安装Android SDK和NDK"; \
		echo "    2. 下载SDL2 Android源码"; \
		echo "    3. 创建签名密钥库"; \
		echo "    4. 重新运行: make apk"; \
	fi
	@echo "======================================"
	@echo ""

# 安装到设备
android-install: apk
	@echo "安装到设备..."
	@if command -v adb >/dev/null 2>&1; then \
		adb install -r $(SIGNED_APK); \
	else \
		echo "adb未找到，请安装Android SDK Platform Tools"; \
	fi

# ==================== 资源处理 ====================
assets:
	@mkdir -p $(ASSET_DIR)/fonts
	@mkdir -p $(ASSET_DIR)/images
	@mkdir -p $(ASSET_DIR)/audio
	@echo "资源目录已创建"

# ==================== 帮助 ====================
help:
	@echo ""
	@echo "《心之连结》构建系统"
	@echo ""
	@echo "使用方法:"
	@echo "  make            - 构建桌面版"
	@echo "  make run        - 构建并运行"
	@echo "  make debug      - 调试构建"
	@echo "  make release    - 发布构建"
	@echo "  make clean      - 清理构建文件"
	@echo ""
	@echo "Android构建:"
	@echo "  make apk        - 构建Android APK"
	@echo "  make android-ndk    - 仅构建NDK库"
	@echo "  make android-install - 安装到设备"
	@echo ""
	@echo "环境变量:"
	@echo "  ANDROID_SDK     - Android SDK路径"
	@echo "  ANDROID_NDK     - Android NDK路径"
	@echo "  KEYSTORE        - 签名密钥库文件"
	@echo ""
	@echo "示例:"
	@echo "  export ANDROID_SDK=~/Android/Sdk"
	@echo "  export ANDROID_NDK=\$$(ANDROID_SDK)/ndk/25.2.9519653"
	@echo "  make apk"
	@echo ""

# ==================== 依赖 ====================
-include $(OBJS:.o=.d)

$(BUILD_DIR)/%.d: $(SRC_DIR)/%.c
	@mkdir -p $(dir $@)
	@$(CC) $(CFLAGS) $(SDL_CFLAGS) -I$(INC_DIR) -MM $< -MT $(@:.d=.o) -MF $@
