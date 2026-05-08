# 构建心之连结游戏

LOCAL_PATH := $(call my-dir)

# ==================== SDL3 预编译库 ====================
include $(CLEAR_VARS)
LOCAL_MODULE := SDL3
LOCAL_SRC_FILES := $(LOCAL_PATH)/build/android/lib/arm64-v8a/libSDL3.so
LOCAL_EXPORT_C_INCLUDES := $(LOCAL_PATH)/SDL3/include
include $(PREBUILT_SHARED_LIBRARY)

include $(CLEAR_VARS)
LOCAL_MODULE := SDL3_image
LOCAL_SRC_FILES := $(LOCAL_PATH)/build/android/lib/arm64-v8a/libSDL3_image.so
LOCAL_EXPORT_C_INCLUDES := $(LOCAL_PATH)/SDL3_image/include
include $(PREBUILT_SHARED_LIBRARY)

include $(CLEAR_VARS)
LOCAL_MODULE := SDL3_ttf
LOCAL_SRC_FILES := $(LOCAL_PATH)/build/android/lib/arm64-v8a/libSDL3_ttf.so
LOCAL_EXPORT_C_INCLUDES := $(LOCAL_PATH)/SDL3_ttf/include
include $(PREBUILT_SHARED_LIBRARY)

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
    src/scenes/old_warehouse.c \
    src/scenes/clock_tower.c \
    src/scenes/forget_swamp.c \
    src/scenes/waiting_room.c \
    src/scenes/heart_door.c \
    src/scenes/healing.c \
    src/scenes/return_scene.c \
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
