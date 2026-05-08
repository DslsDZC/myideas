/**
 * 主菜单场景
 * 访客的停留点 - 五个功能入口（门、镜子、收音机、纸张、断线）
 */

#include "scenes.h"
#include <stdlib.h>
#include <string.h>
#include <math.h>

// ==================== 功能入口定义 ====================
#define ENTRY_RADIUS 40.0f
#define PLAYER_SPEED 150.0f

// 入口位置（相对于中心）
static Vec2 ENTRY_OFFSETS[5] = {
    {-150, -80},   // 门 - 左上
    {150, -80},    // 镜子 - 右上  
    {200, 50},     // 收音机 - 右
    {-200, 50},    // 纸张 - 左
    {0, 150}       // 断线 - 下方
};

// ==================== 场景初始化 ====================
static void main_menu_init(Scene* scene) {
    MainMenuData* data = (MainMenuData*)calloc(1, sizeof(MainMenuData));
    scene->data = data;
    
    // 玩家初始位置
    data->player_pos = (Vec2){WINDOW_WIDTH / 2, WINDOW_HEIGHT / 2};
    data->player_target = data->player_pos;
    
    // 功能入口位置
    Vec2 center = {WINDOW_WIDTH / 2, WINDOW_HEIGHT / 2};
    for (int i = 0; i < 5; i++) {
        data->entry_positions[i] = vec2_add(center, ENTRY_OFFSETS[i]);
    }
    
    data->hovered_entry = MENU_NONE;
    data->selected_entry = MENU_NONE;
    data->ambient_phase = 0;
    data->light_pulse = 0;
    
    // 草纸花
    data->grassflower = grassflower_create((Vec2){-100, WINDOW_HEIGHT / 2});
    data->grassflower_visible = false;
    data->grassflower_timer = 0;
    data->grassflower_hint_shown = false;
    data->grassflower_dialog_stage = 0;
    
    data->player_walking = false;
    data->walk_timer = 0;
    data->camera_zoom = 1.0f;
    
    grassflower_set_status(data->grassflower, "找不到心");
    
    SDL_Log("主菜单初始化");
}

// ==================== 场景更新 ====================
static void main_menu_update(Scene* scene, float dt) {
    MainMenuData* data = (MainMenuData*)scene->data;
    
    data->ambient_phase += dt;
    data->light_pulse = (sinf(data->ambient_phase * 2.0f) + 1.0f) * 0.5f;
    
    // 更新草纸花
    if (data->grassflower) {
        grassflower_update(data->grassflower, dt);
    }
    
    // 玩家移动
    if (data->player_walking) {
        Vec2 diff = vec2_sub(data->player_target, data->player_pos);
        float dist = vec2_length(diff);
        
        if (dist > 5.0f) {
            Vec2 dir = vec2_normalize(diff);
            data->player_pos = vec2_add(data->player_pos, 
                vec2_scale(dir, PLAYER_SPEED * dt));
            data->walk_timer += dt;
        } else {
            data->player_pos = data->player_target;
            data->player_walking = false;
        }
    }
    
    // 检测玩家靠近哪个入口
    data->hovered_entry = MENU_NONE;
    for (int i = 0; i < 5; i++) {
        float dist = vec2_distance(data->player_pos, data->entry_positions[i]);
        if (dist < ENTRY_RADIUS + 30) {
            data->hovered_entry = (MenuEntry)(i + 1);
            break;
        }
    }
    
    // 草纸花计时器（30秒后出现）
    if (!data->grassflower_hint_shown && !data->grassflower_visible) {
        data->grassflower_timer += dt;
        if (data->grassflower_timer >= 30.0f) {
            data->grassflower_visible = true;
            data->grassflower->position = (Vec2){50, WINDOW_HEIGHT / 2};
        }
    }
    
    // 草纸花对话
    if (data->grassflower_visible && !g_engine->in_dialog) {
        if (data->grassflower_dialog_stage == 0) {
            grassflower_say(data->grassflower, "你在看什么。");
            data->grassflower_dialog_stage = 1;
        }
        // 对话推进在事件处理中
    }
    
    // 处理选中入口
    if (data->selected_entry != MENU_NONE) {
        MenuEntry entry = data->selected_entry;
        data->selected_entry = MENU_NONE;
        
        switch (entry) {
            case MENU_CONTINUE:
                // 继续游戏 - 检查是否有存档
                // TODO: 实现存档系统
                break;
                
            case MENU_NEW_GAME:
                // 新游戏 - 进入选择界面
                {
                    Scene* new_game = scene_new_game_create();
                    engine_set_scene(new_game);
                }
                break;
                
            case MENU_SETTINGS:
                // 设置
                {
                    Scene* settings = scene_settings_create();
                    engine_set_scene(settings);
                }
                break;
                
            case MENU_SAVE_LOAD:
                // 存档管理
                {
                    Scene* save_load = scene_save_load_create();
                    engine_set_scene(save_load);
                }
                break;
                
            case MENU_QUIT:
                // 退出游戏
                engine_quit();
                break;
                
            default:
                break;
        }
    }
}

// ==================== 场景渲染 ====================
static void main_menu_render(Scene* scene) {
    MainMenuData* data = (MainMenuData*)scene->data;
    
    // 背景 - 废墟空地
    SDL_SetRenderDrawColor(g_engine->renderer, 15, 15, 25, 255);
    SDL_RenderClear(g_engine->renderer);
    
    // 地面纹理
    for (int y = WINDOW_HEIGHT - 200; y < WINDOW_HEIGHT; y += PIXEL_SIZE * 4) {
        for (int x = 0; x < WINDOW_WIDTH; x += PIXEL_SIZE * 4) {
            uint8_t v = 20 + (x * y) % 15;
            Color ground = {v, v - 5, v + 5, 200};
            render_pixel_point((Vec2){x, y}, ground);
        }
    }
    
    // 废弃电路板和显示器（装饰）
    for (int i = 0; i < 8; i++) {
        int seed = 12345 + i * 7919;
        int x = (seed * 7) % WINDOW_WIDTH;
        int y = WINDOW_HEIGHT - 180 + ((seed * 13) % 100);
        int w = 30 + (seed % 40);
        int h = 20 + (seed % 25);
        
        Color debris = {
            (uint8_t)(25 + (seed % 20)),
            (uint8_t)(30 + (seed % 15)),
            (uint8_t)(40 + (seed % 20)),
            150
        };
        render_pixel_rect((Rect){x, y, w, h}, debris, true);
    }
    
    // 渲染五个功能入口
    const char* entry_labels[5] = {"门", "镜", "机", "纸", "线"};
    
    for (int i = 0; i < 5; i++) {
        Vec2 pos = data->entry_positions[i];
        bool hovered = (data->hovered_entry == (MenuEntry)(i + 1));
        
        // 根据类型渲染不同形状
        Color base_color;
        switch (i) {
            case 0: base_color = (Color){60, 80, 100, 200}; break;  // 门 - 蓝调
            case 1: base_color = (Color){80, 80, 90, 200}; break;   // 镜子 - 灰白
            case 2: base_color = (Color){70, 60, 50, 200}; break;   // 收音机 - 棕调
            case 3: base_color = (Color){90, 85, 70, 200}; break;   // 纸张 - 泛黄
            case 4: base_color = (Color){50, 50, 60, 200}; break;   // 断线 - 暗色
        }
        
        // 悬停发光
        if (hovered) {
            Color glow = {base_color.r + 40, base_color.g + 40, base_color.b + 50, 100};
            render_pixel_circle(pos, ENTRY_RADIUS + 8 + data->light_pulse * 5, glow, false);
        }
        
        // 入口主体
        switch (i) {
            case 0: // 门
                render_pixel_rect((Rect){pos.x - 15, pos.y - 30, 30, 60}, base_color, true);
                // 门缝透光
                render_pixel_rect((Rect){pos.x - 10, pos.y - 25, 20, 50}, 
                    (Color){100, 150, 200, hovered ? 200 : 100}, true);
                break;
                
            case 1: // 镜子
                render_pixel_rect((Rect){pos.x - 20, pos.y - 25, 40, 50}, base_color, true);
                // 镜面
                render_pixel_rect((Rect){pos.x - 15, pos.y - 20, 30, 40},
                    (Color){120, 130, 140, hovered ? 220 : 150}, true);
                break;
                
            case 2: // 收音机
                render_pixel_rect((Rect){pos.x - 25, pos.y - 15, 50, 30}, base_color, true);
                // 旋钮
                render_pixel_circle((Vec2){pos.x - 10, pos.y}, 5, (Color){40, 40, 50, 255}, true);
                render_pixel_circle((Vec2){pos.x + 10, pos.y}, 5, (Color){40, 40, 50, 255}, true);
                break;
                
            case 3: // 纸张
                for (int p = 0; p < 3; p++) {
                    Vec2 paper_pos = {pos.x - 10 + p * 8, pos.y - 10 - p * 3};
                    render_pixel_rect((Rect){paper_pos.x, paper_pos.y, 25, 30},
                        (Color){base_color.r - p * 10, base_color.g - p * 10, base_color.b, 200}, true);
                }
                break;
                
            case 4: // 断线
                render_pixel_line((Vec2){pos.x, pos.y - 40}, pos, base_color);
                // 线末端
                render_pixel_circle(pos, 3, (Color){80, 100, 120, 255}, true);
                break;
        }
    }
    
    // 渲染玩家（像素小人）
    {
        Vec2 p = data->player_pos;
        Color player_color = {200, 180, 160, 255};
        
        // 身体
        render_pixel_rect((Rect){p.x - 4, p.y - 12, 8, 12}, player_color, true);
        // 头
        render_pixel_circle((Vec2){p.x, p.y - 16}, 5, player_color, true);
        
        // 行走动画
        if (data->player_walking) {
            float bounce = sinf(data->walk_timer * 15.0f) * 2;
            render_pixel_point((Vec2){p.x - 3, p.y + bounce}, (Color){180, 160, 140, 255});
            render_pixel_point((Vec2){p.x + 3, p.y - bounce}, (Color){180, 160, 140, 255});
        }
    }
    
    // 渲染草纸花
    if (data->grassflower_visible && data->grassflower) {
        grassflower_render(data->grassflower);
    }
    
    // 悬停提示（草纸花提示后显示）
    if (data->grassflower_hint_shown && data->hovered_entry != MENU_NONE) {
        const char* hints[5] = {"继续", "新游戏", "设置", "存档", "离开"};
        int idx = (int)data->hovered_entry - 1;
        Color hint_c = {150, 160, 170, (uint8_t)(150 + data->light_pulse * 50)};
        render_text(hints[idx], 
            (Vec2){data->entry_positions[idx].x - 20, data->entry_positions[idx].y + 50},
            hint_c, 14);
    }
}

// ==================== 事件处理 ====================
static void main_menu_handle_event(Scene* scene, SDL_Event* event) {
    MainMenuData* data = (MainMenuData*)scene->data;
    
    if (event->type == SDL_EVENT_MOUSE_BUTTON_DOWN && event->button.button == SDL_BUTTON_LEFT) {
        Vec2 click_pos = g_engine->mouse_pos;
        
        // 检查是否点击了入口
        for (int i = 0; i < 5; i++) {
            float dist = vec2_distance(click_pos, data->entry_positions[i]);
            if (dist < ENTRY_RADIUS + 10) {
                // 移动玩家到入口位置
                data->player_target = data->entry_positions[i];
                data->player_walking = true;
                data->walk_timer = 0;
                
                // 设置选中
                data->selected_entry = (MenuEntry)(i + 1);
                return;
            }
        }
        
        // 点击地面 - 移动玩家
        data->player_target = click_pos;
        data->player_walking = true;
        data->walk_timer = 0;
    }
    
    // 键盘控制
    if (event->type == SDL_EVENT_KEY_DOWN) {
        Vec2 move_dir = {0, 0};
        switch (event->key.key) {
            case SDLK_W: case SDLK_UP:    move_dir.y = -1; break;
            case SDLK_S: case SDLK_DOWN:  move_dir.y = 1; break;
            case SDLK_A: case SDLK_LEFT:  move_dir.x = -1; break;
            case SDLK_D: case SDLK_RIGHT: move_dir.x = 1; break;
            
            case SDLK_RETURN: case SDLK_SPACE:
                if (data->hovered_entry != MENU_NONE) {
                    data->selected_entry = data->hovered_entry;
                }
                break;
        }
        
        if (move_dir.x != 0 || move_dir.y != 0) {
            Vec2 target = vec2_add(data->player_pos, vec2_scale(move_dir, 50));
            // 限制在屏幕内
            target.x = fmaxf(50, fminf(WINDOW_WIDTH - 50, target.x));
            target.y = fmaxf(100, fminf(WINDOW_HEIGHT - 100, target.y));
            data->player_target = target;
            data->player_walking = true;
            data->walk_timer = 0;
        }
    }
    
    // 对话处理
    if (g_engine->in_dialog && data->grassflower_visible) {
        if (event->type == SDL_EVENT_KEY_DOWN && 
            (event->key.key == SDLK_RETURN || event->key.key == SDLK_SPACE)) {
            
            // 推进草纸花对话
            switch (data->grassflower_dialog_stage) {
                case 1:
                    grassflower_say(data->grassflower, 
                        "门是继续。镜子是重来。收音机是调东西。纸是翻旧账。线是走。");
                    data->grassflower_dialog_stage = 2;
                    break;
                    
                case 2:
                    grassflower_say(data->grassflower, 
                        "还需要我说吗。行吧。现在你知道了。");
                    data->grassflower_dialog_stage = 3;
                    break;
                    
                case 3:
                    engine_close_dialog();
                    data->grassflower_visible = false;
                    data->grassflower_hint_shown = true;
                    break;
            }
        }
    }
}

// ==================== 场景清理 ====================
static void main_menu_cleanup(Scene* scene) {
    MainMenuData* data = (MainMenuData*)scene->data;
    if (data) {
        if (data->grassflower) free(data->grassflower);
        free(data);
    }
    scene->data = NULL;
}

// ==================== 创建场景 ====================
Scene* scene_main_menu_create(void) {
    return engine_create_scene(
        "main_menu",
        main_menu_init,
        main_menu_update,
        main_menu_render,
        main_menu_handle_event,
        main_menu_cleanup
    );
}
