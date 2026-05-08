# 构建 SDL3_ttf（简化版，不使用harfbuzz）

LOCAL_PATH := $(call my-dir)

# SDL3 预编译库
include $(CLEAR_VARS)
LOCAL_MODULE := SDL3
LOCAL_SRC_FILES := $(LOCAL_PATH)/build/android/obj/local/arm64-v8a/libSDL3.so
LOCAL_EXPORT_C_INCLUDES := $(LOCAL_PATH)/SDL3/include
include $(PREBUILT_SHARED_LIBRARY)

# ==================== FreeType ====================
include $(CLEAR_VARS)
LOCAL_MODULE := freetype

FT_SRC := $(LOCAL_PATH)/SDL3_ttf/external/freetype

LOCAL_C_INCLUDES := \
    $(FT_SRC)/include

LOCAL_SRC_FILES := \
    $(FT_SRC)/src/autofit/autofit.c \
    $(FT_SRC)/src/base/ftadvanc.c \
    $(FT_SRC)/src/base/ftbase.c \
    $(FT_SRC)/src/base/ftbbox.c \
    $(FT_SRC)/src/base/ftbdf.c \
    $(FT_SRC)/src/base/ftbitmap.c \
    $(FT_SRC)/src/base/ftcalc.c \
    $(FT_SRC)/src/base/ftcid.c \
    $(FT_SRC)/src/base/ftcolor.c \
    $(FT_SRC)/src/base/ftdbgmem.c \
    $(FT_SRC)/src/base/ftdebug.c \
    $(FT_SRC)/src/base/fterrors.c \
    $(FT_SRC)/src/base/ftfntfmt.c \
    $(FT_SRC)/src/base/ftfstype.c \
    $(FT_SRC)/src/base/ftgasp.c \
    $(FT_SRC)/src/base/ftgloadr.c \
    $(FT_SRC)/src/base/ftglyph.c \
    $(FT_SRC)/src/base/ftgxval.c \
    $(FT_SRC)/src/base/fthash.c \
    $(FT_SRC)/src/base/ftinit.c \
    $(FT_SRC)/src/base/ftlcdfil.c \
    $(FT_SRC)/src/base/ftmm.c \
    $(FT_SRC)/src/base/ftobjs.c \
    $(FT_SRC)/src/base/ftotval.c \
    $(FT_SRC)/src/base/ftoutln.c \
    $(FT_SRC)/src/base/ftpatent.c \
    $(FT_SRC)/src/base/ftpfr.c \
    $(FT_SRC)/src/base/ftpsprop.c \
    $(FT_SRC)/src/base/ftrfork.c \
    $(FT_SRC)/src/base/ftsnames.c \
    $(FT_SRC)/src/base/ftstream.c \
    $(FT_SRC)/src/base/ftstroke.c \
    $(FT_SRC)/src/base/ftsynth.c \
    $(FT_SRC)/src/base/ftsystem.c \
    $(FT_SRC)/src/base/fttrigon.c \
    $(FT_SRC)/src/base/fttype1.c \
    $(FT_SRC)/src/base/ftutil.c \
    $(FT_SRC)/src/base/ftwinfnt.c \
    $(FT_SRC)/src/base/md5.c \
    $(FT_SRC)/src/bdf/bdf.c \
    $(FT_SRC)/src/bzip2/ftbzip2.c \
    $(FT_SRC)/src/cache/ftcache.c \
    $(FT_SRC)/src/cff/cff.c \
    $(FT_SRC)/src/cid/type1cid.c \
    $(FT_SRC)/src/gzip/ftgzip.c \
    $(FT_SRC)/src/gxvalid/gxvbsln.c \
    $(FT_SRC)/src/gxvalid/gxvcommn.c \
    $(FT_SRC)/src/gxvalid/gxvfeat.c \
    $(FT_SRC)/src/gxvalid/gxvjust.c \
    $(FT_SRC)/src/gxvalid/gxvkern.c \
    $(FT_SRC)/src/gxvalid/gxvlcar.c \
    $(FT_SRC)/src/gxvalid/gxvmod.c \
    $(FT_SRC)/src/gxvalid/gxvmort.c \
    $(FT_SRC)/src/gxvalid/gxvmort0.c \
    $(FT_SRC)/src/gxvalid/gxvmort1.c \
    $(FT_SRC)/src/gxvalid/gxvmort2.c \
    $(FT_SRC)/src/gxvalid/gxvmort4.c \
    $(FT_SRC)/src/gxvalid/gxvmort5.c \
    $(FT_SRC)/src/gxvalid/gxvmorx.c \
    $(FT_SRC)/src/gxvalid/gxvmorx0.c \
    $(FT_SRC)/src/gxvalid/gxvmorx1.c \
    $(FT_SRC)/src/gxvalid/gxvmorx2.c \
    $(FT_SRC)/src/gxvalid/gxvmorx4.c \
    $(FT_SRC)/src/gxvalid/gxvmorx5.c \
    $(FT_SRC)/src/gxvalid/gxvopbd.c \
    $(FT_SRC)/src/gxvalid/gxvprop.c \
    $(FT_SRC)/src/gxvalid/gxvtrak.c \
    $(FT_SRC)/src/hvf/hvf.c \
    $(FT_SRC)/src/hvf/hvfdrv.c \
    $(FT_SRC)/src/hvf/hvfload.c \
    $(FT_SRC)/src/hvf/hvfobjs.c \
    $(FT_SRC)/src/lzw/ftlzw.c \
    $(FT_SRC)/src/otvalid/otvbase.c \
    $(FT_SRC)/src/otvalid/otvcommn.c \
    $(FT_SRC)/src/otvalid/otvgdef.c \
    $(FT_SRC)/src/otvalid/otvgpos.c \
    $(FT_SRC)/src/otvalid/otvgsub.c \
    $(FT_SRC)/src/otvalid/otvjstf.c \
    $(FT_SRC)/src/otvalid/otvmath.c \
    $(FT_SRC)/src/otvalid/otvmod.c \
    $(FT_SRC)/src/pcf/pcf.c \
    $(FT_SRC)/src/pfr/pfr.c \
    $(FT_SRC)/src/psaux/psaux.c \
    $(FT_SRC)/src/pshinter/pshinter.c \
    $(FT_SRC)/src/psnames/psnames.c \
    $(FT_SRC)/src/raster/raster.c \
    $(FT_SRC)/src/sdf/sdf.c \
    $(FT_SRC)/src/sfnt/sfnt.c \
    $(FT_SRC)/src/smooth/smooth.c \
    $(FT_SRC)/src/svg/svg.c \
    $(FT_SRC)/src/truetype/truetype.c \
    $(FT_SRC)/src/type1/type1.c \
    $(FT_SRC)/src/type42/type42.c \
    $(FT_SRC)/src/winfonts/winfnt.c

LOCAL_CFLAGS := -O2 -DFT2_BUILD_LIBRARY

include $(BUILD_STATIC_LIBRARY)

# ==================== SDL3_ttf ====================
include $(CLEAR_VARS)
LOCAL_MODULE := SDL3_ttf

TTF_SRC := $(LOCAL_PATH)/SDL3_ttf

LOCAL_C_INCLUDES := \
    $(LOCAL_PATH)/SDL3/include \
    $(TTF_SRC)/include \
    $(TTF_SRC)/external/freetype/include

LOCAL_SRC_FILES := \
    $(TTF_SRC)/src/SDL_ttf.c \
    $(TTF_SRC)/src/SDL_hashtable.c \
    $(TTF_SRC)/src/SDL_hashtable_ttf.c \
    $(TTF_SRC)/src/SDL_gpu_textengine.c \
    $(TTF_SRC)/src/SDL_renderer_textengine.c \
    $(TTF_SRC)/src/SDL_surface_textengine.c

LOCAL_CFLAGS := -O2

LOCAL_STATIC_LIBRARIES := freetype
LOCAL_SHARED_LIBRARIES := SDL3

include $(BUILD_SHARED_LIBRARY)