#!/bin/bash
# Termux APK 构建脚本
# 在 Termux 环境中构建 SDL2 Android 应用

set -e

# 配置
PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
BUILD_DIR="$PROJECT_DIR/build/apk"
ANDROID_DIR="$PROJECT_DIR/android"
ASSETS_DIR="$PROJECT_DIR/assets"
NDK_ROOT="${NDK_ROOT:-$HOME/android-ndk-r29}"

# Termux 工具
AAPT=$(which aapt)
AAPT2=$(which aapt2)
D8=$(which d8)
APKSIGNER=$(which apksigner)

# 检查工具
check_tools() {
    echo "检查构建工具..."
    local missing=0
    
    for tool in aapt aapt2 d8 apksigner; do
        if ! which $tool > /dev/null 2>&1; then
            echo "缺少: $tool"
            echo "运行: pkg install $tool"
            missing=1
        fi
    done
    
    if [ ! -d "$NDK_ROOT" ]; then
        echo "缺少 NDK: $NDK_ROOT"
        echo "请下载并解压 NDK"
        missing=1
    fi
    
    if [ $missing -eq 1 ]; then
        exit 1
    fi
    
    echo "✓ 所有工具已就绪"
}

# 检查SDL3 Android源码
check_sdl() {
    echo "检查SDL3..."
    
    if [ ! -d "$PROJECT_DIR/SDL3" ]; then
        echo ""
        echo "========================================"
        echo "  需要下载 SDL3 Android 源码"
        echo "========================================"
        echo ""
        echo "运行以下命令下载："
        echo ""
        echo "  cd $PROJECT_DIR"
        echo "  git clone --depth 1 https://github.com/libsdl-org/SDL.git SDL3"
        echo "  git clone --depth 1 https://github.com/libsdl-org/SDL_image.git SDL3_image"
        echo "  git clone --depth 1 https://github.com/libsdl-org/SDL_ttf.git SDL3_ttf"
        echo ""
        echo "或者使用加速镜像："
        echo "  git clone --depth 1 https://gh-proxy.org/https://github.com/libsdl-org/SDL.git SDL3"
        echo ""
        exit 1
    fi
    
    echo "✓ SDL3 已存在"
}

# 创建目录结构
prepare_dirs() {
    echo "准备目录结构..."
    mkdir -p "$BUILD_DIR"
    mkdir -p "$ANDROID_DIR/libs/arm64-v8a"
    mkdir -p "$ANDROID_DIR/res/values"
    mkdir -p "$ANDROID_DIR/assets"
}

# 生成 AndroidManifest.xml
generate_manifest() {
    echo "生成 AndroidManifest.xml..."
    mkdir -p "$ANDROID_DIR"
    
    cat > "$ANDROID_DIR/AndroidManifest.xml" << 'EOF'
<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="com.heartwire.game"
    android:versionCode="1"
    android:versionName="0.1.0">
    
    <uses-sdk android:minSdkVersion="21" android:targetSdkVersion="33"/>
    <uses-feature android:name="android.hardware.touchscreen" android:required="false"/>
    <uses-feature android:name="android.hardware.gamepad" android:required="false"/>
    
    <application
        android:label="心之连结"
        android:icon="@mipmap/ic_launcher"
        android:allowBackup="true"
        android:hasCode="false">
        
        <activity android:name="android.app.NativeActivity"
            android:label="心之连结"
            android:configChanges="orientation|keyboardHidden|screenSize"
            android:screenOrientation="sensorLandscape"
            android:theme="@android:style/Theme.NoTitleBar.Fullscreen">
            
            <meta-data android:name="android.app.lib_name"
                android:value="heartwire"/>
            
            <intent-filter>
                <action android:name="android.intent.action.MAIN"/>
                <category android:name="android.intent.category.LAUNCHER"/>
            </intent-filter>
        </activity>
    </application>
</manifest>
EOF
}

# 生成 Android.mk
generate_android_mk() {
    echo "生成 Android.mk..."
    mkdir -p "$ANDROID_DIR/jni"
    
    cat > "$ANDROID_DIR/jni/Android.mk" << 'EOF'
LOCAL_PATH := $(call my-dir)

# SDL3
include $(CLEAR_VARS)
LOCAL_MODULE := SDL3
LOCAL_SRC_FILES := ../SDL3/libs/arm64-v8a/libSDL3.so
include $(PREBUILT_SHARED_LIBRARY)

# SDL3_image
include $(CLEAR_VARS)
LOCAL_MODULE := SDL3_image
LOCAL_SRC_FILES := ../SDL3_image/libs/arm64-v8a/libSDL3_image.so
include $(PREBUILT_SHARED_LIBRARY)

# SDL3_ttf
include $(CLEAR_VARS)
LOCAL_MODULE := SDL3_ttf
LOCAL_SRC_FILES := ../SDL3_ttf/libs/arm64-v8a/libSDL3_ttf.so
include $(PREBUILT_SHARED_LIBRARY)

# Heartwire
include $(CLEAR_VARS)
LOCAL_MODULE := heartwire
LOCAL_C_INCLUDES := $(LOCAL_PATH)/../../include
LOCAL_C_INCLUDES += $(LOCAL_PATH)/../SDL3/include
LOCAL_C_INCLUDES += $(LOCAL_PATH)/../SDL3_image/include
LOCAL_C_INCLUDES += $(LOCAL_PATH)/../SDL3_ttf/include

LOCAL_SRC_FILES := \
    main.c \
    engine/engine.c \
    entities/grassflower.c \
    scenes/scene_manager.c \
    scenes/title.c \
    scenes/main_menu.c \
    scenes/new_game.c \
    scenes/settings.c \
    scenes/save_load.c \
    scenes/prologue.c \
    scenes/ending.c \
    systems/ai_agents.c \
    systems/config.c \
    systems/line_feedback.c \
    systems/mirror_system.c \
    systems/rule_wall.c \
    systems/spatial_layers.c \
    systems/viewport.c \
    systems/world_3d.c

LOCAL_LDLIBS := -llog -landroid -lEGL -lGLESv2 -lOpenSLES
LOCAL_SHARED_LIBRARIES := SDL3 SDL3_image SDL3_ttf

include $(BUILD_SHARED_LIBRARY)
EOF
}

# 生成 Application.mk
generate_application_mk() {
    echo "生成 Application.mk..."
    
    cat > "$ANDROID_DIR/jni/Application.mk" << 'EOF'
APP_ABI := arm64-v8a
APP_PLATFORM := android-21
APP_STL := c++_static
APP_CFLAGS := -O2 -Wall -std=c11
APP_LDFLAGS := -Wl,--no-warn-mismatch
EOF
}

# 构建 SDL3 Android 库（简化版）
build_sdl3_libs() {
    echo "构建 SDL3 Android 库..."
    
    # 检查是否有预编译库
    if [ -f "$PROJECT_DIR/SDL3/libs/arm64-v8a/libSDL3.so" ]; then
        echo "✓ SDL3 预编译库已存在"
        return
    fi
    
    # 需要构建 SDL3
    if [ -d "$PROJECT_DIR/SDL3" ]; then
        echo "构建 SDL3..."
        cd "$PROJECT_DIR/SDL3"
        
        # 使用SDL3自带的Android.mk
        mkdir -p jni
        cp Android.mk jni/
        
        cat > jni/Application.mk << 'EOF'
APP_ABI := arm64-v8a
APP_PLATFORM := android-21
APP_STL := c++_static
EOF
        
        $NDK_ROOT/ndk-build NDK_PROJECT_PATH=. APP_BUILD_SCRIPT=./jni/Android.mk || true
        
        mkdir -p libs/arm64-v8a
        cp -f obj/local/arm64-v8a/*.so libs/arm64-v8a/ 2>/dev/null || echo "SDL3 构建需要完整源码配置"
    fi
}
        cp -f obj/local/arm64-v8a/*.so libs/arm64-v8a/ 2>/dev/null || echo "SDL2 构建需要完整源码配置"
    fi
}

# 使用 NDK 构建游戏库
build_game_lib() {
    echo "构建游戏库..."
    cd "$ANDROID_DIR"
    
    # 设置 NDK 路径
    export NDK_PROJECT_PATH=.
    export NDK_APPLICATION_MK=./jni/Application.mk
    
    $NDK_ROOT/ndk-build APP_BUILD_SCRIPT=./jni/Android.mk || {
        echo ""
        echo "构建失败。可能需要："
        echo "1. 确保 SDL3 Android 库存在"
        echo "2. 检查 NDK 配置"
        exit 1
    }
}

# 打包 APK
package_apk() {
    echo "打包 APK..."
    
    local APK_DIR="$BUILD_DIR"
    local UNSIGNED_APK="$APK_DIR/heartwire-unsigned.apk"
    local SIGNED_APK="$APK_DIR/heartwire.apk"
    
    mkdir -p "$APK_DIR"
    
    # 使用 aapt 打包资源
    $AAPT package -f -M "$ANDROID_DIR/AndroidManifest.xml" \
        -S "$ANDROID_DIR/res" \
        -F "$APK_DIR/resources.ap_" || true
    
    # 添加原生库
    mkdir -p "$APK_DIR/lib/arm64-v8a"
    cp -f "$ANDROID_DIR/libs/arm64-v8a/"*.so "$APK_DIR/lib/arm64-v8a/" 2>/dev/null || true
    
    # 添加资源
    if [ -d "$ASSETS_DIR" ]; then
        cp -r "$ASSETS_DIR"/* "$ANDROID_DIR/assets/" 2>/dev/null || true
    fi
    
    # 创建 APK
    cd "$APK_DIR"
    zip -r "$UNSIGNED_APK" lib/ resources.ap_ 2>/dev/null || \
        $AAPT package -f -M "$ANDROID_DIR/AndroidManifest.xml" \
            -S "$ANDROID_DIR/res" \
            -A "$ANDROID_DIR/assets" \
            -F "$UNSIGNED_APK"
    
    # 签名（使用测试密钥）
    echo "签名 APK..."
    
    # 创建测试密钥（如果不存在）
    local KEYSTORE="$PROJECT_DIR/debug.keystore"
    if [ ! -f "$KEYSTORE" ]; then
        keytool -genkey -v -keystore "$KEYSTORE" \
            -alias heartwire \
            -keyalg RSA -keysize 2048 \
            -validity 10000 \
            -storepass android -keypass android \
            -dname "CN=Heartwire, OU=Game, O=Heartwire, L=Unknown, ST=Unknown, C=CN" 2>/dev/null || \
        echo "需要手动创建密钥库"
    fi
    
    if [ -f "$KEYSTORE" ]; then
        $APKSIGNER sign --ks "$KEYSTORE" \
            --ks-key-alias heartwire \
            --ks-pass pass:android \
            --key-pass pass:android \
            --in "$UNSIGNED_APK" \
            --out "$SIGNED_APK"
        
        echo ""
        echo "========================================"
        echo "  APK 构建完成!"
        echo "========================================"
        echo "  输出: $SIGNED_APK"
        ls -lh "$SIGNED_APK" 2>/dev/null || echo "  (文件可能不存在)"
        echo ""
        echo "  安装: adb install $SIGNED_APK"
        echo "========================================"
    else
        echo ""
        echo "未签名 APK: $UNSIGNED_APK"
        echo "需要签名后才能安装"
    fi
}

# 主流程
main() {
    echo ""
    echo "========================================"
    echo "  心之连结 - Termux APK 构建 (SDL3)"
    echo "========================================"
    echo ""
    
    check_tools
    check_sdl
    prepare_dirs
    generate_manifest
    generate_android_mk
    generate_application_mk
    build_sdl3_libs
    
    echo ""
    echo "注意: 完整构建需要 SDL3 Android 库"
    echo ""
    
    # 尝试构建
    build_game_lib || {
        echo ""
        echo "========================================"
        echo "  构建需要 SDL3 Android 库"
        echo "========================================"
        echo ""
        echo "步骤："
        echo "1. 下载 SDL3 Android 源码:"
        echo "   cd $PROJECT_DIR"
        echo "   git clone --depth 1 https://github.com/libsdl-org/SDL.git SDL3"
        echo "   git clone --depth 1 https://github.com/libsdl-org/SDL_image.git SDL3_image"
        echo "   git clone --depth 1 https://github.com/libsdl-org/SDL_ttf.git SDL3_ttf"
        echo ""
        echo "2. 构建 SDL3 Android 库:"
        echo "   cd SDL3 && ndk-build"
        echo ""
        echo "3. 重新运行此脚本"
        echo "========================================"
        exit 1
    }
    
    package_apk
}

main "$@"
