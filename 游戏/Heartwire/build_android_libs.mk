# 统一构建所有 SDL3 库和游戏

LOCAL_PATH := $(call my-dir)

# ==================== SDL3 核心库 ====================
include $(CLEAR_VARS)
LOCAL_MODULE := SDL3
LOCAL_C_INCLUDES := $(LOCAL_PATH)/SDL3/include
LOCAL_EXPORT_C_INCLUDES := $(LOCAL_PATH)/SDL3/include

LOCAL_SRC_FILES := \
    $(subst $(LOCAL_PATH)/,,$(wildcard $(LOCAL_PATH)/SDL3/src/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/audio/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/audio/android/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/audio/dummy/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/audio/aaudio/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/audio/openslES/*.c) \
    $(LOCAL_PATH)/SDL3/src/atomic/SDL_atomic.c.arm \
    $(LOCAL_PATH)/SDL3/src/atomic/SDL_spinlock.c.arm \
    $(wildcard $(LOCAL_PATH)/SDL3/src/camera/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/camera/android/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/camera/dummy/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/core/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/core/android/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/cpuinfo/*.c) \
    $(LOCAL_PATH)/SDL3/src/dialog/SDL_dialog.c \
    $(LOCAL_PATH)/SDL3/src/dialog/SDL_dialog_utils.c \
    $(LOCAL_PATH)/SDL3/src/dialog/android/SDL_androiddialog.c \
    $(wildcard $(LOCAL_PATH)/SDL3/src/dynapi/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/events/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/io/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/io/generic/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/gpu/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/gpu/vulkan/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/gpu/xr/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/haptic/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/haptic/android/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/haptic/dummy/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/haptic/hidapi/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/hidapi/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/hidapi/android/*.cpp) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/joystick/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/joystick/android/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/joystick/dummy/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/joystick/hidapi/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/joystick/steam/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/joystick/virtual/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/loadso/dlopen/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/locale/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/locale/android/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/main/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/main/generic/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/misc/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/misc/android/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/power/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/power/android/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/process/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/process/dummy/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/filesystem/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/filesystem/android/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/filesystem/posix/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/sensor/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/sensor/android/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/sensor/dummy/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/render/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/render/*/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/stdlib/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/storage/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/storage/generic/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/thread/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/thread/pthread/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/time/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/time/unix/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/timer/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/timer/unix/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/tray/dummy/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/tray/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/video/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/video/android/*.c) \
    $(wildcard $(LOCAL_PATH)/SDL3/src/video/yuv2rgb/*.c))

LOCAL_CFLAGS := -DGL_GLEXT_PROTOTYPES -Wall -Wextra
LOCAL_LDLIBS := -ldl -lGLESv1_CM -lGLESv2 -lOpenSLES -llog -landroid
LOCAL_LDFLAGS := -Wl,--no-undefined

include $(BUILD_SHARED_LIBRARY)

# ==================== SDL3_image ====================
include $(CLEAR_VARS)
LOCAL_MODULE := SDL3_image
LOCAL_C_INCLUDES := \
    $(LOCAL_PATH)/SDL3/include \
    $(LOCAL_PATH)/SDL3_image/include
LOCAL_EXPORT_C_INCLUDES := $(LOCAL_PATH)/SDL3_image/include

LOCAL_SRC_FILES := \
    $(subst $(LOCAL_PATH)/,,$(wildcard $(LOCAL_PATH)/SDL3_image/src/*.c))

LOCAL_CFLAGS := -DUSE_STBIMAGE -Wall
LOCAL_SHARED_LIBRARIES := SDL3

include $(BUILD_SHARED_LIBRARY)

# ==================== SDL3_ttf ====================
include $(CLEAR_VARS)
LOCAL_MODULE := SDL3_ttf
LOCAL_C_INCLUDES := \
    $(LOCAL_PATH)/SDL3/include \
    $(LOCAL_PATH)/SDL3_ttf/include \
    $(LOCAL_PATH)/SDL3_ttf/external/freetype/include
LOCAL_EXPORT_C_INCLUDES := $(LOCAL_PATH)/SDL3_ttf/include

LOCAL_SRC_FILES := \
    $(subst $(LOCAL_PATH)/,,$(wildcard $(LOCAL_PATH)/SDL3_ttf/src/*.c))

LOCAL_CFLAGS := -Wall
LOCAL_SHARED_LIBRARIES := SDL3

include $(BUILD_SHARED_LIBRARY)

# ==================== Heartwire 游戏 ====================
include $(CLEAR_VARS)
LOCAL_MODULE := heartwire
LOCAL_C_INCLUDES := \
    $(LOCAL_PATH)/include \
    $(LOCAL_PATH)/SDL3/include \
    $(LOCAL_PATH)/SDL3_image/include \
    $(LOCAL_PATH)/SDL3_ttf/include

LOCAL_SRC_FILES := \
    src/main.c \
    src/engine/engine.c \
    src/entities/grassflower.c \
    src/scenes/scene_manager.c \
    src/scenes/title.c \
    src/scenes/main_menu.c \
    src/scenes/new_game.c \
    src/scenes/settings.c \
    src/scenes/save_load.c \
    src/scenes/prologue.c \
    src/scenes/ending.c \
    src/systems/ai_agents.c \
    src/systems/config.c \
    src/systems/line_feedback.c \
    src/systems/mirror_system.c \
    src/systems/rule_wall.c \
    src/systems/spatial_layers.c \
    src/systems/viewport.c \
    src/systems/world_3d.c

LOCAL_CFLAGS := -O2 -Wall -std=c11
LOCAL_LDLIBS := -llog -landroid -lEGL -lGLESv2 -lOpenSLES
LOCAL_SHARED_LIBRARIES := SDL3 SDL3_image SDL3_ttf

include $(BUILD_SHARED_LIBRARY)
