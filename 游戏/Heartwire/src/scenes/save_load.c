/**
 * 存档管理界面场景
 * 散落的纸张 - 存档槽位
 */

#include "scenes.h"
#include <stdlib.h>
#include <string.h>
#include <math.h>

// ==================== 场景初始化 ====================
static void save_load_init(Scene* scene) {
    SaveLoadData* data = (SaveLoadData*)calloc(1, sizeof(SaveLoadData));
    scene->data = data;
    
    data->slot_count = 5;
    data->current_slot = 0;
    
    // 初始化存档槽位（模拟数据）
    for (int i = 0; i < data->slot_count; i++) {
        data->slots[i].exists = false;
        strcpy(data->slots[i].slot_name, "");
        data->slots[i].hearts_connected = 0;
        data->slots[i].total_minutes = 0;
        data->slots[i].last_scene = SCENE_NONE;
        data->slots[i].mode = MODE_STANDARD;
        data->slots[i].is_visitor_ending = false;
    }
    
    // 模拟一个存档
    data->slots[0].exists = true;
    strcpy(data->slots[0].slot_name, "访客");
    data->slots[0].hearts_connected = 3;
    data->slots[0].total_minutes = 45;
    data->slots[0].last_scene = SCENE_OLD_WAREHOUSE;
    data->slots[0].mode = MODE_STANDARD;
    
    for (int i = 0; i < 5; i++) {
        data->paper_offset[i] = 0;
    }
    data->paper_lift = 0;
    data->paper_lifted = false;
    
    data->deleting = false;
    data->delete_timer = 0;
    data->burn_phase = 0;
    data->select_phase = 0;
    
    strcpy(data->empty_text, "新访客。");
    
    SDL_Log("存档管理初始化");
}

// ==================== 场景更新 ====================
static void save_load_update(Scene* scene, float dt) {
    SaveLoadData* data = (SaveLoadData*)scene->data;
    
    data->select_phase += dt * 2.0f;
    
    // 纸张动画
    for (int i = 0; i < data->slot_count; i++) {
        if (i == data->current_slot) {
            data->paper_offset[i] = fminf(20, data->paper_offset[i] + dt * 100);
        } else {
            data->paper_offset[i] = fmaxf(0, data->paper_offset[i] - dt * 100);
        }
    }
    
    // 纸张抬起动画
    if (data->paper_lifted) {
        data->paper_lift = fminf(1.0f, data->paper_lift + dt * 3.0f);
    } else {
        data->paper_lift = fmaxf(0, data->paper_lift - dt * 3.0f);
    }
    
    // 删除计时
    if (data->deleting) {
        data->delete_timer += dt;
        data->burn_phase = data->delete_timer / 3.0f;
        
        if (data->delete_timer >= 3.0f) {
            // 执行删除
            data->slots[data->current_slot].exists = false;
            data->slots[data->current_slot].hearts_connected = 0;
            data->slots[data->current_slot].total_minutes = 0;
            data->deleting = false;
            data->delete_timer = 0;
            data->burn_phase = 0;
        }
    } else {
        data->delete_timer = fmaxf(0, data->delete_timer - dt * 2.0f);
        data->burn_phase = fmaxf(0, data->burn_phase - dt);
    }
}

// ==================== 获取场景颜色 ====================
static Color get_scene_color(SceneID scene) {
    switch (scene) {
        case SCENE_PROLOGUE:      return (Color){30, 30, 40, 255};
        case SCENE_OLD_WAREHOUSE: return (Color){40, 50, 60, 255};
        case SCENE_CLOCK_TOWER:   return (Color){50, 45, 35, 255};
        case SCENE_FORGET_SWAMP:  return (Color){35, 40, 35, 255};
        case SCENE_WAITING_ROOM:  return (Color){45, 40, 50, 255};
        default:                  return (Color){50, 50, 50, 255};
    }
}

// ==================== 场景渲染 ====================
static void save_load_render(Scene* scene) {
    SaveLoadData* data = (SaveLoadData*)scene->data;
    
    // 背景（桌面）
    SDL_SetRenderDrawColor(g_engine->renderer, 40, 35, 30, 255);
    SDL_RenderClear(g_engine->renderer);
    
    // 木纹桌面
    for (int y = 0; y < WINDOW_HEIGHT; y += PIXEL_SIZE * 6) {
        uint8_t v = 35 + (y % 100 < 50 ? 5 : 0);
        Color wood = {v + 10, v, v - 5, 100};
        render_pixel_rect((Rect){0, y, WINDOW_WIDTH, PIXEL_SIZE * 3}, wood, true);
    }
    
    // 渲染纸张
    Vec2 base_pos = {WINDOW_WIDTH / 2 - 100, WINDOW_HEIGHT / 2 - 80};
    
    for (int i = 0; i < data->slot_count; i++) {
        float offset = data->paper_offset[i];
        bool selected = (i == data->current_slot);
        SaveSlot* slot = &data->slots[i];
        
        // 纸张位置（扇形展开）
        float angle = (i - 2) * 0.08f;
        Vec2 paper_pos = {
            base_pos.x + i * 50 + offset * 0.5f + sinf(angle) * 20,
            base_pos.y - offset * 0.3f
        };
        
        // 纸张大小
        int paper_w = 120;
        int paper_h = 160;
        
        // 选中时放大
        if (selected) {
            paper_w += 10;
            paper_h += 10;
            paper_pos.x -= 5;
            paper_pos.y -= 5;
        }
        
        // 纸张阴影
        Color shadow = {20, 18, 15, 100};
        render_pixel_rect((Rect){paper_pos.x + 5, paper_pos.y + 5, paper_w, paper_h}, shadow, true);
        
        // 纸张背景
        Color paper_bg;
        if (slot->is_visitor_ending) {
            // 终极结局 - 黑色纸张
            paper_bg = (Color){20, 20, 25, 250};
        } else if (selected) {
            paper_bg = (Color){250, 245, 235, 255};
        } else {
            paper_bg = (Color){235, 230, 220, 245};
        }
        render_pixel_rect((Rect){paper_pos.x, paper_pos.y, paper_w, paper_h}, paper_bg, true);
        
        // 纸张边缘
        Color edge = {180, 170, 155, 200};
        render_pixel_rect((Rect){paper_pos.x, paper_pos.y, paper_w, paper_h}, edge, false);
        
        // 存档内容
        if (slot->exists) {
            if (slot->is_visitor_ending) {
                // 终极结局
                Color text_c = {200, 200, 210, 255};
                render_text("你看了三次", (Vec2){paper_pos.x + 15, paper_pos.y + 70}, text_c, 12);
            } else {
                // 玩家像素小人
                Color player = {180, 160, 140, 255};
                Vec2 player_pos = {paper_pos.x + paper_w / 2, paper_pos.y + 30};
                render_pixel_rect((Rect){player_pos.x - 3, player_pos.y - 8, 6, 8}, player, true);
                render_pixel_circle((Vec2){player_pos.x, player_pos.y - 11}, 3, player, true);
                
                // 已连接的心（光点）
                for (int h = 0; h < slot->hearts_connected && h < 5; h++) {
                    Color heart_c = {200, 100, 120, 255};
                    render_pixel_circle((Vec2){
                        paper_pos.x + 20 + h * 20,
                        paper_pos.y + 55
                    }, 4, heart_c, true);
                }
                
                // 游玩时间
                char time_str[16];
                int mins = slot->total_minutes;
                snprintf(time_str, 15, "%d:%02d", mins / 60, mins % 60);
                Color time_c = {100, 90, 80, 255};
                render_text(time_str, (Vec2){paper_pos.x + 40, paper_pos.y + 75}, time_c, 14);
                
                // 最后场景颜色
                Color scene_c = get_scene_color(slot->last_scene);
                render_pixel_rect((Rect){paper_pos.x + 10, paper_pos.y + paper_h - 20, paper_w - 20, 10}, 
                    scene_c, true);
                
                // 模式标记
                if (slot->mode != MODE_STANDARD) {
                    Color mode_c = {80, 80, 100, 200};
                    const char* mode_mark = (slot->mode == MODE_SIMPLIFIED) ? "~" : "=";
                    render_text(mode_mark, (Vec2){paper_pos.x + paper_w - 20, paper_pos.y + 10}, mode_c, 12);
                }
            }
        } else {
            // 空槽位
            Color empty_c = {150, 140, 130, 180};
            render_text(data->empty_text, 
                (Vec2){paper_pos.x + 25, paper_pos.y + 70}, empty_c, 12);
        }
        
        // 删除火焰效果
        if (data->deleting && selected) {
            float burn = data->burn_phase;
            
            // 火焰从底部蔓延
            for (int f = 0; f < (int)(burn * 10); f++) {
                int fy = paper_pos.y + paper_h - f * 15;
                for (int fx = 0; fx < paper_w; fx += 8) {
                    Color flame = {
                        (uint8_t)(200 + random_int(0, 55)),
                        (uint8_t)(100 + random_int(0, 100)),
                        (uint8_t)(20 + random_int(0, 30)),
                        (uint8_t)(150 + random_int(0, 50))
                    };
                    render_pixel_circle((Vec2){
                        paper_pos.x + fx + random_int(-3, 3),
                        fy + random_int(-5, 5)
                    }, 4 + random_int(0, 4), flame, true);
                }
            }
            
            // 纸张变黑
            if (burn > 0.5f) {
                Color burned = {30, 25, 20, (uint8_t)((burn - 0.5f) * 200)};
                int burn_height = (int)((burn - 0.5f) * paper_h);
                render_pixel_rect((Rect){
                    paper_pos.x, 
                    paper_pos.y + paper_h - burn_height, 
                    paper_w, 
                    burn_height
                }, burned, true);
            }
        }
    }
    
    // 操作提示
    Color hint = {120, 110, 100, 200};
    render_text("← → 切换  Enter 选择  长按删除  ESC 返回", 
        (Vec2){WINDOW_WIDTH / 2 - 140, WINDOW_HEIGHT - 40}, hint, 12);
    
    // 删除提示
    if (data->deleting) {
        Color del_hint = {200, 100, 80, 255};
        char buf[32];
        snprintf(buf, 31, "删除中... %.1f", 3.0f - data->delete_timer);
        render_text(buf, (Vec2){WINDOW_WIDTH / 2 - 50, WINDOW_HEIGHT - 70}, del_hint, 14);
    }
}

// ==================== 事件处理 ====================
static void save_load_handle_event(Scene* scene, SDL_Event* event) {
    SaveLoadData* data = (SaveLoadData*)scene->data;
    
    if (event->type == SDL_EVENT_KEY_DOWN) {
        switch (event->key.key) {
            case SDLK_ESCAPE:
                // 返回主菜单
                {
                    Scene* menu = scene_main_menu_create();
                    engine_set_scene(menu);
                }
                break;
                
            case SDLK_LEFT:
            case SDLK_A:
                // 上一张纸
                data->current_slot = (data->current_slot - 1 + data->slot_count) % data->slot_count;
                break;
                
            case SDLK_RIGHT:
            case SDLK_D:
                // 下一张纸
                data->current_slot = (data->current_slot + 1) % data->slot_count;
                break;
                
            case SDLK_RETURN:
            case SDLK_SPACE:
                if (data->slots[data->current_slot].exists) {
                    // 开始长按删除
                    data->deleting = true;
                } else {
                    // 新游戏
                    Scene* new_game = scene_new_game_create();
                    engine_set_scene(new_game);
                }
                break;
        }
    }
    
    if (event->type == SDL_EVENT_KEY_UP) {
        if (event->key.key == SDLK_RETURN || 
            event->key.key == SDLK_SPACE) {
            // 松开取消删除
            data->deleting = false;
        }
    }
    
    // 鼠标点击选择
    if (event->type == SDL_EVENT_MOUSE_BUTTON_DOWN && event->button.button == SDL_BUTTON_LEFT) {
        Vec2 click = g_engine->mouse_pos;
        
        // 检查点击了哪张纸
        Vec2 base_pos = {WINDOW_WIDTH / 2 - 100, WINDOW_HEIGHT / 2 - 80};
        for (int i = 0; i < data->slot_count; i++) {
            Vec2 paper_pos = {
                base_pos.x + i * 50 + data->paper_offset[i] * 0.5f,
                base_pos.y - data->paper_offset[i] * 0.3f
            };
            
            if (click.x >= paper_pos.x && click.x <= paper_pos.x + 120 &&
                click.y >= paper_pos.y && click.y <= paper_pos.y + 160) {
                data->current_slot = i;
                
                // 双击选择
                if (data->slots[i].exists) {
                    // TODO: 加载存档
                } else {
                    Scene* new_game = scene_new_game_create();
                    engine_set_scene(new_game);
                }
                break;
            }
        }
    }
}

// ==================== 场景清理 ====================
static void save_load_cleanup(Scene* scene) {
    SaveLoadData* data = (SaveLoadData*)scene->data;
    if (data) free(data);
    scene->data = NULL;
}

// ==================== 创建场景 ====================
Scene* scene_save_load_create(void) {
    return engine_create_scene(
        "save_load",
        save_load_init,
        save_load_update,
        save_load_render,
        save_load_handle_event,
        save_load_cleanup
    );
}
