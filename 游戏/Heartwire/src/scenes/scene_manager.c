/**
 * 场景管理器实现
 */

#include "scenes.h"
#include <stdlib.h>
#include <string.h>

// 场景注册表
static Scene* g_scenes[16] = {0};
static int g_scene_count = 0;

// ==================== 初始化 ====================
void scenes_init(void) {
    g_scene_count = 0;
    memset(g_scenes, 0, sizeof(g_scenes));
    
    // 预创建所有场景
    // 注意：场景会在需要时才真正初始化
    
    SDL_Log("场景系统初始化完成");
}

// ==================== 清理 ====================
void scenes_cleanup(void) {
    for (int i = 0; i < g_scene_count; i++) {
        if (g_scenes[i]) {
            if (g_scenes[i]->cleanup) {
                g_scenes[i]->cleanup(g_scenes[i]);
            }
            free(g_scenes[i]);
            g_scenes[i] = NULL;
        }
    }
    g_scene_count = 0;
    
    SDL_Log("场景系统清理完成");
}

// ==================== 获取场景 ====================
Scene* scenes_get(SceneID id) {
    if (id < 0 || id >= g_scene_count) return NULL;
    return g_scenes[id];
}

// ==================== 场景转换 ====================
void scenes_transition_to(SceneID id) {
    Scene* scene = NULL;
    
    // 根据场景ID创建对应场景
    switch (id) {
        case SCENE_TITLE:
            scene = scene_title_create();
            break;
        case SCENE_MAIN_MENU:
            scene = scene_main_menu_create();
            break;
        case SCENE_NEW_GAME:
            scene = scene_new_game_create();
            break;
        case SCENE_SETTINGS:
            scene = scene_settings_create();
            break;
        case SCENE_SAVE_LOAD:
            scene = scene_save_load_create();
            break;
        case SCENE_PROLOGUE:
            scene = scene_prologue_create();
            break;
        case SCENE_ENDING:
            scene = scene_ending_create();
            break;
        default:
            scene = scenes_get(id);
            break;
    }
    
    if (scene) {
        engine_set_scene(scene);
    }
}
