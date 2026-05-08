/**
 * 草纸花实体实现
 * 由错误弹窗拼成的花
 */

#include "entities.h"
#include <stdlib.h>
#include <string.h>
#include <math.h>

// 弹窗默认文本
static const char* DEFAULT_POPUP_TEXTS[] = {
    "找不到心",
    "连接超时",
    "内存不足",
    "未知错误",
    "???",
    "404",
    "断线",
    "...",
};

// ==================== 创建 ====================
GrassFlower* grassflower_create(Vec2 pos) {
    GrassFlower* gf = (GrassFlower*)calloc(1, sizeof(GrassFlower));
    gf->entity_id = -1; // 会被场景分配
    gf->position = pos;
    
    // 初始化弹窗
    gf->popup_count = 8;
    for (int i = 0; i < gf->popup_count && i < 32; i++) {
        strncpy(gf->popup_texts[i], DEFAULT_POPUP_TEXTS[i], 255);
        gf->popup_offsets[i] = random_float(0, 6.28f);
        gf->popup_angles[i] = random_float(-0.2f, 0.2f);
    }
    
    // 初始化乱线（背面）
    gf->wire_count = 24;
    for (int i = 0; i < gf->wire_count; i++) {
        float angle = (float)i / gf->wire_count * 6.28f;
        float dist = 20 + random_float(0, 30);
        gf->wire_points[i] = (Vec2){
            pos.x + cosf(angle) * dist,
            pos.y + sinf(angle) * dist
        };
    }
    
    gf->bob_phase = 0;
    gf->glitch_timer = 0;
    gf->has_met_player = false;
    strncpy(gf->status_text, "找不到心", 63);
    
    return gf;
}

// ==================== 更新 ====================
void grassflower_update(GrassFlower* gf, float dt) {
    // 浮动动画
    gf->bob_phase += dt * 2.0f;
    
    // 故障效果
    gf->glitch_timer -= dt;
    if (gf->glitch_timer <= 0) {
        // 随机触发故障
        if (random_float(0, 1) < 0.02f) {
            gf->glitch_timer = 0.1f;
        }
    }
    
    // 更新弹窗偏移
    for (int i = 0; i < gf->popup_count; i++) {
        gf->popup_offsets[i] += dt * 0.5f;
    }
}

// ==================== 渲染 ====================
void grassflower_render(GrassFlower* gf) {
    Vec2 base_pos = gf->position;
    
    // 浮动效果
    base_pos.y += sinf(gf->bob_phase) * 3.0f;
    
    // 渲染背后的乱线
    Color wire_color = (gf->glitch_timer > 0) ? 
        (Color){100, 50, 80, 200} : (Color){60, 40, 60, 150};
    
    for (int i = 0; i < gf->wire_count; i++) {
        // 乱线到中心
        render_pixel_line(gf->wire_points[i], base_pos, wire_color);
    }
    
    // 渲染弹窗（花瓣）
    float petal_radius = 30.0f;
    for (int i = 0; i < gf->popup_count; i++) {
        float angle = (float)i / gf->popup_count * 6.28f + gf->popup_offsets[i] * 0.1f;
        Vec2 petal_pos = {
            base_pos.x + cosf(angle) * petal_radius,
            base_pos.y + sinf(angle) * petal_radius
        };
        
        // 弹窗背景
        Rect popup_rect = {
            (int)petal_pos.x - 20,
            (int)petal_pos.y - 10,
            40, 20
        };
        
        Color popup_bg = (i == 0) ? 
            (Color){80, 80, 90, 230} : (Color){50, 50, 60, 180};
        render_pixel_rect(popup_rect, popup_bg, true);
        render_pixel_rect(popup_rect, COLOR_TEXT_DIM, false);
        
        // 只有最上面的弹窗显示清晰文字
        if (i == 0) {
            render_text(gf->status_text, 
                (Vec2){petal_pos.x - 18, petal_pos.y - 6},
                COLOR_TEXT, 12);
        }
    }
    
    // 中心
    render_pixel_circle(base_pos, 8, COLOR_HEART, true);
}

// ==================== 设置状态文本 ====================
void grassflower_set_status(GrassFlower* gf, const char* text) {
    strncpy(gf->status_text, text, 63);
}

// ==================== 说话 ====================
void grassflower_say(GrassFlower* gf, const char* text) {
    engine_show_dialog("草纸花", text);
    engine_record_memory(MEM_DIALOG, gf->entity_id, -1, text);
}

void grassflower_say_with_options(GrassFlower* gf, const char* text,
    const char** options, int count)
{
    engine_show_dialog_with_options("草纸花", text, options, count);
}
