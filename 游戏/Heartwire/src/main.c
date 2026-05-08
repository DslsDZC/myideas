/**
 * 《心之连结》主程序入口
 * Heartwire - The Heart's Connection
 * 
 * 一个关于连接的游戏。
 * 连接节点。连接角色。连接记忆。
 * 连接规则。连接玩家与角色。
 * 连接外面的声音与里面的世界。
 */

#include "engine.h"
#include "scenes.h"
#include "config.h"
#include <SDL3/SDL_main.h>
#include <stdio.h>
#include <stdlib.h>

// ==================== 版本信息 ====================
#define GAME_NAME "心之连结"
#define GAME_NAME_EN "Heartwire"
#define VERSION_MAJOR 0
#define VERSION_MINOR 1
#define VERSION_PATCH 0

// ==================== 打印启动信息 ====================
static void print_banner(void) {
    printf("\n");
    printf("  ╔══════════════════════════════════════╗\n");
    printf("  ║                                      ║\n");
    printf("  ║    %s  %s                 ║\n", GAME_NAME, GAME_NAME_EN);
    printf("  ║    The Heart's Connection            ║\n");
    printf("  ║                                      ║\n");
    printf("  ║    Version %d.%d.%d                      ║\n", 
           VERSION_MAJOR, VERSION_MINOR, VERSION_PATCH);
    printf("  ║                                      ║\n");
    printf("  ║    一个关于连接的游戏                  ║\n");
    printf("  ║    你如何连接，世界就如何生长          ║\n");
    printf("  ║                                      ║\n");
    printf("  ╚══════════════════════════════════════╝\n");
    printf("\n");
}

// ==================== 主函数 ====================
int main(int argc, char* argv[]) {
    (void)argc;
    (void)argv;
    
    print_banner();
    
    // 初始化引擎
    if (!engine_init()) {
        fprintf(stderr, "引擎初始化失败\n");
        return 1;
    }

    // 初始化场景系统
    scenes_init();

    // 应用渲染配置
    if (g_config && g_config->rendering.enable_batching) {
        SDL_Log("批处理渲染：启用");
    }
    if (g_config && g_config->rendering.enable_culling) {
        SDL_Log("视锥剔除：启用");
    }
    if (g_config && g_config->rendering.enable_fog) {
        SDL_Log("雾效：启用");
    }
    if (g_config && g_config->rendering.anti_aliased_lines) {
        SDL_Log("抗锯齿线条：启用");
    }
    if (g_config && g_config->rendering.pixel_art_shading) {
        SDL_Log("像素艺术着色：启用");
    }
    
    // 从启动界面开始
    Scene* title = scene_title_create();
    engine_set_scene(title);
    
    g_engine->game_started = true;
    
    // 主循环
    engine_run();
    
    // 清理
    scenes_cleanup();
    engine_cleanup();
    
    printf("\n");
    printf("  屏幕外面，是你的世界。\n");
    printf("  屏幕里面，是他们的世界。\n");
    printf("  你们曾经连在一起。\n");
    printf("  现在也是。\n");
    printf("\n");
    
    return 0;
}
