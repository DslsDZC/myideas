/**
 * 结局场景 - 世界记忆返还
 * 显示玩家的"第一次"列表
 */

#include "scenes.h"
#include "engine.h"
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <math.h>

// ==================== 辅助函数 ====================
static void format_time(char* buf, uint32_t seconds) {
    int mins = seconds / 60;
    int secs = seconds % 60;
    if (mins > 0) {
        sprintf(buf, "%d分%d秒", mins, secs);
    } else {
        sprintf(buf, "%d秒", secs);
    }
}

static void add_first_time(EndingData* data, const char* desc, uint32_t ts) {
    if (data->first_time_count >= 32) return;
    
    // 检查是否已存在
    for (int i = 0; i < data->first_time_count; i++) {
        if (strcmp(data->first_times[i].description, desc) == 0) {
            return;
        }
    }
    
    int idx = data->first_time_count++;
    data->first_times[idx].recorded = true;
    data->first_times[idx].timestamp = ts;
    strncpy(data->first_times[idx].description, desc, 127);
}

// ==================== 场景初始化 ====================
static void ending_init(Scene* scene) {
    EndingData* data = (EndingData*)scene->data;
    if (data) return; // 已初始化
    
    data = (EndingData*)calloc(1, sizeof(EndingData));
    scene->data = data;
    
    data->phase = 0;
    data->phase_timer = 0;
    data->scroll_y = 0;
    data->highlighted_index = -1;
    data->fade_in = 0;
    data->can_return = false;
    
    // 从世界记忆中提取"第一次"
    uint32_t first_connect = 0;
    uint32_t first_dialog = 0;
    uint32_t first_silence = 0;
    uint32_t first_move = 0;
    uint32_t first_scene = 0;
    uint32_t first_cross_world = 0;
    
    // 统计数据
    data->total_connections = 0;
    data->total_dialogs = 0;
    data->total_silences = 0;
    data->worlds_visited = 1;
    data->cross_world_connections = 0;
    
    // 遍历所有记忆
    for (int i = 0; i < g_engine->memory_count; i++) {
        Memory* m = &g_engine->memories[i];
        
        switch (m->type) {
            case MEM_CONNECT:
                data->total_connections++;
                if (first_connect == 0) {
                    first_connect = m->timestamp;
                }
                // 检查是否跨世界连接
                if (strstr(m->data, "cross_world") != NULL) {
                    if (first_cross_world == 0) {
                        first_cross_world = m->timestamp;
                    }
                    data->cross_world_connections++;
                }
                break;
                
            case MEM_DIALOG:
                data->total_dialogs++;
                if (first_dialog == 0) {
                    first_dialog = m->timestamp;
                }
                break;
                
            case MEM_SILENCE:
                data->total_silences++;
                if (first_silence == 0) {
                    first_silence = m->timestamp;
                }
                break;
                
            case MEM_MOVE:
                if (first_move == 0) {
                    first_move = m->timestamp;
                }
                break;
                
            case MEM_SCENE_ENTER:
                data->worlds_visited++;
                if (first_scene == 0 && i > 0) {
                    first_scene = m->timestamp;
                }
                break;
                
            default:
                break;
        }
    }
    
    data->total_time = g_engine->total_play_time;
    
    // 构建"第一次"列表
    data->first_time_count = 0;
    
    if (first_connect > 0) {
        add_first_time(data, "第一次连线", first_connect);
    }
    if (first_dialog > 0) {
        add_first_time(data, "第一次对话", first_dialog);
    }
    if (first_silence > 0) {
        add_first_time(data, "第一次沉默", first_silence);
    }
    if (first_move > 0) {
        add_first_time(data, "第一次移动", first_move);
    }
    if (first_scene > 0) {
        add_first_time(data, "第一次进入新场景", first_scene);
    }
    if (first_cross_world > 0) {
        add_first_time(data, "第一次跨世界连接", first_cross_world);
    }
    
    // 特殊第一次（从记忆数据中解析）
    for (int i = 0; i < g_engine->memory_count; i++) {
        Memory* m = &g_engine->memories[i];
        
        if (m->type == MEM_CONNECT && strstr(m->data, "help_") != NULL) {
            add_first_time(data, "第一次帮助角色", m->timestamp);
            break;
        }
    }
    
    // 确定结局类型
    if (data->cross_world_connections >= 5 && data->total_silences >= 10) {
        strcpy(data->ending_title, "连结者");
        strcpy(data->ending_subtitle, "你在多个世界间建立了桥梁，学会了沉默的力量。");
    } else if (data->total_connections >= 50) {
        strcpy(data->ending_title, "编织者");
        strcpy(data->ending_subtitle, "你连接了许多心，让它们不再孤单。");
    } else if (data->total_silences >= 15) {
        strcpy(data->ending_title, "倾听者");
        strcpy(data->ending_subtitle, "你懂得了沉默也是一种连结。");
    } else if (data->cross_world_connections >= 3) {
        strcpy(data->ending_title, "旅行者");
        strcpy(data->ending_subtitle, "你在平行世界间留下了痕迹。");
    } else {
        strcpy(data->ending_title, "访客");
        strcpy(data->ending_subtitle, "你来到了这里，看见了这个世界。");
    }
    
    SDL_Log("结局场景初始化: 第一次记录数=%d, 连接=%d, 沉默=%d", 
        data->first_time_count, data->total_connections, data->total_silences);
}

// ==================== 场景更新 ====================
static void ending_update(Scene* scene, float dt) {
    EndingData* data = (EndingData*)scene->data;
    if (!data) return;
    
    data->phase_timer += dt;
    data->particle_phase += dt * 0.5f;
    
    // 淡入
    if (data->fade_in < 1.0f) {
        data->fade_in += dt * 0.3f;
    }
    
    // 阶段推进
    switch (data->phase) {
        case 0: // 标题淡入
            if (data->phase_timer > 2.0f) {
                data->phase = 1;
                data->phase_timer = 0;
            }
            break;
            
        case 1: // 滚动列表
            {
                // 自动滚动
                float scroll_speed = 20.0f;
                data->scroll_y += scroll_speed * dt;
                
                // 到达底部后等待
                float max_scroll = data->first_time_count * 40.0f + 200;
                if (data->scroll_y > max_scroll) {
                    data->scroll_y = max_scroll;
                    data->phase = 2;
                    data->phase_timer = 0;
                }
            }
            break;
            
        case 2: // 统计显示
            if (data->phase_timer > 3.0f) {
                data->phase = 3;
                data->can_return = true;
            }
            break;
            
        case 3: // 等待返回
            data->prompt_blink = fmodf(data->phase_timer, 1.0f);
            break;
    }
    
    // 高亮效果
    if (data->highlighted_index >= 0) {
        data->highlight_glow = 0.5f + 0.5f * sinf(data->particle_phase * 4.0f);
    }
}

// ==================== 场景渲染 ====================
static void ending_render(Scene* scene) {
    EndingData* data = (EndingData*)scene->data;
    if (!data) return;
    
    // 背景：深邃的蓝黑
    SDL_SetRenderDrawColor(g_engine->renderer, 8, 10, 20, 255);
    SDL_RenderClear(g_engine->renderer);
    
    // 粒子背景（光点）
    for (int i = 0; i < 50; i++) {
        float x = (sinf(data->particle_phase + i * 0.3f) + 1.0f) * WINDOW_WIDTH / 2;
        float y = (cosf(data->particle_phase * 0.7f + i * 0.5f) + 1.0f) * WINDOW_HEIGHT / 2;
        float alpha = 0.3f + 0.3f * sinf(data->particle_phase * 2.0f + i);
        
        Color c = {150, 180, 220, (Uint8)(alpha * 255)};
        render_pixel_circle((Vec2){x, y}, 2, c, true);
    }
    
    Uint8 fade = (Uint8)(data->fade_in * 255);
    
    // 阶段0：标题
    if (data->phase >= 0) {
        Color title_c = {200, 220, 255, fade};
        render_text(data->ending_title, 
            (Vec2){WINDOW_WIDTH / 2 - 50, 50}, title_c, 24);
        
        Color sub_c = {150, 160, 180, (Uint8)(fade * 0.8f)};
        render_text(data->ending_subtitle,
            (Vec2){20, 90}, sub_c, 12);
    }
    
    // 阶段1-2：第一次列表
    if (data->phase >= 1 && data->first_time_count > 0) {
        Color list_title = {180, 200, 220, fade};
        render_text("—— 你的第一次 ——",
            (Vec2){WINDOW_WIDTH / 2 - 60, 130}, list_title, 14);
        
        // 渲染列表项（带滚动裁剪）
        int start_y = 160 - (int)data->scroll_y;
        
        for (int i = 0; i < data->first_time_count; i++) {
            int y = start_y + i * 40;
            
            // 裁剪
            if (y < 130 || y > WINDOW_HEIGHT - 100) continue;
            
            char time_buf[32];
            format_time(time_buf, data->first_times[i].timestamp);
            
            Color item_c = {170, 190, 210, fade};
            Color time_c = {120, 140, 160, (Uint8)(fade * 0.7f)};
            
            // 描述
            render_text(data->first_times[i].description,
                (Vec2){40, y}, item_c, 14);
            
            // 时间
            render_text(time_buf,
                (Vec2){WINDOW_WIDTH - 100, y}, time_c, 12);
            
            // 分隔线
            render_pixel_rect((Rect){40, y + 22, WINDOW_WIDTH - 80, 1},
                (Color){60, 70, 90, (Uint8)(fade * 0.3f)}, true);
        }
    }
    
    // 阶段2-3：统计
    if (data->phase >= 2) {
        int stats_y = WINDOW_HEIGHT - 120;
        Color stat_c = {100, 120, 150, fade};
        Color val_c = {180, 200, 220, fade};
        
        char buf[64];
        
        sprintf(buf, "总连接数: %d", data->total_connections);
        render_text(buf, (Vec2){40, stats_y}, stat_c, 12);
        
        sprintf(buf, "跨世界连接: %d", data->cross_world_connections);
        render_text(buf, (Vec2){40, stats_y + 20}, stat_c, 12);
        
        sprintf(buf, "沉默次数: %d", data->total_silences);
        render_text(buf, (Vec2){WINDOW_WIDTH / 2, stats_y}, stat_c, 12);
        
        sprintf(buf, "对话次数: %d", data->total_dialogs);
        render_text(buf, (Vec2){WINDOW_WIDTH / 2, stats_y + 20}, stat_c, 12);
        
        sprintf(buf, "访问世界: %d", data->worlds_visited);
        render_text(buf, (Vec2){WINDOW_WIDTH - 120, stats_y}, stat_c, 12);
        
        char time_buf[32];
        format_time(time_buf, (uint32_t)data->total_time);
        sprintf(buf, "旅程时长: %s", time_buf);
        render_text(buf, (Vec2){WINDOW_WIDTH - 140, stats_y + 20}, stat_c, 12);
    }
    
    // 阶段3：返回提示
    if (data->phase >= 3 && data->can_return) {
        Color prompt_c = {100, 120, 140, (Uint8)((0.5f + 0.5f * sinf(data->prompt_blink * 6.28f)) * fade)};
        render_text("按任意键返回主菜单",
            (Vec2){WINDOW_WIDTH / 2 - 70, WINDOW_HEIGHT - 30}, prompt_c, 12);
    }
}

// ==================== 场景事件 ====================
static void ending_handle_event(Scene* scene, SDL_Event* event) {
    EndingData* data = (EndingData*)scene->data;
    if (!data) return;
    
    if (event->type == SDL_EVENT_KEY_DOWN || event->type == SDL_EVENT_MOUSE_BUTTON_DOWN) {
        if (data->can_return) {
            // 返回主菜单
            scenes_transition_to(SCENE_MAIN_MENU);
        } else {
            // 跳过动画
            data->fade_in = 1.0f;
            data->phase = 3;
            data->can_return = true;
        }
    }
}

// ==================== 场景清理 ====================
static void ending_cleanup(Scene* scene) {
    if (scene->data) {
        free(scene->data);
        scene->data = NULL;
    }
}

// ==================== 创建场景 ====================
Scene* scene_ending_create(void) {
    Scene* scene = (Scene*)calloc(1, sizeof(Scene));
    
    strcpy(scene->name, "ending");
    scene->data = NULL;
    scene->init = ending_init;
    scene->update = ending_update;
    scene->render = ending_render;
    scene->handle_event = ending_handle_event;
    scene->cleanup = ending_cleanup;
    scene->initialized = false;
    
    return scene;
}
