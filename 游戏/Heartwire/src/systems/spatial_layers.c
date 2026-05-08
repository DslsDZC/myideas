/**
 * 三层空间架构实现
 * 玩家视角层 -> 模拟桌面层 -> 游戏世界层
 * 
 * 手机端：模拟桌面是核心功能，让手机"拥有桌面"
 * 电脑端：真正的多窗口
 */

#include "spatial_layers.h"
#include <SDL3/SDL_touch.h>
#include <SDL3/SDL_keyboard.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

// 全局管理器
SpatialManager* g_spatial = NULL;

// 前向声明
static void transition_effect_update(float progress);

// 色调颜色定义
static Color TINT_COLORS[TINT_COUNT] = {
    {150, 180, 220, 255}, // 淡蓝
    {220, 160, 120, 255}, // 暖橙
    {180, 140, 200, 255}, // 淡紫
    {120, 200, 180, 255}, // 青绿
    {220, 150, 180, 255}, // 粉红
    {220, 200, 120, 255}  // 金色
};

static const char* TINT_NAMES[TINT_COUNT] = {
    "淡蓝", "暖橙", "淡紫", "青绿", "粉红", "金色"
};

// ==================== 平台检测 ====================
static bool detect_mobile_platform(void) {
    #ifdef __ANDROID__
    return true;
    #endif
    
    // 检测Termux环境
    if (getenv("TERMUX_VERSION") != NULL) {
        return true;
    }
    
    // 检测触摸屏（SDL3使用SDL_GetTouchDevices）
    int touch_count = 0;
    SDL_TouchID* touches = SDL_GetTouchDevices(&touch_count);
    if (touches && touch_count > 0) {
        SDL_free(touches);
        return true;
    }
    
    return false;
}

// 检测是否有物理键盘（手机端可能外接键盘）
static bool detect_physical_keyboard(void) {
    // SDL3: 检测键盘
    int num_keyboards = 0;
    int num_devices = 0;
    SDL_KeyboardID* keyboards = SDL_GetKeyboards(&num_devices);
    if (keyboards) {
        num_keyboards = num_devices;
        SDL_free(keyboards);
    }
    return num_keyboards > 0;
}

// ==================== 管理器初始化 ====================
void spatial_manager_init(void) {
    g_spatial = (SpatialManager*)calloc(1, sizeof(SpatialManager));
    
    // 平台检测
    g_spatial->is_mobile = detect_mobile_platform();
    g_spatial->platform = g_spatial->is_mobile ? PLATFORM_MOBILE : PLATFORM_DESKTOP;
    
    // 手机端默认显示模式
    g_spatial->mobile_mode = MOBILE_MODE_FULLSCREEN;
    g_spatial->mobile_gyroscope_enabled = false;
    g_spatial->touch_count = 0;
    g_spatial->three_finger_timer = 0;
    g_spatial->three_finger_swipe_y = 0;
    
    // 键盘检测（手机端也可能有外接键盘）
    g_spatial->has_keyboard = detect_physical_keyboard();
    if (g_spatial->is_mobile && g_spatial->has_keyboard) {
        SDL_Log("检测到外接键盘 - 启用键盘快捷键");
    }
    
    // 默认从第三层开始（玩家直接进入一个全屏世界）
    g_spatial->current_layer = LAYER_WORLD;
    g_spatial->focused_world_id = -1;
    g_spatial->split_world_ids[0] = -1;
    g_spatial->split_world_ids[1] = -1;
    
    // 初始化第一层
    g_spatial->player_view.camera_pos = (Vec3){0, 800, 1000};
    g_spatial->player_view.camera_target = (Vec3){0, 0, 0};
    g_spatial->player_view.rotation_y = 0;
    g_spatial->player_view.distance = 1200;
    g_spatial->player_view.panorama_visible = false;
    g_spatial->player_view.panorama_scale = 0.1f;
    
    // 初始化第二层
    g_spatial->desktop.use_real_wallpaper = false;
    g_spatial->desktop.world_count = 0;
    g_spatial->desktop.cross_connection_count = 0;
    g_spatial->desktop.in_cross_world_mode = false;
    
    // 设置桌面图标位置
    {
        int icon_x = 50;
        for (int i = 0; i < 6; i++) {
            g_spatial->desktop.icons[i].preset = (ViewPreset)i;
            g_spatial->desktop.icons[i].position = (Vec2){icon_x, 100};
            g_spatial->desktop.icons[i].hovered = false;
            icon_x += 80;
        }
    }
    
    g_spatial->transitioning = false;
    g_spatial->ctrl_held = false;
    g_spatial->alt_held = false;
    
    const char* platform_str = g_spatial->is_mobile ? "手机端" : "电脑端";
    SDL_Log("三层空间管理器初始化完成 [%s]", platform_str);
}

// ==================== 管理器关闭 ====================
void spatial_manager_shutdown(void) {
    if (!g_spatial) return;
    
    // 销毁所有世界
    for (int i = 0; i < g_spatial->desktop.world_count; i++) {
        ParallelWorld* w = g_spatial->desktop.worlds[i];
        if (w) {
            if (w->world) world3d_destroy(w->world);
            // 电脑端：销毁真实窗口
            if (!g_spatial->is_mobile) {
                if (w->renderer) SDL_DestroyRenderer(w->renderer);
                if (w->window) SDL_DestroyWindow(w->window);
            }
            free(w);
        }
    }
    
    if (g_spatial->desktop.wallpaper_texture) {
        SDL_DestroyTexture(g_spatial->desktop.wallpaper_texture);
    }
    
    free(g_spatial);
    g_spatial = NULL;
}

// ==================== 管理器更新 ====================
void spatial_manager_update(float dt) {
    if (!g_spatial) return;
    
    // 层级切换动画
    if (g_spatial->transitioning) {
        g_spatial->transition_progress += dt * 2.0f;
        
        // 更新过渡效果
        transition_effect_update(g_spatial->transition_progress);
        
        if (g_spatial->transition_progress >= 1.0f) {
            g_spatial->transitioning = false;
            g_spatial->current_layer = g_spatial->transition_to;
            
            // 重置效果参数
            g_spatial->transition_effect.screen_scale = 1.0f;
            g_spatial->transition_effect.fade_alpha = 0.0f;
            g_spatial->transition_effect.vignette_intensity = 0.0f;
            g_spatial->transition_effect.sound_volume = 1.0f;
            g_spatial->transition_effect.sound_pitch = 1.0f;
        }
    }
    
    // 更新当前层级
    switch (g_spatial->current_layer) {
        case LAYER_PLAYER_VIEW:
            // 第一层：全景地图旋转等
            break;
            
        case LAYER_DESKTOP:
            // 第二层：桌面更新
            spatial_update_desktop_lines();
            break;
            
        case LAYER_WORLD:
            // 第三层：更新世界
            if (g_spatial->is_mobile) {
                // 手机端：更新分屏中的两个世界
                if (g_spatial->mobile_mode == MOBILE_MODE_SPLITSCREEN) {
                    for (int i = 0; i < 2; i++) {
                        int wid = g_spatial->split_world_ids[i];
                        if (wid >= 0) {
                            ParallelWorld* w = spatial_get_world(wid);
                            if (w && w->world) {
                                w->visitor_state.total_time += dt;
                            }
                        }
                    }
                } else {
                    // 全屏或双重视角：更新当前世界
                    if (g_spatial->focused_world_id >= 0) {
                        ParallelWorld* w = spatial_get_world(g_spatial->focused_world_id);
                        if (w && w->world) {
                            w->visitor_state.total_time += dt;
                        }
                    }
                }
            } else {
                // 电脑端：更新聚焦的世界
                if (g_spatial->focused_world_id >= 0) {
                    ParallelWorld* w = spatial_get_world(g_spatial->focused_world_id);
                    if (w && w->world) {
                        w->visitor_state.total_time += dt;
                    }
                }
            }
            break;
    }
    
    // 手机端：三指手势检测
    if (g_spatial->is_mobile && g_spatial->touch_count >= 3) {
        g_spatial->three_finger_timer += dt;
    }
}

// ==================== 过渡效果计算 ====================
static void transition_effect_init(SpatialLayer from, SpatialLayer to) {
    TransitionEffect* e = &g_spatial->transition_effect;
    
    // 初始状态
    e->screen_scale = 1.0f;
    e->fade_alpha = 0.0f;
    e->vignette_intensity = 0.0f;
    e->sound_volume = 1.0f;
    e->sound_pitch = 1.0f;
    e->sound_reverb = 0.0f;
    e->sound_lowpass = 0.0f;
    
    // 方向判断
    e->is_ascending = (to < from);  // 层级数值小的是上层
    
    SDL_Log("过渡开始: %d -> %d, 方向: %s", 
        from, to, e->is_ascending ? "向上" : "向下");
}

static void transition_effect_update(float progress) {
    TransitionEffect* e = &g_spatial->transition_effect;
    
    // 缓动函数：先快后慢
    float ease = 1.0f - powf(1.0f - progress, 3.0f);
    
    if (e->is_ascending) {
        // 向上层：画面收缩，声音拉远压扁
        // 前半段：画面开始收缩，声音变低
        // 后半段：画面继续收缩并淡出，声音消失
        
        if (progress < 0.5f) {
            float p = progress * 2.0f;
            e->screen_scale = 1.0f - p * 0.3f;        // 收缩到70%
            e->vignette_intensity = p * 0.6f;         // 暗角增强
            e->sound_pitch = 1.0f - p * 0.3f;         // 音高降低30%
            e->sound_volume = 1.0f - p * 0.2f;        // 音量降低20%
            e->sound_reverb = p * 0.4f;               // 混响增加
        } else {
            float p = (progress - 0.5f) * 2.0f;
            e->screen_scale = 0.7f - p * 0.5f;        // 继续收缩到20%
            e->fade_alpha = p * 0.8f;                 // 淡出
            e->vignette_intensity = 0.6f + p * 0.4f;  // 暗角更强
            e->sound_pitch = 0.7f - p * 0.4f;         // 音高继续降低
            e->sound_volume = 0.8f - p * 0.6f;        // 音量继续降低
            e->sound_lowpass = p * 0.8f;              // 低通滤波增强
            e->sound_reverb = 0.4f + p * 0.4f;        // 混响更强
        }
    } else {
        // 向下层：画面展开，声音从模糊变清晰
        
        if (progress < 0.3f) {
            float p = progress / 0.3f;
            // 从模糊状态开始
            e->fade_alpha = 0.8f - p * 0.4f;
            e->sound_lowpass = 0.8f - p * 0.5f;
            e->sound_reverb = 0.8f - p * 0.3f;
        } else if (progress < 0.7f) {
            float p = (progress - 0.3f) / 0.4f;
            e->fade_alpha = 0.4f - p * 0.3f;
            e->screen_scale = 0.5f + p * 0.4f;
            e->sound_volume = 0.5f + p * 0.4f;
            e->sound_pitch = 0.6f + p * 0.3f;
            e->sound_lowpass = 0.3f - p * 0.2f;
        } else {
            float p = (progress - 0.7f) / 0.3f;
            e->fade_alpha = 0.1f * (1.0f - p);
            e->screen_scale = 0.9f + p * 0.1f;
            e->sound_volume = 0.9f + p * 0.1f;
            e->sound_pitch = 0.9f + p * 0.1f;
            e->sound_reverb *= (1.0f - p);
        }
    }
    
    // 边界限制
    e->screen_scale = fmaxf(0.1f, fminf(1.0f, e->screen_scale));
    e->fade_alpha = fmaxf(0.0f, fminf(1.0f, e->fade_alpha));
    e->vignette_intensity = fmaxf(0.0f, fminf(1.0f, e->vignette_intensity));
    e->sound_volume = fmaxf(0.0f, fminf(1.0f, e->sound_volume));
    e->sound_pitch = fmaxf(0.2f, fminf(1.0f, e->sound_pitch));
}

static void transition_effect_render(void) {
    TransitionEffect* e = &g_spatial->transition_effect;
    
    // 画面收缩效果
    if (e->screen_scale < 1.0f) {
        // 计算黑边区域
        float shrink = 1.0f - e->screen_scale;
        int border_x = (int)(WINDOW_WIDTH * shrink / 2);
        int border_y = (int)(WINDOW_HEIGHT * shrink / 2);
        
        // 黑边
        SDL_SetRenderDrawColor(g_engine->renderer, 0, 0, 0, 255);
        SDL_Rect top = {0, 0, WINDOW_WIDTH, border_y};
        SDL_Rect bottom = {0, WINDOW_HEIGHT - border_y, WINDOW_WIDTH, border_y};
        SDL_Rect left = {0, border_y, border_x, WINDOW_HEIGHT - border_y * 2};
        SDL_Rect right = {WINDOW_WIDTH - border_x, border_y, border_x, WINDOW_HEIGHT - border_y * 2};
        SDL_RenderFillRect(g_engine->renderer, &top);
        SDL_RenderFillRect(g_engine->renderer, &bottom);
        SDL_RenderFillRect(g_engine->renderer, &left);
        SDL_RenderFillRect(g_engine->renderer, &right);
    }
    
    // 暗角效果
    if (e->vignette_intensity > 0.0f) {
        // 从四角向中心渐变暗
        int cx = WINDOW_WIDTH / 2;
        int cy = WINDOW_HEIGHT / 2;
        float max_dist = sqrtf((float)(cx * cx + cy * cy));
        
        for (int corner = 0; corner < 4; corner++) {
            int ox = (corner % 2 == 0) ? 0 : WINDOW_WIDTH;
            int oy = (corner < 2) ? 0 : WINDOW_HEIGHT;
            
            // 简化：用多个半透明矩形模拟
            for (int i = 0; i < 5; i++) {
                float t = i / 5.0f;
                int size = (int)(150 * t * e->vignette_intensity);
                Uint8 alpha = (Uint8)(80 * t * e->vignette_intensity);
                
                SDL_SetRenderDrawBlendMode(g_engine->renderer, SDL_BLENDMODE_BLEND);
                SDL_SetRenderDrawColor(g_engine->renderer, 0, 0, 0, alpha);
                
                SDL_Rect r;
                if (corner == 0) r = (SDL_Rect){0, 0, size, size};
                else if (corner == 1) r = (SDL_Rect){WINDOW_WIDTH - size, 0, size, size};
                else if (corner == 2) r = (SDL_Rect){0, WINDOW_HEIGHT - size, size, size};
                else r = (SDL_Rect){WINDOW_WIDTH - size, WINDOW_HEIGHT - size, size, size};
                
                SDL_RenderFillRect(g_engine->renderer, &r);
            }
        }
    }
    
    // 淡出效果
    if (e->fade_alpha > 0.0f) {
        SDL_SetRenderDrawBlendMode(g_engine->renderer, SDL_BLENDMODE_BLEND);
        SDL_SetRenderDrawColor(g_engine->renderer, 0, 0, 10, (Uint8)(e->fade_alpha * 255));
        SDL_Rect full = {0, 0, WINDOW_WIDTH, WINDOW_HEIGHT};
        SDL_RenderFillRect(g_engine->renderer, &full);
        SDL_SetRenderDrawBlendMode(g_engine->renderer, SDL_BLENDMODE_NONE);
    }
}

// ==================== 层级切换 ====================
void spatial_enter_player_view(void) {
    if (g_spatial->current_layer == LAYER_PLAYER_VIEW) return;
    
    g_spatial->transitioning = true;
    g_spatial->transition_progress = 0;
    g_spatial->transition_from = g_spatial->current_layer;
    g_spatial->transition_to = LAYER_PLAYER_VIEW;
    
    transition_effect_init(g_spatial->current_layer, LAYER_PLAYER_VIEW);
    
    engine_record_memory(MEM_SCENE_ENTER, -1, -1, "player_view_layer");
}

void spatial_enter_desktop(void) {
    if (g_spatial->current_layer == LAYER_DESKTOP) return;
    
    g_spatial->transitioning = true;
    g_spatial->transition_progress = 0;
    g_spatial->transition_from = g_spatial->current_layer;
    g_spatial->transition_to = LAYER_DESKTOP;
    
    transition_effect_init(g_spatial->current_layer, LAYER_DESKTOP);
    
    engine_record_memory(MEM_SCENE_ENTER, -1, -1, "desktop_layer");
}

void spatial_focus_world(int world_id) {
    if (world_id < 0 || world_id >= g_spatial->desktop.world_count) return;
    
    // 从桌面层进入世界层
    if (g_spatial->current_layer == LAYER_DESKTOP) {
        g_spatial->transitioning = true;
        g_spatial->transition_progress = 0;
        g_spatial->transition_from = LAYER_DESKTOP;
        g_spatial->transition_to = LAYER_WORLD;
        
        transition_effect_init(LAYER_DESKTOP, LAYER_WORLD);
    }
    
    g_spatial->focused_world_id = world_id;
    g_spatial->current_layer = LAYER_WORLD;
    
    // 电脑端：切换窗口焦点
    if (!g_spatial->is_mobile) {
        for (int i = 0; i < g_spatial->desktop.world_count; i++) {
            ParallelWorld* w = g_spatial->desktop.worlds[i];
            if (w && w->window) {
                if (i == world_id) {
                    SDL_RaiseWindow(w->window);
                    SDL_RaiseWindow(w->window);
                }
            }
        }
    }
}

// ==================== 创建世界 ====================
ParallelWorld* spatial_create_world(ViewPreset preset) {
    if (g_spatial->desktop.world_count >= MAX_WORLDS) return NULL;
    
    ParallelWorld* world = (ParallelWorld*)calloc(1, sizeof(ParallelWorld));
    
    int id = g_spatial->desktop.world_count;
    world->id = id;
    world->active = true;
    world->initial_preset = preset;
    world->minimized = false;
    world->maximized = false;
    world->in_split_view = false;
    world->split_position = 0;
    
    // 创建独立的世界实例
    world->world = world3d_create();
    
    // 分配色调
    world->tint = (WorldTint)(id % TINT_COUNT);
    world->tint_color = TINT_COLORS[world->tint];
    strcpy(world->tint_name, TINT_NAMES[world->tint]);
    
    // 初始化访客状态
    world->visitor_state.position = (Vec2){WINDOW_WIDTH / 2, WINDOW_HEIGHT / 2};
    world->visitor_state.hearts_connected = 0;
    world->visitor_state.total_time = 0;
    world->visitor_state.completed = false;
    
    world->internal_connections = 0;
    world->cross_world_connections = 0;
    
    // ===== 平台区分 =====
    if (g_spatial->is_mobile) {
        // 手机端：虚拟窗口（不创建真实SDL窗口）
        world->window = NULL;
        world->renderer = NULL;
        
        // 虚拟窗口位置（在模拟桌面内）
        int vw_x = 50 + (id % 3) * 250;
        int vw_y = 150 + (id / 3) * 180;
        world->virtual_bounds = (Rect){vw_x, vw_y, 200, 150};
        world->bounds = (Rect){0, 0, WINDOW_WIDTH, WINDOW_HEIGHT};
        
        SDL_Log("创建平行世界 %d [手机端-虚拟窗口], 色调: %s", id, world->tint_name);
    } else {
        // 电脑端：创建真实窗口
        char title[64];
        snprintf(title, 63, "心之连结 - 世界 %d [%s]", id + 1, world->tint_name);
        
        int win_x = 100 + (id % 4) * 340;
        int win_y = 100 + (id / 4) * 280;
        
        world->window = SDL_CreateWindow(
            title,
            640, 480,
            SDL_WINDOW_RESIZABLE
        );
        
        if (world->window) {
            SDL_SetWindowPosition(world->window, win_x, win_y);
            world->renderer = SDL_CreateRenderer(world->window, NULL);
            if (world->renderer) {
                SDL_SetRenderVSync(world->renderer, 1);
            }
            world->bounds = (Rect){win_x, win_y, 640, 480};
        }
        
        SDL_Log("创建平行世界 %d [电脑端-真实窗口], 色调: %s", id, world->tint_name);
    }
    
    g_spatial->desktop.worlds[g_spatial->desktop.world_count++] = world;
    
    // 更新全景地图区块
    float angle = (id * 2.0f * 3.14159f) / MAX_WORLDS;
    g_spatial->player_view.panorama_regions[id].world_id = id;
    g_spatial->player_view.panorama_regions[id].position = (Vec3){
        cosf(angle) * 400,
        0,
        sinf(angle) * 400
    };
    g_spatial->player_view.panorama_regions[id].scale = 0.1f;
    
    engine_record_memory(MEM_DIALOG, id, preset, "world_created");
    
    return world;
}

// ==================== 销毁世界 ====================
void spatial_destroy_world(int world_id) {
    if (world_id < 0 || world_id >= g_spatial->desktop.world_count) return;
    
    ParallelWorld* w = g_spatial->desktop.worlds[world_id];
    if (!w) return;
    
    // 销毁世界实例
    if (w->world) world3d_destroy(w->world);
    
    // 电脑端：销毁真实窗口
    if (!g_spatial->is_mobile) {
        if (w->renderer) SDL_DestroyRenderer(w->renderer);
        if (w->window) SDL_DestroyWindow(w->window);
    }
    
    free(w);
    g_spatial->desktop.worlds[world_id] = NULL;
    
    // 如果这是当前聚焦的世界
    if (g_spatial->focused_world_id == world_id) {
        g_spatial->focused_world_id = -1;
        spatial_enter_desktop();
    }
    
    // 如果在分屏中
    if (g_spatial->split_world_ids[0] == world_id) {
        g_spatial->split_world_ids[0] = -1;
    }
    if (g_spatial->split_world_ids[1] == world_id) {
        g_spatial->split_world_ids[1] = -1;
    }
    
    SDL_Log("销毁平行世界 %d", world_id);
}

// ==================== 获取世界 ====================
ParallelWorld* spatial_get_world(int world_id) {
    if (world_id < 0 || world_id >= g_spatial->desktop.world_count) return NULL;
    return g_spatial->desktop.worlds[world_id];
}

// ==================== 跨世界连线 ====================
void spatial_start_cross_world_line(int world_id, int node_id) {
    g_spatial->desktop.in_cross_world_mode = true;
    g_spatial->desktop.drag_from_world = world_id;
    g_spatial->desktop.drag_from_node = node_id;
    
    // 电脑端：窗口变半透明
    if (!g_spatial->is_mobile) {
        for (int i = 0; i < g_spatial->desktop.world_count; i++) {
            ParallelWorld* w = g_spatial->desktop.worlds[i];
            if (w && w->window) {
                SDL_SetWindowOpacity(w->window, 0.7f);
            }
        }
    }
}

void spatial_update_cross_world_line(Vec2 pos) {
    g_spatial->desktop.drag_current_pos = pos;
}

void spatial_complete_cross_world_line(int world_id, int node_id) {
    if (!g_spatial->desktop.in_cross_world_mode) return;
    
    int from_world = g_spatial->desktop.drag_from_world;
    int from_node = g_spatial->desktop.drag_from_node;
    
    if (from_world != world_id) {
        CrossWorldConnection* conn = &g_spatial->desktop.cross_connections[
            g_spatial->desktop.cross_connection_count++];
        
        conn->id = g_spatial->desktop.cross_connection_count - 1;
        conn->world_a_id = from_world;
        conn->world_b_id = world_id;
        conn->node_a_id = from_node;
        conn->node_b_id = node_id;
        conn->active = true;
        conn->visual_only = false;
        
        // 计算桌面连线痕迹位置
        ParallelWorld* wa = spatial_get_world(from_world);
        ParallelWorld* wb = spatial_get_world(world_id);
        if (wa && wb) {
            if (g_spatial->is_mobile) {
                // 手机端：使用虚拟窗口位置
                conn->desktop_line_start = (Vec2){
                    wa->virtual_bounds.x + wa->virtual_bounds.w / 2,
                    wa->virtual_bounds.y + wa->virtual_bounds.h / 2
                };
                conn->desktop_line_end = (Vec2){
                    wb->virtual_bounds.x + wb->virtual_bounds.w / 2,
                    wb->virtual_bounds.y + wb->virtual_bounds.h / 2
                };
            } else {
                // 电脑端：使用真实窗口位置（屏幕坐标转换）
                conn->desktop_line_start = (Vec2){
                    wa->bounds.x + wa->bounds.w / 2,
                    wa->bounds.y + wa->bounds.h / 2
                };
                conn->desktop_line_end = (Vec2){
                    wb->bounds.x + wb->bounds.w / 2,
                    wb->bounds.y + wb->bounds.h / 2
                };
            }
        }
        
        wa->cross_world_connections++;
        wb->cross_world_connections++;
        
        engine_record_memory(MEM_CONNECT, from_world, world_id, "cross_world");
        SDL_Log("建立跨世界连接: 世界%d <-> 世界%d", from_world, world_id);
    }
    
    // 恢复窗口透明度
    if (!g_spatial->is_mobile) {
        for (int i = 0; i < g_spatial->desktop.world_count; i++) {
            ParallelWorld* w = g_spatial->desktop.worlds[i];
            if (w && w->window) {
                SDL_SetWindowOpacity(w->window, 1.0f);
            }
        }
    }
    
    g_spatial->desktop.in_cross_world_mode = false;
}

void spatial_cancel_cross_world_line(void) {
    if (!g_spatial->is_mobile) {
        for (int i = 0; i < g_spatial->desktop.world_count; i++) {
            ParallelWorld* w = g_spatial->desktop.worlds[i];
            if (w && w->window) {
                SDL_SetWindowOpacity(w->window, 1.0f);
            }
        }
    }
    g_spatial->desktop.in_cross_world_mode = false;
}

// ==================== 更新桌面连线痕迹 ====================
void spatial_update_desktop_lines(void) {
    for (int i = 0; i < g_spatial->desktop.cross_connection_count; i++) {
        CrossWorldConnection* conn = &g_spatial->desktop.cross_connections[i];
        if (!conn->active) continue;
        
        ParallelWorld* wa = spatial_get_world(conn->world_a_id);
        ParallelWorld* wb = spatial_get_world(conn->world_b_id);
        
        if (wa && wb) {
            if (g_spatial->is_mobile) {
                conn->desktop_line_start = (Vec2){
                    wa->virtual_bounds.x + wa->virtual_bounds.w / 2,
                    wa->virtual_bounds.y + wa->virtual_bounds.h / 2
                };
                conn->desktop_line_end = (Vec2){
                    wb->virtual_bounds.x + wb->virtual_bounds.w / 2,
                    wb->virtual_bounds.y + wb->virtual_bounds.h / 2
                };
            } else {
                conn->desktop_line_start = (Vec2){
                    wa->bounds.x + wa->bounds.w / 2,
                    wa->bounds.y + wa->bounds.h / 2
                };
                conn->desktop_line_end = (Vec2){
                    wb->bounds.x + wb->bounds.w / 2,
                    wb->bounds.y + wb->bounds.h / 2
                };
            }
        }
    }
}

// ==================== 手机端专用函数 ====================

void mobile_set_display_mode(MobileDisplayMode mode) {
    g_spatial->mobile_mode = mode;
    
    switch (mode) {
        case MOBILE_MODE_FULLSCREEN:
            // 全屏单世界
            break;
            
        case MOBILE_MODE_SPLITSCREEN:
            // 分屏：设置两个世界
            if (g_spatial->split_world_ids[0] < 0 && g_spatial->desktop.world_count >= 1) {
                g_spatial->split_world_ids[0] = 0;
                g_spatial->desktop.worlds[0]->in_split_view = true;
                g_spatial->desktop.worlds[0]->split_position = 0;
            }
            if (g_spatial->split_world_ids[1] < 0 && g_spatial->desktop.world_count >= 2) {
                g_spatial->split_world_ids[1] = 1;
                g_spatial->desktop.worlds[1]->in_split_view = true;
                g_spatial->desktop.worlds[1]->split_position = 1;
            }
            break;
            
        case MOBILE_MODE_DUAL_VIEW:
            // 双重视角：同一个世界的两个视角
            if (g_spatial->focused_world_id < 0 && g_spatial->desktop.world_count >= 1) {
                g_spatial->focused_world_id = 0;
            }
            g_spatial->mobile_gyroscope_enabled = true;
            break;
    }
}

void mobile_switch_split_world(int position, int world_id) {
    if (position < 0 || position > 1) return;
    
    // 取消之前的世界
    int old_id = g_spatial->split_world_ids[position];
    if (old_id >= 0) {
        ParallelWorld* old_w = spatial_get_world(old_id);
        if (old_w) {
            old_w->in_split_view = false;
        }
    }
    
    // 设置新世界
    g_spatial->split_world_ids[position] = world_id;
    ParallelWorld* w = spatial_get_world(world_id);
    if (w) {
        w->in_split_view = true;
        w->split_position = position;
    }
}

void mobile_handle_gesture(int gesture, Vec2 pos) {
    switch (gesture) {
        case GESTURE_THREE_FINGER:
            // 三指长按 - 切换层级
            if (g_spatial->three_finger_timer >= 1.0f) {
                if (g_spatial->current_layer == LAYER_WORLD) {
                    spatial_enter_desktop();
                } else if (g_spatial->current_layer == LAYER_DESKTOP) {
                    spatial_enter_player_view();
                } else {
                    if (g_spatial->focused_world_id >= 0) {
                        g_spatial->current_layer = LAYER_WORLD;
                    }
                }
                g_spatial->three_finger_timer = 0;
            }
            break;
            
        case GESTURE_SWIPE_UP:
            // 三指上滑 - 进入桌面
            if (g_spatial->touch_count >= 3) {
                spatial_enter_desktop();
            }
            break;
            
        case GESTURE_SWIPE_DOWN:
            // 三指下滑 - 返回视角层
            if (g_spatial->touch_count >= 3) {
                spatial_enter_player_view();
            }
            break;
            
        case GESTURE_DOUBLE_TAP:
            // 双击 - 切换分屏/全屏
            if (g_spatial->mobile_mode == MOBILE_MODE_FULLSCREEN) {
                mobile_set_display_mode(MOBILE_MODE_SPLITSCREEN);
            } else {
                mobile_set_display_mode(MOBILE_MODE_FULLSCREEN);
            }
            break;
            
        case GESTURE_LONG_PRESS:
            // 长按 - 进入跨世界连线模式
            // TODO: 检测是否在节点上
            break;
            
        case GESTURE_PINCH:
            // 双指捏合 - 缩放全景地图
            break;
    }
}

void mobile_render(void) {
    switch (g_spatial->mobile_mode) {
        case MOBILE_MODE_FULLSCREEN:
            // 全屏渲染当前世界
            if (g_spatial->focused_world_id >= 0) {
                ParallelWorld* w = spatial_get_world(g_spatial->focused_world_id);
                if (w && w->world) {
                    Rect vp = {0, 0, WINDOW_WIDTH, WINDOW_HEIGHT};
                    static DetachMode dm;
                    static bool dm_init = false;
                    if (!dm_init) { detach_init(&dm); dm_init = true; }
                    render_world_3d(w->world, &dm, vp);
                }
            }
            break;
            
        case MOBILE_MODE_SPLITSCREEN:
            mobile_render_splitscreen();
            break;
            
        case MOBILE_MODE_DUAL_VIEW:
            mobile_render_dual_view();
            break;
    }
}

void mobile_render_splitscreen(void) {
    // 上半屏
    if (g_spatial->split_world_ids[0] >= 0) {
        ParallelWorld* w = spatial_get_world(g_spatial->split_world_ids[0]);
        if (w && w->world) {
            Rect vp = {0, 0, WINDOW_WIDTH, WINDOW_HEIGHT / 2 - 2};
            static DetachMode dm0;
            static bool dm0_init = false;
            if (!dm0_init) { detach_init(&dm0); dm0_init = true; }
            render_world_3d(w->world, &dm0, vp);
            
            // 色调标记
            render_pixel_rect((Rect){WINDOW_WIDTH - 60, 5, 50, 20}, w->tint_color, true);
        }
    }
    
    // 分隔线
    render_pixel_rect((Rect){0, WINDOW_HEIGHT / 2 - 2, WINDOW_WIDTH, 4}, 
        (Color){60, 70, 80, 255}, true);
    
    // 下半屏
    if (g_spatial->split_world_ids[1] >= 0) {
        ParallelWorld* w = spatial_get_world(g_spatial->split_world_ids[1]);
        if (w && w->world) {
            Rect vp = {0, WINDOW_HEIGHT / 2 + 2, WINDOW_WIDTH, WINDOW_HEIGHT / 2 - 2};
            static DetachMode dm1;
            static bool dm1_init = false;
            if (!dm1_init) { detach_init(&dm1); dm1_init = true; }
            render_world_3d(w->world, &dm1, vp);
            
            // 色调标记
            render_pixel_rect((Rect){WINDOW_WIDTH - 60, WINDOW_HEIGHT / 2 + 7, 50, 20}, 
                w->tint_color, true);
        }
    }
}

void mobile_render_dual_view(void) {
    if (g_spatial->focused_world_id < 0) return;
    
    ParallelWorld* w = spatial_get_world(g_spatial->focused_world_id);
    if (!w || !w->world) return;
    
    // 左半屏：固定正面视角
    {
        Rect vp = {0, 0, WINDOW_WIDTH / 2 - 2, WINDOW_HEIGHT};
        static DetachMode dm_front;
        static bool dm_front_init = false;
        if (!dm_front_init) {
            detach_init(&dm_front);
            dm_front_init = true;
        }
        dm_front.rotation_x = 0;
        dm_front.rotation_y = 0;
        render_world_3d(w->world, &dm_front, vp);
    }
    
    // 分隔线
    render_pixel_rect((Rect){WINDOW_WIDTH / 2 - 2, 0, 4, WINDOW_HEIGHT}, 
        (Color){60, 70, 80, 255}, true);
    
    // 右半屏：陀螺仪控制自由视角
    {
        Rect vp = {WINDOW_WIDTH / 2 + 2, 0, WINDOW_WIDTH / 2 - 2, WINDOW_HEIGHT};
        static DetachMode dm_gyro;
        static bool dm_gyro_init = false;
        if (!dm_gyro_init) {
            detach_init(&dm_gyro);
            dm_gyro_init = true;
        }
        // 陀螺仪角度由外部更新
        render_world_3d(w->world, &dm_gyro, vp);
    }
}

void mobile_cycle_world(void) {
    int next = (g_spatial->focused_world_id + 1) % g_spatial->desktop.world_count;
    spatial_focus_world(next);
}

void mobile_minimize_world(int world_id) {
    ParallelWorld* w = spatial_get_world(world_id);
    if (w) {
        w->minimized = true;
    }
}

void mobile_restore_world(int world_id) {
    ParallelWorld* w = spatial_get_world(world_id);
    if (w) {
        w->minimized = false;
    }
}

void mobile_drag_virtual_window(int world_id, Vec2 delta) {
    ParallelWorld* w = spatial_get_world(world_id);
    if (w && !w->minimized) {
        w->virtual_bounds.x += delta.x;
        w->virtual_bounds.y += delta.y;
        
        // 边界限制
        w->virtual_bounds.x = fmaxf(0, fminf(WINDOW_WIDTH - w->virtual_bounds.w, w->virtual_bounds.x));
        w->virtual_bounds.y = fmaxf(0, fminf(WINDOW_HEIGHT - w->virtual_bounds.h - 60, w->virtual_bounds.y));
    }
}

// ==================== 辅助函数 ====================

Color spatial_get_tint_color(WorldTint tint) {
    if (tint < 0 || tint >= TINT_COUNT) return TINT_COLORS[0];
    return TINT_COLORS[tint];
}

bool spatial_check_world_network_condition(void) {
    if (g_spatial->desktop.world_count < 3) return false;
    if (g_spatial->desktop.cross_connection_count < 3) return false;
    return true;
}

// ==================== 快捷键 ====================

void spatial_shortcut_enter_desktop(void) {
    spatial_enter_desktop();
}

void spatial_shortcut_enter_player_view(void) {
    spatial_enter_player_view();
}

void spatial_shortcut_new_world(void) {
    ViewPreset presets[] = {VIEW_FRONT, VIEW_LEFT, VIEW_RIGHT, VIEW_BACK};
    int preset_idx = g_spatial->desktop.world_count % 4;
    spatial_create_world(presets[preset_idx]);
}

void spatial_shortcut_close_world(void) {
    if (g_spatial->focused_world_id >= 0) {
        spatial_destroy_world(g_spatial->focused_world_id);
    }
}

// ==================== 渲染函数 ====================

void spatial_render_player_view(void) {
    SDL_SetRenderDrawColor(g_engine->renderer, 5, 5, 15, 255);
    SDL_RenderClear(g_engine->renderer);
    
    // 渲染全景地图上的世界区块
    for (int i = 0; i < g_spatial->desktop.world_count; i++) {
        ParallelWorld* w = g_spatial->desktop.worlds[i];
        if (!w) continue;
        
        Vec3 region_pos = g_spatial->player_view.panorama_regions[i].position;
        Vec2 screen_pos = {
            WINDOW_WIDTH / 2 + region_pos.x * 0.5f,
            WINDOW_HEIGHT / 2 + region_pos.z * 0.5f
        };
        
        Color tint = w->tint_color;
        render_pixel_rect((Rect){screen_pos.x - 30, screen_pos.y - 20, 60, 40}, 
            (Color){tint.r, tint.g, tint.b, 180}, true);
        render_pixel_rect((Rect){screen_pos.x - 30, screen_pos.y - 20, 60, 40}, 
            tint, false);
    }
    
    // 渲染跨世界连线
    for (int i = 0; i < g_spatial->desktop.cross_connection_count; i++) {
        CrossWorldConnection* conn = &g_spatial->desktop.cross_connections[i];
        if (!conn->active) continue;
        
        Vec3 pos_a = g_spatial->player_view.panorama_regions[conn->world_a_id].position;
        Vec3 pos_b = g_spatial->player_view.panorama_regions[conn->world_b_id].position;
        
        Vec2 screen_a = {
            WINDOW_WIDTH / 2 + pos_a.x * 0.5f,
            WINDOW_HEIGHT / 2 + pos_a.z * 0.5f
        };
        Vec2 screen_b = {
            WINDOW_WIDTH / 2 + pos_b.x * 0.5f,
            WINDOW_HEIGHT / 2 + pos_b.z * 0.5f
        };
        
        Color line_c = {100, 180, 220, 200};
        render_pixel_line(screen_a, screen_b, line_c);
    }
    
    // 提示（平台区分，手机端有键盘时显示两种方式）
    Color hint = {100, 100, 120, 180};
    if (g_spatial->is_mobile) {
        if (g_spatial->has_keyboard) {
            render_text("玩家视角层 - 三指下滑/Ctrl+Alt+D 进入桌面", 
                (Vec2){20, WINDOW_HEIGHT - 30}, hint, 12);
        } else {
            render_text("玩家视角层 - 三指下滑进入桌面", 
                (Vec2){20, WINDOW_HEIGHT - 30}, hint, 12);
        }
    } else {
        render_text("玩家视角层 - Ctrl+Alt+D 进入桌面", 
            (Vec2){20, WINDOW_HEIGHT - 30}, hint, 12);
    }
}

void spatial_render_desktop(void) {
    SDL_SetRenderDrawColor(g_engine->renderer, 20, 25, 35, 255);
    SDL_RenderClear(g_engine->renderer);
    
    // 扫描线效果（模拟桌面）
    for (int y = 0; y < WINDOW_HEIGHT; y += 4) {
        render_pixel_rect((Rect){0, y, WINDOW_WIDTH, 2}, 
            (Color){30, 35, 45, 50}, true);
    }
    
    // 跨世界连线痕迹
    for (int i = 0; i < g_spatial->desktop.cross_connection_count; i++) {
        CrossWorldConnection* conn = &g_spatial->desktop.cross_connections[i];
        if (!conn->active) continue;
        
        Color line_c = {80, 150, 200, 120};
        render_pixel_line(conn->desktop_line_start, conn->desktop_line_end, line_c);
    }
    
    if (g_spatial->is_mobile) {
        // ===== 手机端：渲染虚拟窗口 =====
        for (int i = 0; i < g_spatial->desktop.world_count; i++) {
            ParallelWorld* w = g_spatial->desktop.worlds[i];
            if (!w || w->minimized) continue;
            
            Rect vb = w->virtual_bounds;
            
            // 窗口边框（色调）
            render_pixel_rect((Rect){vb.x - 2, vb.y - 2, vb.w + 4, vb.h + 4}, 
                w->tint_color, false);
            
            // 窗口内容（缩略渲染）
            if (w->world) {
                // 简化渲染：只渲染节点
                for (int n = 0; n < w->world->node_count; n++) {
                    Node3D* node = w->world->nodes[n];
                    if (node && node->visible) {
                        Vec2 node_screen = {
                            vb.x + node->position.x * vb.w / WINDOW_WIDTH,
                            vb.y + node->position.y * vb.h / WINDOW_HEIGHT
                        };
                        render_pixel_circle(node_screen, 3, node->color, true);
                    }
                }
            }
            
            // 窗口标题
            char title[16];
            snprintf(title, 15, "世界%d", i + 1);
            render_text(title, (Vec2){vb.x + 5, vb.y + 5}, w->tint_color, 10);
        }
    }
    
    // 桌面图标
    const char* icon_labels[] = {"正", "左", "右", "背", "顶", "底"};
    for (int i = 0; i < 6; i++) {
        Vec2 pos = g_spatial->desktop.icons[i].position;
        Color icon_c = g_spatial->desktop.icons[i].hovered ? 
            (Color){80, 100, 120, 220} : (Color){60, 70, 80, 200};
        
        render_pixel_rect((Rect){pos.x, pos.y, 40, 40}, icon_c, true);
        render_pixel_rect((Rect){pos.x, pos.y, 40, 40}, 
            (Color){100, 110, 120, 255}, false);
        render_text(icon_labels[i], (Vec2){pos.x + 12, pos.y + 12}, 
            (Color){180, 180, 190, 255}, 14);
    }
    
    // 任务栏（最小化的窗口）
    for (int i = 0; i < g_spatial->desktop.world_count; i++) {
        ParallelWorld* w = g_spatial->desktop.worlds[i];
        if (!w) continue;
        
        int thumb_x = 20 + i * 60;
        int thumb_y = WINDOW_HEIGHT - 50;
        
        Color thumb_c = w->tint_color;
        render_pixel_rect((Rect){thumb_x, thumb_y, 50, 40}, 
            (Color){thumb_c.r/2, thumb_c.g/2, thumb_c.b/2, 200}, true);
        render_pixel_rect((Rect){thumb_x, thumb_y, 50, 40}, thumb_c, false);
    }
    
    // 提示
    Color hint = {100, 100, 120, 180};
    if (g_spatial->is_mobile) {
        if (g_spatial->has_keyboard) {
            render_text("模拟桌面 - 三指上滑/Ctrl+Alt+H 返回 | 三指双击/Ctrl+N 新建世界", 
                (Vec2){20, 20}, hint, 12);
        } else {
            render_text("模拟桌面 - 三指上滑返回视角层 | 双击图标新建世界", 
                (Vec2){20, 20}, hint, 12);
        }
    } else {
        render_text("模拟桌面 - Ctrl+Alt+H 返回视角层 | Ctrl+N 新建世界", 
            (Vec2){20, 20}, hint, 12);
    }
}

void spatial_render_current_layer(void) {
    if (!g_spatial) return;
    
    // 过渡期间：渲染源层级 + 效果叠加
    if (g_spatial->transitioning) {
        SpatialLayer render_layer = g_spatial->transition_from;
        
        // 后半段切换到目标层级
        if (g_spatial->transition_progress > 0.5f) {
            render_layer = g_spatial->transition_to;
        }
        
        // 渲染当前层级内容
        switch (render_layer) {
            case LAYER_PLAYER_VIEW:
                spatial_render_player_view();
                break;
            case LAYER_DESKTOP:
                spatial_render_desktop();
                break;
            case LAYER_WORLD:
                if (g_spatial->is_mobile) {
                    mobile_render();
                } else {
                    if (g_spatial->focused_world_id >= 0) {
                        ParallelWorld* w = spatial_get_world(g_spatial->focused_world_id);
                        if (w && w->world) {
                            Rect vp = {0, 0, w->bounds.w, w->bounds.h};
                            static DetachMode dm;
                            static bool dm_init = false;
                            if (!dm_init) { detach_init(&dm); dm_init = true; }
                            render_world_3d(w->world, &dm, vp);
                        }
                    }
                }
                break;
        }
        
        // 叠加过渡效果
        transition_effect_render();
    } else {
        // 正常渲染
        switch (g_spatial->current_layer) {
            case LAYER_PLAYER_VIEW:
                spatial_render_player_view();
                break;
                
            case LAYER_DESKTOP:
                spatial_render_desktop();
                break;
                
            case LAYER_WORLD:
                if (g_spatial->is_mobile) {
                    mobile_render();
                } else {
                    // 电脑端：渲染聚焦的世界
                    if (g_spatial->focused_world_id >= 0) {
                        ParallelWorld* w = spatial_get_world(g_spatial->focused_world_id);
                        if (w && w->world) {
                            Rect vp = {0, 0, w->bounds.w, w->bounds.h};
                            static DetachMode dm;
                            static bool dm_init = false;
                            if (!dm_init) { detach_init(&dm); dm_init = true; }
                            render_world_3d(w->world, &dm, vp);
                        }
                    }
                }
                break;
        }
    }
}