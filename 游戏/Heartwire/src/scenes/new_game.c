/**
 * 新游戏选择场景
 * 镜子 - 三种游戏模式选择
 */

#include "scenes.h"
#include <stdlib.h>
#include <string.h>
#include <math.h>

// ==================== 阶段定义 ====================
typedef enum {
    NEWGAME_RIPPLE,      // 镜子波纹
    NEWGAME_SELECT,      // 选择模式
    NEWGAME_SHATTER,     // 碎裂
    NEWGAME_TRANSITION   // 过渡到序章
} NewGamePhase;

// ==================== 场景初始化 ====================
static void new_game_init(Scene* scene) {
    NewGameData* data = (NewGameData*)calloc(1, sizeof(NewGameData));
    scene->data = data;
    
    data->phase = NEWGAME_RIPPLE;
    data->mirror_ripple = 0;
    data->wait_timer = 0;
    data->auto_selected = false;
    
    data->selected_mode = MODE_STANDARD;
    data->current_selection = 0;
    for (int i = 0; i < 3; i++) {
        data->selection_glow[i] = 0;
    }
    
    // 选项位置
    data->option_positions[0] = (Vec2){WINDOW_WIDTH / 2 - 150, WINDOW_HEIGHT / 2 + 60};
    data->option_positions[1] = (Vec2){WINDOW_WIDTH / 2, WINDOW_HEIGHT / 2 + 60};
    data->option_positions[2] = (Vec2){WINDOW_WIDTH / 2 + 150, WINDOW_HEIGHT / 2 + 60};
    
    data->shattering = false;
    data->shatter_phase = 0;
    data->shard_count = 25;
    
    data->text_alpha = 0;
    strcpy(data->prompt_text, "你是谁。");
    
    SDL_Log("新游戏选择初始化");
}

// ==================== 场景更新 ====================
static void new_game_update(Scene* scene, float dt) {
    NewGameData* data = (NewGameData*)scene->data;
    
    switch (data->phase) {
        case NEWGAME_RIPPLE:
            // 镜子波纹
            data->mirror_ripple += dt * 3.0f;
            data->text_alpha = fminf(1.0f, data->mirror_ripple / 2.0f);
            
            if (data->mirror_ripple >= 3.0f) {
                data->phase = NEWGAME_SELECT;
                data->mirror_ripple = 0;
            }
            break;
            
        case NEWGAME_SELECT:
            // 选择模式
            data->wait_timer += dt;
            data->mirror_ripple = (sinf(data->wait_timer * 2.0f) + 1.0f) * 0.5f;
            
            // 选择发光
            for (int i = 0; i < 3; i++) {
                if (i == data->current_selection) {
                    data->selection_glow[i] = fminf(1.0f, data->selection_glow[i] + dt * 3.0f);
                } else {
                    data->selection_glow[i] = fmaxf(0.0f, data->selection_glow[i] - dt * 3.0f);
                }
            }
            
            // 两分钟不选自动选择
            if (data->wait_timer >= 120.0f && !data->auto_selected) {
                data->auto_selected = true;
                data->shattering = true;
                data->phase = NEWGAME_SHATTER;
                
                // 初始化碎片
                for (int i = 0; i < data->shard_count; i++) {
                    data->shard_pos[i] = (Vec2){
                        WINDOW_WIDTH / 2 + random_float(-80, 80),
                        WINDOW_HEIGHT / 2 + random_float(-60, 60)
                    };
                    data->shard_vel[i] = (Vec2){
                        random_float(-200, 200),
                        random_float(-300, -100)
                    };
                    data->shard_rot[i] = random_float(0, 6.28f);
                }
            }
            break;
            
        case NEWGAME_SHATTER:
            // 碎裂动画
            data->shatter_phase += dt;
            
            for (int i = 0; i < data->shard_count; i++) {
                data->shard_pos[i] = vec2_add(data->shard_pos[i], 
                    vec2_scale(data->shard_vel[i], dt));
                data->shard_vel[i].y += 500.0f * dt; // 重力
                data->shard_rot[i] += dt * 3.0f;
            }
            
            if (data->shatter_phase >= 2.0f) {
                data->phase = NEWGAME_TRANSITION;
            }
            break;
            
        case NEWGAME_TRANSITION:
            // 过渡到序章
            {
                Scene* prologue = scene_prologue_create();
                engine_set_scene(prologue);
            }
            break;
    }
}

// ==================== 渲染心形图标 ====================
static void render_heart_icon(Vec2 pos, float size, int type, Color color) {
    // 简单像素心形
    float s = size / 10.0f;
    
    switch (type) {
        case 0: // 完整心
            for (int y = -5; y <= 5; y++) {
                for (int x = -5; x <= 5; x++) {
                    // 心形公式近似
                    float fx = x / 5.0f;
                    float fy = -y / 5.0f;
                    float dist = fx*fx + (fy - 0.5f*fabsf(fx))*(fy - 0.5f*fabsf(fx));
                    
                    if (dist < 0.5f || (fabsf(x) < 3 && y > 0 && y < 4)) {
                        render_pixel_point((Vec2){pos.x + x * s, pos.y + y * s}, color);
                    }
                }
            }
            break;
            
        case 1: // 缠绕的心
            render_heart_icon(pos, size, 0, color);
            // 添加线条
            render_pixel_line((Vec2){pos.x - size/2, pos.y - size/3}, 
                (Vec2){pos.x + size/2, pos.y + size/3}, (Color){100, 100, 120, 200});
            render_pixel_line((Vec2){pos.x + size/3, pos.y - size/4}, 
                (Vec2){pos.x - size/3, pos.y + size/4}, (Color){100, 100, 120, 200});
            break;
            
        case 2: // 半透明心
            color.a = 120;
            render_heart_icon(pos, size, 0, color);
            break;
    }
}

// ==================== 场景渲染 ====================
static void new_game_render(Scene* scene) {
    NewGameData* data = (NewGameData*)scene->data;
    
    // 背景
    SDL_SetRenderDrawColor(g_engine->renderer, 20, 20, 35, 255);
    SDL_RenderClear(g_engine->renderer);
    
    if (!data->shattering) {
        // 镜子
        Vec2 mirror_pos = {WINDOW_WIDTH / 2, WINDOW_HEIGHT / 2 - 40};
        
        // 镜框
        Color frame = {60, 55, 50, 230};
        render_pixel_rect((Rect){mirror_pos.x - 85, mirror_pos.y - 70, 170, 140}, frame, true);
        
        // 镜面
        Color mirror_base = {90, 95, 100, 220};
        render_pixel_rect((Rect){mirror_pos.x - 75, mirror_pos.y - 60, 150, 120}, mirror_base, true);
        
        // 波纹效果
        if (data->phase == NEWGAME_RIPPLE) {
            float ripple = data->mirror_ripple;
            for (int r = 0; r < 3; r++) {
                float radius = (ripple * 30 + r * 20) * (sinf(ripple + r) * 0.3f + 0.7f);
                uint8_t alpha = (uint8_t)(80 - r * 20);
                Color ripple_c = {150, 160, 180, alpha};
                render_pixel_circle(mirror_pos, radius, ripple_c, false);
            }
        }
        
        // 玩家倒影（模糊的像素轮廓）
        Color reflection = {100, 90, 80, (uint8_t)(120 + data->mirror_ripple * 30)};
        render_pixel_rect((Rect){mirror_pos.x - 4, mirror_pos.y - 12, 8, 12}, reflection, true);
        render_pixel_circle((Vec2){mirror_pos.x, mirror_pos.y - 16}, 5, reflection, true);
    }
    
    // 提示文字
    if (data->text_alpha > 0) {
        Color text_c = {180, 180, 190, (uint8_t)(data->text_alpha * 255)};
        render_text(data->prompt_text, 
            (Vec2){WINDOW_WIDTH / 2 - 40, WINDOW_HEIGHT / 2 + 20}, text_c, 20);
    }
    
    // 三个选项
    if (data->phase == NEWGAME_SELECT) {
        for (int i = 0; i < 3; i++) {
            Vec2 pos = data->option_positions[i];
            float glow = data->selection_glow[i];
            bool selected = (i == data->current_selection);
            
            // 背景
            Color bg = {
                (uint8_t)(40 + glow * 30),
                (uint8_t)(45 + glow * 30),
                (uint8_t)(55 + glow * 30),
                (uint8_t)(180 + glow * 50)
            };
            render_pixel_rect((Rect){pos.x - 40, pos.y - 40, 80, 80}, bg, true);
            
            // 边框
            if (selected) {
                Color border = {120, 150, 180, 255};
                render_pixel_rect((Rect){pos.x - 40, pos.y - 40, 80, 80}, border, false);
            }
            
            // 心形图标
            Color heart_c = {
                (uint8_t)(150 + glow * 50),
                (uint8_t)(80 + glow * 40),
                (uint8_t)(100 + glow * 50),
                255
            };
            render_heart_icon(pos, 50, i, heart_c);
        }
        
        // 模式提示
        const char* mode_hints[3] = {"标准", "简化", "剧情"};
        Color hint_c = {150, 150, 160, 200};
        render_text(mode_hints[data->current_selection],
            (Vec2){WINDOW_WIDTH / 2 - 20, WINDOW_HEIGHT / 2 + 130}, hint_c, 14);
    }
    
    // 碎片动画
    if (data->shattering) {
        for (int i = 0; i < data->shard_count; i++) {
            Vec2 p = data->shard_pos[i];
            
            // 只在屏幕内渲染
            if (p.y < WINDOW_HEIGHT + 50) {
                Color shard = {120, 130, 150, (uint8_t)(200 - data->shatter_phase * 80)};
                
                // 不规则碎片
                render_pixel_rect((Rect){p.x - 5, p.y - 3, 10, 6}, shard, true);
            }
        }
    }
}

// ==================== 事件处理 ====================
static void new_game_handle_event(Scene* scene, SDL_Event* event) {
    NewGameData* data = (NewGameData*)scene->data;
    
    if (data->phase != NEWGAME_SELECT || data->shattering) return;
    
    if (event->type == SDL_EVENT_KEY_DOWN) {
        switch (event->key.key) {
            case SDLK_LEFT: case SDLK_A:
                data->current_selection = (data->current_selection - 1 + 3) % 3;
                break;
                
            case SDLK_RIGHT: case SDLK_D:
                data->current_selection = (data->current_selection + 1) % 3;
                break;
                
            case SDLK_RETURN: case SDLK_SPACE:
                // 选择当前模式
                data->selected_mode = (GameMode)data->current_selection;
                data->shattering = true;
                data->phase = NEWGAME_SHATTER;
                
                // 初始化碎片
                for (int i = 0; i < data->shard_count; i++) {
                    data->shard_pos[i] = (Vec2){
                        WINDOW_WIDTH / 2 + random_float(-80, 80),
                        WINDOW_HEIGHT / 2 + random_float(-60, 60)
                    };
                    data->shard_vel[i] = (Vec2){
                        random_float(-200, 200),
                        random_float(-300, -100)
                    };
                    data->shard_rot[i] = random_float(0, 6.28f);
                }
                
                // 记录选择
                engine_record_memory(MEM_DIALOG, -1, data->current_selection, "mode_select");
                break;
        }
    }
    
    if (event->type == SDL_EVENT_MOUSE_BUTTON_DOWN && event->button.button == SDL_BUTTON_LEFT) {
        Vec2 click = g_engine->mouse_pos;
        
        // 检查点击了哪个选项
        for (int i = 0; i < 3; i++) {
            Vec2 opt_pos = data->option_positions[i];
            if (click.x >= opt_pos.x - 40 && click.x <= opt_pos.x + 40 &&
                click.y >= opt_pos.y - 40 && click.y <= opt_pos.y + 40) {
                
                data->current_selection = i;
                data->selected_mode = (GameMode)i;
                data->shattering = true;
                data->phase = NEWGAME_SHATTER;
                
                // 初始化碎片
                for (int j = 0; j < data->shard_count; j++) {
                    data->shard_pos[j] = (Vec2){
                        WINDOW_WIDTH / 2 + random_float(-80, 80),
                        WINDOW_HEIGHT / 2 + random_float(-60, 60)
                    };
                    data->shard_vel[j] = (Vec2){
                        random_float(-200, 200),
                        random_float(-300, -100)
                    };
                    data->shard_rot[j] = random_float(0, 6.28f);
                }
                
                engine_record_memory(MEM_DIALOG, -1, i, "mode_select");
                break;
            }
        }
    }
}

// ==================== 场景清理 ====================
static void new_game_cleanup(Scene* scene) {
    NewGameData* data = (NewGameData*)scene->data;
    if (data) free(data);
    scene->data = NULL;
}

// ==================== 创建场景 ====================
Scene* scene_new_game_create(void) {
    return engine_create_scene(
        "new_game",
        new_game_init,
        new_game_update,
        new_game_render,
        new_game_handle_event,
        new_game_cleanup
    );
}
