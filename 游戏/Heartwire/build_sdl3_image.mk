# 构建 SDL3_image（使用预编译的 SDL3）

LOCAL_PATH := $(call my-dir)

# SDL3 预编译库
include $(CLEAR_VARS)
LOCAL_MODULE := SDL3
LOCAL_SRC_FILES := $(LOCAL_PATH)/build/android/obj/local/arm64-v8a/libSDL3.so
LOCAL_EXPORT_C_INCLUDES := $(LOCAL_PATH)/SDL3/include
include $(PREBUILT_SHARED_LIBRARY)

# SDL3_image
SDL_IMAGE_LOCAL_PATH := $(LOCAL_PATH)/SDL3_image

include $(CLEAR_VARS)
LOCAL_MODULE := SDL3_image
LOCAL_SRC_FILES := \
    $(SDL_IMAGE_LOCAL_PATH)/src/IMG.c \
    $(SDL_IMAGE_LOCAL_PATH)/src/IMG_ani.c \
    $(SDL_IMAGE_LOCAL_PATH)/src/IMG_anim_decoder.c \
    $(SDL_IMAGE_LOCAL_PATH)/src/IMG_anim_encoder.c \
    $(SDL_IMAGE_LOCAL_PATH)/src/IMG_avif.c \
    $(SDL_IMAGE_LOCAL_PATH)/src/IMG_bmp.c \
    $(SDL_IMAGE_LOCAL_PATH)/src/IMG_gif.c \
    $(SDL_IMAGE_LOCAL_PATH)/src/IMG_gpu.c \
    $(SDL_IMAGE_LOCAL_PATH)/src/IMG_jpg.c \
    $(SDL_IMAGE_LOCAL_PATH)/src/IMG_jxl.c \
    $(SDL_IMAGE_LOCAL_PATH)/src/IMG_lbm.c \
    $(SDL_IMAGE_LOCAL_PATH)/src/IMG_libpng.c \
    $(SDL_IMAGE_LOCAL_PATH)/src/IMG_pcx.c \
    $(SDL_IMAGE_LOCAL_PATH)/src/IMG_png.c \
    $(SDL_IMAGE_LOCAL_PATH)/src/IMG_pnm.c \
    $(SDL_IMAGE_LOCAL_PATH)/src/IMG_qoi.c \
    $(SDL_IMAGE_LOCAL_PATH)/src/IMG_stb.c \
    $(SDL_IMAGE_LOCAL_PATH)/src/IMG_svg.c \
    $(SDL_IMAGE_LOCAL_PATH)/src/IMG_tga.c \
    $(SDL_IMAGE_LOCAL_PATH)/src/IMG_tif.c \
    $(SDL_IMAGE_LOCAL_PATH)/src/IMG_webp.c \
    $(SDL_IMAGE_LOCAL_PATH)/src/IMG_xcf.c \
    $(SDL_IMAGE_LOCAL_PATH)/src/IMG_xpm.c \
    $(SDL_IMAGE_LOCAL_PATH)/src/IMG_xv.c \
    $(SDL_IMAGE_LOCAL_PATH)/src/IMG_xxx.c \
    $(SDL_IMAGE_LOCAL_PATH)/src/xmlman.c

LOCAL_C_INCLUDES := \
    $(LOCAL_PATH)/SDL3/include \
    $(SDL_IMAGE_LOCAL_PATH)/include

LOCAL_CFLAGS := -DLOAD_JPG -DLOAD_PNG -DUSE_STBIMAGE -O2

LOCAL_SHARED_LIBRARIES := SDL3

include $(BUILD_SHARED_LIBRARY)