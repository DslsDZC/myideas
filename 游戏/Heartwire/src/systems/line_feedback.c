/**
 * 连线质感反馈系统实现
 * 触感、音效、视觉层次反馈
 */

#include "line_feedback.h"
#include <stdlib.h>
#include <string.h>
#include <math.h>

// 全局实例
LineFeedback* g_line_feedback = NULL;

// 草纸花对失败的评论
static const char* FAIL_COMMENTS[] = {
    "",  // FAIL_NONE
    "小心。差点缠上。",  // FAIL_LIGHT_CROSS
    "断了。重新来。",  // FAIL_CLEAR_CROSS
    "慢点。它怕急。",  // FAIL_TOO_FAST
    "你怕了？它也怕。",  // FAIL_HESITATE
    "不想连就算了。"  // FAIL_CANCEL
};

// 草纸花对成功的评论
static const char* SUCCESS_COMMENTS[] = {
    "",  // SUCCESS_NORMAL
    "……好了。通了。",  // SUCCESS_COMPLETE_LOOP
    "你连到外面去了。",  // SUCCESS_TO_SCREEN_OUT
    "窗子……连上了。"  // SUCCESS_CROSS_WORLD
};

// ==================== 初始化 ====================
void line_feedback_init(void) {
    g_line_feedback = (LineFeedback*)calloc(1, sizeof(LineFeedback));
    
    g_line_feedback->is_drawing = false;
    g_line_feedback->draw_time = 0;
    g_line_feedback->draw_speed = 0;
    g_line_feedback->last_speed = 0;
    g_line_feedback->hesitation_time = 0;
    
    g_line_feedback->cross_count = 0;
    g_line_feedback->cross_intensity = 0;
    
    g_line_feedback->in_resistance_zone = false;
    g_line_feedback->resistance_strength = 0;
    
    g_line_feedback->at_edge = false;
    g_line_feedback->edge_timer = 0;
    
    g_line_feedback->glow_phase = 0;
    g_line_feedback->tremor_amount = 0;
    g_line_feedback->crack_phase = 0;
    g_line_feedback->line_color = COLOR_LINE;
    g_line_feedback->line_alpha = 255;
    
    g_line_feedback->feedback_triggered = false;
    g_line_feedback->last_fail = FAIL_NONE;
    g_line_feedback->last_success = SUCCESS_NORMAL;
}

// ==================== 清理 ====================
void line_feedback_cleanup(void) {
    if (g_line_feedback) {
        free(g_line_feedback);
        g_line_feedback = NULL;
    }
}

// ==================== 更新 ====================
void line_feedback_update(float dt) {
    if (!g_line_feedback) return;
    
    // 发光相位
    g_line_feedback->glow_phase += dt * 4.0f;
    
    // 划线状态更新
    if (g_line_feedback->is_drawing) {
        g_line_feedback->draw_time += dt;
        
        // 犹豫检测
        if (g_line_feedback->draw_speed < 10.0f) {
            g_line_feedback->hesitation_time += dt;
            
            // 犹豫超过阈值，线变重
            if (g_line_feedback->hesitation_time > LINE_HESITATE_THRESHOLD) {
                g_line_feedback->tremor_amount = fminf(8.0f, 
                    g_line_feedback->tremor_amount + dt * 2.0f);
                g_line_feedback->line_alpha = fmaxf(100, 
                    g_line_feedback->line_alpha - dt * 30);
            }
        } else {
            g_line_feedback->hesitation_time = 0;
        }
        
        // 太急检测
        if (g_line_feedback->draw_speed > LINE_TOO_FAST_THRESHOLD) {
            g_line_feedback->tremor_amount = fminf(15.0f,
                g_line_feedback->tremor_amount + dt * 3.0f);
        }
        
        // 边缘计时
        if (g_line_feedback->at_edge) {
            g_line_feedback->edge_timer += dt;
        }
    }
    
    // 裂纹扩散
    if (g_line_feedback->crack_phase > 0) {
        g_line_feedback->crack_phase += dt;
        if (g_line_feedback->crack_phase > 1.0f) {
            g_line_feedback->crack_phase = 0;
        }
    }
    
    // 抖动衰减
    if (!g_line_feedback->is_drawing) {
        g_line_feedback->tremor_amount *= 0.9f;
        g_line_feedback->line_alpha = 255;
    }
}

// ==================== 开始划线 ====================
void line_feedback_start(Vec2 start_pos) {
    (void)start_pos;
    
    g_line_feedback->is_drawing = true;
    g_line_feedback->draw_time = 0;
    g_line_feedback->draw_speed = 0;
    g_line_feedback->hesitation_time = 0;
    g_line_feedback->cross_count = 0;
    g_line_feedback->cross_intensity = 0;
    g_line_feedback->tremor_amount = 0;
    g_line_feedback->line_color = COLOR_LINE;
    g_line_feedback->line_alpha = 255;
    g_line_feedback->feedback_triggered = false;
    g_line_feedback->at_edge = false;
    g_line_feedback->edge_timer = 0;
}

// ==================== 划线中 ====================
void line_feedback_update_drawing(Vec2 current_pos, Vec2 last_pos, float dt) {
    if (!g_line_feedback->is_drawing) return;
    
    // 计算速度
    float dist = vec2_distance(current_pos, last_pos);
    g_line_feedback->last_speed = g_line_feedback->draw_speed;
    g_line_feedback->draw_speed = dist / dt;
    
    // 阻力区域效果
    if (g_line_feedback->in_resistance_zone) {
        g_line_feedback->tremor_amount = g_line_feedback->resistance_strength * 3.0f;
        
        // 颜色变化
        g_line_feedback->line_color = (Color){
            (uint8_t)(COLOR_LINE.r * 0.7f),
            (uint8_t)(COLOR_LINE.g * 0.7f),
            (uint8_t)(COLOR_LINE.b * 1.2f),
            255
        };
    } else {
        g_line_feedback->line_color = COLOR_LINE;
    }
    
    // 边缘效果
    if (g_line_feedback->at_edge) {
        // 阻力急剧增大
        g_line_feedback->tremor_amount = 10.0f + sinf(g_line_feedback->edge_timer * 10) * 5.0f;
    }
}

// ==================== 停止划线 ====================
void line_feedback_stop(void) {
    g_line_feedback->is_drawing = false;
    g_line_feedback->in_resistance_zone = false;
    g_line_feedback->at_edge = false;
}

// ==================== 检测到交叉 ====================
void line_feedback_on_cross(Vec2 cross_point, float intensity) {
    (void)cross_point;
    
    g_line_feedback->cross_count++;
    g_line_feedback->cross_intensity = fmaxf(g_line_feedback->cross_intensity, intensity);
    
    // 交叉导致抖动
    g_line_feedback->tremor_amount = fminf(20.0f, 
        g_line_feedback->tremor_amount + intensity * 10.0f);
    
    // 根据强度判断失败类型
    if (intensity < 0.3f) {
        // 轻微交叉 - 不算失败，只是警告
        g_line_feedback->line_color = (Color){255, 200, 100, 255};
    } else {
        // 明确交叉 - 触发失败
        line_feedback_on_fail(FAIL_CLEAR_CROSS);
    }
}

// ==================== 进入阻力区域 ====================
void line_feedback_enter_resistance(float strength) {
    g_line_feedback->in_resistance_zone = true;
    g_line_feedback->resistance_strength = strength;
}

// ==================== 离开阻力区域 ====================
void line_feedback_exit_resistance(void) {
    g_line_feedback->in_resistance_zone = false;
    g_line_feedback->resistance_strength = 0;
}

// ==================== 到达屏幕边缘 ====================
void line_feedback_at_edge(int edge_side) {
    (void)edge_side;
    
    g_line_feedback->at_edge = true;
    g_line_feedback->edge_timer = 0;
}

// ==================== 离开边缘 ====================
void line_feedback_leave_edge(void) {
    g_line_feedback->at_edge = false;
    g_line_feedback->edge_timer = 0;
}

// ==================== 连接成功 ====================
void line_feedback_on_success(LineSuccessType type, int node_a, int node_b) {
    (void)node_a;
    (void)node_b;
    
    g_line_feedback->last_success = type;
    g_line_feedback->feedback_triggered = true;
    
    // 重置效果
    g_line_feedback->tremor_amount = 0;
    g_line_feedback->line_alpha = 255;
    g_line_feedback->line_color = (Color){150, 200, 150, 255}; // 成功颜色
    
    // 记录
    engine_record_memory(MEM_CONNECT, node_a, node_b, 
        type == SUCCESS_CROSS_WORLD ? "cross_world" : "normal");
}

// ==================== 连接失败 ====================
void line_feedback_on_fail(LineFailType type) {
    g_line_feedback->last_fail = type;
    g_line_feedback->feedback_triggered = true;
    
    // 线变红
    g_line_feedback->line_color = (Color){255, 80, 80, 255};
    g_line_feedback->crack_phase = 0.01f; // 开始裂纹
}

// ==================== 草纸花评论 ====================
const char* line_feedback_get_grassflower_fail_comment(LineFailType type) {
    if (type < 0 || type > FAIL_CANCEL) return "";
    return FAIL_COMMENTS[type];
}

const char* line_feedback_get_grassflower_success_comment(LineSuccessType type) {
    if (type < 0 || type > SUCCESS_CROSS_WORLD) return "";
    return SUCCESS_COMMENTS[type];
}

// ==================== 渲染连线 ====================
void line_feedback_render_line(Vec2 start, Vec2 end, Color base_color) {
    LineFeedback* fb = g_line_feedback;
    if (!fb) {
        render_pixel_line(start, end, base_color);
        return;
    }
    
    // 应用抖动
    Vec2 tremor_offset = {0, 0};
    if (fb->tremor_amount > 0) {
        tremor_offset = (Vec2){
            sinf(fb->glow_phase * 20.0f) * fb->tremor_amount,
            cosf(fb->glow_phase * 23.0f) * fb->tremor_amount
        };
    }
    
    // 使用当前颜色
    Color line_c = fb->line_color;
    line_c.a = (uint8_t)(fb->line_alpha * base_color.a / 255.0f);
    
    // 计算线段方向和长度
    Vec2 dir = vec2_normalize(vec2_sub(end, start));
    float len = vec2_distance(start, end);
    
    // 绘制主线条（带抖动）
    Vec2 perturbed_start = vec2_add(start, tremor_offset);
    Vec2 perturbed_end = vec2_add(end, vec2_scale(tremor_offset, 0.5f));
    
    // 线条发光效果
    if (fb->is_drawing) {
        Color glow = {
            line_c.r, line_c.g, line_c.b,
            (uint8_t)(50 + sinf(fb->glow_phase) * 30)
        };
        // 粗发光线
        for (int offset = -1; offset <= 1; offset++) {
            Vec2 perp = { -dir.y * offset * PIXEL_SIZE, dir.x * offset * PIXEL_SIZE };
            render_pixel_line(
                vec2_add(perturbed_start, perp),
                vec2_add(perturbed_end, perp),
                glow);
        }
    }
    
    // 主线条
    render_pixel_line(perturbed_start, perturbed_end, line_c);
    
    // 拖尾残影
    if (fb->is_drawing && fb->draw_speed > 50) {
        for (int i = 1; i <= 3; i++) {
            float t = i * 0.1f;
            Vec2 trail_pos = vec2_add(start, vec2_scale(dir, len * t));
            Color trail_c = {line_c.r, line_c.g, line_c.b, (uint8_t)(100 - i * 25)};
            render_pixel_circle(trail_pos, 2, trail_c, true);
        }
    }
    
    // 裂纹效果
    if (fb->crack_phase > 0) {
        float crack_dist = fb->crack_phase * CRACK_SPREAD_SPEED;
        int crack_count = 5;
        for (int i = 0; i < crack_count; i++) {
            float angle = (float)i / crack_count * 6.28f + fb->glow_phase;
            Vec2 crack_start = vec2_add(end, tremor_offset);
            Vec2 crack_end = {
                crack_start.x + cosf(angle) * crack_dist,
                crack_start.y + sinf(angle) * crack_dist
            };
            Color crack_c = {255, 100, 100, (uint8_t)(200 * (1 - fb->crack_phase))};
            render_pixel_line(crack_start, crack_end, crack_c);
        }
    }
}

// ==================== 渲染节点 ====================
void line_feedback_render_node(Vec2 pos, float radius, Color base_color, bool connected) {
    LineFeedback* fb = g_line_feedback;
    
    Color node_color = base_color;
    
    // 已连接：发光
    if (connected) {
        node_color = (Color){150, 200, 150, 255};
        
        // 外发光
        if (fb) {
            float pulse = (sinf(fb->glow_phase) + 1) * 0.5f;
            Color glow = {node_color.r, node_color.g, node_color.b, (uint8_t)(50 + pulse * 50)};
            render_pixel_circle(pos, radius + 5 + pulse * 3, glow, false);
        }
    }
    
    // 主体
    render_pixel_circle(pos, radius, node_color, true);
    
    // 高光
    Color highlight = {
        (uint8_t)fminf(255, node_color.r + 50),
        (uint8_t)fminf(255, node_color.g + 50),
        (uint8_t)fminf(255, node_color.b + 50),
        180
    };
    render_pixel_circle((Vec2){pos.x - radius * 0.3f, pos.y - radius * 0.3f}, 
        radius * 0.3f, highlight, true);
}

// ==================== 渲染水印规则 ====================
void line_feedback_render_rule_watermark(int rule_index, float alpha) {
    const char* rules[] = {
        "线不能交叉",
        "每个节点只能连一次",
        "心门需要完整的回路才能打开"
    };
    
    if (rule_index < 0 || rule_index >= 3) return;
    
    // 水印位置（背景右下角）
    Vec2 watermark_pos = {WINDOW_WIDTH - 150, WINDOW_HEIGHT - 80 + rule_index * 25};
    
    Color watermark_c = {80, 90, 100, (uint8_t)(alpha * 60)};
    render_text(rules[rule_index], watermark_pos, watermark_c, 10);
}

// ==================== 渲染失败效果 ====================
void line_feedback_render_fail_effect(void) {
    LineFeedback* fb = g_line_feedback;
    if (!fb || fb->last_fail == FAIL_NONE) return;
    
    // 闪烁红色背景
    if (fb->crack_phase > 0 && fb->crack_phase < 0.5f) {
        uint8_t flash = (uint8_t)((0.5f - fb->crack_phase) * 100);
        SDL_SetRenderDrawBlendMode(g_engine->renderer, SDL_BLENDMODE_BLEND);
        SDL_SetRenderDrawColor(g_engine->renderer, 255, 80, 80, flash);
        SDL_Rect screen = {0, 0, WINDOW_WIDTH, WINDOW_HEIGHT};
        SDL_RenderFillRect(g_engine->renderer, &screen);
    }
}

// ==================== 渲染成功效果 ====================
void line_feedback_render_success_effect(void) {
    LineFeedback* fb = g_line_feedback;
    if (!fb || fb->last_success == SUCCESS_NORMAL) return;
    
    // 完成回路：脉冲光
    if (fb->last_success == SUCCESS_COMPLETE_LOOP) {
        float pulse = (sinf(fb->glow_phase * 2) + 1) * 0.5f;
        uint8_t brightness = (uint8_t)(100 + pulse * 50);
        Color pulse_c = {brightness, brightness + 50, brightness, 50};
        
        // 从中心扩散的波纹
        for (int i = 0; i < 3; i++) {
            float r = 50 + i * 40 + pulse * 20;
            render_pixel_circle((Vec2){WINDOW_WIDTH/2, WINDOW_HEIGHT/2}, r, pulse_c, false);
        }
    }
    
    // 连到屏幕外：边缘发光
    if (fb->last_success == SUCCESS_TO_SCREEN_OUT) {
        // 四边发光
        Color edge_glow = {100, 150, 200, 80};
        for (int i = 0; i < 10; i++) {
            render_pixel_line((Vec2){0, i * 5}, (Vec2){WINDOW_WIDTH, i * 5}, edge_glow);
            render_pixel_line((Vec2){0, WINDOW_HEIGHT - i * 5}, 
                (Vec2){WINDOW_WIDTH, WINDOW_HEIGHT - i * 5}, edge_glow);
            render_pixel_line((Vec2){i * 5, 0}, (Vec2){i * 5, WINDOW_HEIGHT}, edge_glow);
            render_pixel_line((Vec2){WINDOW_WIDTH - i * 5, 0}, 
                (Vec2){WINDOW_WIDTH - i * 5, WINDOW_HEIGHT}, edge_glow);
        }
    }
}
