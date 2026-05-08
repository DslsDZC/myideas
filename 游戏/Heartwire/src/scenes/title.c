/**
 * 启动界面场景
 * 一片像素化的数据废墟，标题 Heartwire，按任意键连接
 */

#include "scenes.h"
#include <stdlib.h>
#include <string.h>
#include <math.h>

// ==================== 阶段定义 ====================
typedef enum {
    TITLE_PHASE_FADEIN,    // 淡入
    TITLE_PHASE_WAIT,      // 等待按键
    TITLE_PHASE_PROMPT,    // 提示闪烁
    TITLE_PHASE_TRANSITION // 过渡到主菜单
} TitlePhase;

// ==================== 场景初始化 ====================
static void title_init(Scene* scene) {
    TitleData* data = (TitleData*)calloc(1, sizeof(TitleData));
    scene->data = data;
    
    data->phase = TITLE_PHASE_FADEIN;
    data->phase_timer = 0;
    data->title_alpha = 0;
    data->title_glow = 0;
    data->pulse_phase = 0;
    data->prompt_blink = 0;
    data->transitioning = false;
    data->transition_alpha = 0;
    
    // 初始化光脉位置
    data->pulse_positions[0] = (Vec2){WINDOW_WIDTH * 0.15f, WINDOW_HEIGHT * 0.25f};
    data->pulse_positions[1] = (Vec2){WINDOW_WIDTH * 0.85f, WINDOW_HEIGHT * 0.35f};
    data->pulse_positions[2] = (Vec2){WINDOW_WIDTH * 0.20f, WINDOW_HEIGHT * 0.70f};
    data->pulse_positions[3] = (Vec2){WINDOW_WIDTH * 0.80f, WINDOW_HEIGHT * 0.65f};
    data->pulse_positions[4] = (Vec2){WINDOW_WIDTH * 0.50f, WINDOW_HEIGHT * 0.80f};
    
    // 初始化废墟粒子
    data->debris_count = 40;
    for (int i = 0; i < data->debris_count; i++) {
        data->debris_pos[i] = (Vec2){
            random_float(0, WINDOW_WIDTH),
            random_float(0, WINDOW_HEIGHT)
        };
        data->debris_alpha[i] = random_float(0.1f, 0.4f);
    }
    
    SDL_Log("启动界面初始化");
}

// ==================== 场景更新 ====================
static void title_update(Scene* scene, float dt) {
    TitleData* data = (TitleData*)scene->data;
    
    data->phase_timer += dt;
    data->pulse_phase += dt * 1.5f;
    
    switch (data->phase) {
        case TITLE_PHASE_FADEIN:
            // 淡入标题（2秒）
            data->title_alpha = fminf(1.0f, data->phase_timer / 2.0f);
            if (data->phase_timer >= 2.0f) {
                data->phase = TITLE_PHASE_WAIT;
                data->phase_timer = 0;
            }
            break;
            
        case TITLE_PHASE_WAIT:
            // 等待任意键
            data->title_glow = (sinf(data->phase_timer * 2.0f) + 1.0f) * 0.5f;
            data->prompt_blink = (sinf(data->phase_timer * 3.0f) + 1.0f) * 0.5f;
            
            // 等待3秒后显示提示
            if (data->phase_timer >= 3.0f) {
                data->phase = TITLE_PHASE_PROMPT;
            }
            break;
            
        case TITLE_PHASE_PROMPT:
            // 提示闪烁
            data->title_glow = (sinf(data->phase_timer * 2.0f) + 1.0f) * 0.5f;
            data->prompt_blink = (sinf(data->phase_timer * 4.0f) + 1.0f) * 0.5f;
            
            if (data->transitioning) {
                data->transition_alpha += dt * 2.0f;
                if (data->transition_alpha >= 1.0f) {
                    // 过渡到主菜单
                    Scene* main_menu = scene_main_menu_create();
                    engine_set_scene(main_menu);
                }
            }
            break;
            
        case TITLE_PHASE_TRANSITION:
            data->transition_alpha += dt * 1.5f;
            if (data->transition_alpha >= 1.0f) {
                Scene* main_menu = scene_main_menu_create();
                engine_set_scene(main_menu);
            }
            break;
    }
    
    // 更新废墟粒子
    for (int i = 0; i < data->debris_count; i++) {
        data->debris_pos[i].y += dt * 5.0f;
        if (data->debris_pos[i].y > WINDOW_HEIGHT + 20) {
            data->debris_pos[i].y = -20;
            data->debris_pos[i].x = random_float(0, WINDOW_WIDTH);
        }
    }
}

// ==================== 场景渲染 ====================
static void title_render(Scene* scene) {
    TitleData* data = (TitleData*)scene->data;
    
    // 背景渐变
    SDL_SetRenderDrawColor(g_engine->renderer, 5, 5, 15, 255);
    SDL_RenderClear(g_engine->renderer);
    
    // 渲染废墟粒子
    for (int i = 0; i < data->debris_count; i++) {
        uint8_t alpha = (uint8_t)(data->debris_alpha[i] * 180);
        Color c = {30, 30, 50, alpha};
        int size = 2 + (i % 3) * 2;
        render_pixel_rect((Rect){
            (int)data->debris_pos[i].x,
            (int)data->debris_pos[i].y,
            size, size
        }, c, true);
    }
    
    // 渲染光脉
    for (int i = 0; i < 5; i++) {
        float pulse = (sinf(data->pulse_phase + i * 1.2f) + 1.0f) * 0.5f;
        uint8_t brightness = (uint8_t)(40 + pulse * 80);
        Color pulse_color = {brightness/2, brightness, brightness + 30, (uint8_t)(100 + pulse * 100)};
        
        render_pixel_circle(data->pulse_positions[i], 3 + pulse * 4, pulse_color, true);
        
        // 光晕
        Color glow_color = {brightness/4, brightness/2, brightness, 40};
        render_pixel_circle(data->pulse_positions[i], 8 + pulse * 6, glow_color, false);
    }
    
    // 渲染标题 Heartwire
    if (data->title_alpha > 0) {
        // 标题位置
        Vec2 title_pos = {WINDOW_WIDTH / 2 - 80, WINDOW_HEIGHT / 2 - 40};
        
        // 标题发光
        uint8_t glow_alpha = (uint8_t)(data->title_glow * 100 * data->title_alpha);
        Color glow_c = {100, 150, 200, glow_alpha};
        render_text("Heartwire", (Vec2){title_pos.x + 1, title_pos.y + 1}, glow_c, 36);
        
        // 标题主体
        uint8_t alpha = (uint8_t)(data->title_alpha * 255);
        Color title_c = {180, 200, 220, alpha};
        render_text("Heartwire", title_pos, title_c, 36);
        
        // 标题下方的线（像节点连接）
        if (data->title_alpha > 0.5f) {
            float line_alpha = (data->title_alpha - 0.5f) * 2.0f;
            Color line_c = {80, 120, 160, (uint8_t)(line_alpha * 150)};
            
            // 画几条细线连接字母位置
            for (int i = 0; i < 5; i++) {
                Vec2 line_start = {title_pos.x + 20 + i * 30, title_pos.y + 25};
                Vec2 line_end = {title_pos.x + 40 + i * 30, title_pos.y + 30};
                render_pixel_line(line_start, line_end, line_c);
            }
        }
    }
    
    // 渲染提示文字 "按任意键 连接"
    if (data->phase >= TITLE_PHASE_PROMPT) {
        uint8_t alpha = (uint8_t)(data->prompt_blink * 200);
        Color prompt_c = {120, 140, 160, alpha};
        render_text("按任意键 连接", 
            (Vec2){WINDOW_WIDTH / 2 - 60, WINDOW_HEIGHT / 2 + 40}, 
            prompt_c, 16);
    }
    
    // 过渡遮罩
    if (data->transition_alpha > 0) {
        uint8_t a = (uint8_t)(data->transition_alpha * 255);
        SDL_SetRenderDrawBlendMode(g_engine->renderer, SDL_BLENDMODE_BLEND);
        SDL_SetRenderDrawColor(g_engine->renderer, 200, 220, 255, a);
        SDL_Rect screen = {0, 0, WINDOW_WIDTH, WINDOW_HEIGHT};
        SDL_RenderFillRect(g_engine->renderer, &screen);
    }
}

// ==================== 事件处理 ====================
static void title_handle_event(Scene* scene, SDL_Event* event) {
    TitleData* data = (TitleData*)scene->data;
    
    if (data->phase >= TITLE_PHASE_WAIT && !data->transitioning) {
        // 任意键
        if (event->type == SDL_EVENT_KEY_DOWN || 
            event->type == SDL_EVENT_MOUSE_BUTTON_DOWN ||
            event->type == SDL_EVENT_FINGER_DOWN) {
            data->transitioning = true;
            
            // 记录
            engine_record_memory(MEM_DIALOG, -1, -1, "title_press_any_key");
        }
    }
}

// ==================== 场景清理 ====================
static void title_cleanup(Scene* scene) {
    TitleData* data = (TitleData*)scene->data;
    if (data) free(data);
    scene->data = NULL;
}

// ==================== 创建场景 ====================
Scene* scene_title_create(void) {
    return engine_create_scene(
        "title",
        title_init,
        title_update,
        title_render,
        title_handle_event,
        title_cleanup
    );
}
