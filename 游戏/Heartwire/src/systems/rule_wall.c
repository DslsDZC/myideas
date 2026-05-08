/**
 * 规则墙渐进揭示系统实现
 */

#include "rule_wall.h"
#include "line_feedback.h"
#include <stdlib.h>
#include <string.h>
#include <math.h>

// 全局实例
RuleWallSystem* g_rule_wall = NULL;

// 默认规则文本
static const char* DEFAULT_RULE_TEXTS[] = {
    "线不能交叉",
    "每个节点只能连一次",
    "心门需要完整的回路才能打开",
    "交叉的线会发光",
    "沉默也是一种连接"
};

// 草纸花反应
static const char* GRASSFLOWER_COMMENTS[] = {
    "这些字……以前没有。你带来的？",
    "你连了规则。规则……动了。",
    "……规则变了。你改的？",
    "世界不一样了。你做的。"
};

// ==================== 初始化 ====================
void rule_wall_init(void) {
    g_rule_wall = (RuleWallSystem*)calloc(1, sizeof(RuleWallSystem));
    
    // 初始化规则
    for (int i = 0; i < RULE_COUNT; i++) {
        g_rule_wall->rules[i].id = (RuleID)i;
        strcpy(g_rule_wall->rules[i].text, DEFAULT_RULE_TEXTS[i]);
        g_rule_wall->rules[i].discovered = false;
        g_rule_wall->rules[i].visible = false;
        g_rule_wall->rules[i].discovery_time = 0;
        g_rule_wall->rules[i].position = (Vec2){0, 0};
        g_rule_wall->rules[i].alpha = 0;
        g_rule_wall->rules[i].glow_phase = 0;
        g_rule_wall->rules[i].hovered = false;
    }
    
    g_rule_wall->discovered_count = 0;
    g_rule_wall->current_phase = RULE_PHASE_NONE;
    g_rule_wall->in_rule_wall = false;
    g_rule_wall->transition_progress = 0;
    g_rule_wall->connecting_rule_a = RULE_NONE;
    g_rule_wall->connecting_rule_b = RULE_NONE;
    g_rule_wall->rewrite_count = 0;
    g_rule_wall->times_entered = 0;
    g_rule_wall->rules_connected = 0;
    g_rule_wall->rules_rewritten = 0;
}

// ==================== 清理 ====================
void rule_wall_cleanup(void) {
    if (g_rule_wall) {
        free(g_rule_wall);
        g_rule_wall = NULL;
    }
}

// ==================== 更新 ====================
void rule_wall_update(float dt) {
    if (!g_rule_wall) return;
    
    // 更新规则的动画
    for (int i = 0; i < RULE_COUNT; i++) {
        Rule* r = &g_rule_wall->rules[i];
        
        if (r->discovered) {
            r->glow_phase += dt * 2.0f;
            
            // 透明度渐变
            float target_alpha = r->visible ? 1.0f : 0.3f;
            r->alpha += (target_alpha - r->alpha) * dt * 3.0f;
        }
    }
    
    // 规则墙过渡动画
    if (g_rule_wall->in_rule_wall && g_rule_wall->transition_progress < 1.0f) {
        g_rule_wall->transition_progress += dt * 2.0f;
    } else if (!g_rule_wall->in_rule_wall && g_rule_wall->transition_progress > 0) {
        g_rule_wall->transition_progress -= dt * 2.0f;
    }
}

// ==================== 阶段推进 ====================

void rule_wall_on_prologue_tutorial_complete(void) {
    if (!g_rule_wall) return;
    
    // 序章完成：第一行规则隐约可见
    g_rule_wall->current_phase = RULE_PHASE_PROLOGUE;
    
    Rule* r = &g_rule_wall->rules[RULE_NO_CROSS];
    r->discovered = true;
    r->visible = true;
    r->discovery_time = get_time_ms();
    r->position = (Vec2){WINDOW_WIDTH - 150, WINDOW_HEIGHT - 80};
    r->bounds = (Rect){
        WINDOW_WIDTH - 150, WINDOW_HEIGHT - 80,
        120, 20
    };
    
    engine_record_memory(MEM_DIALOG, -1, -1, "rule_first_discover");
}

void rule_wall_on_character_helped(int total_helped) {
    if (!g_rule_wall) return;
    
    if (total_helped >= 1 && g_rule_wall->current_phase < RULE_PHASE_AFTER_HELP_1) {
        // 帮助1个角色后：第二行规则暗淡
        g_rule_wall->current_phase = RULE_PHASE_AFTER_HELP_1;
        
        Rule* r = &g_rule_wall->rules[RULE_ONE_CONNECTION];
        r->discovered = true;
        r->visible = false; // 暗淡
        r->discovery_time = get_time_ms();
        r->position = (Vec2){WINDOW_WIDTH - 150, WINDOW_HEIGHT - 55};
        r->bounds = (Rect){
            WINDOW_WIDTH - 150, WINDOW_HEIGHT - 55,
            140, 20
        };
    }
    
    if (total_helped >= 3 && g_rule_wall->current_phase < RULE_PHASE_AFTER_HELP_3) {
        // 帮助3个角色后：第三行规则在心门前
        g_rule_wall->current_phase = RULE_PHASE_AFTER_HELP_3;
        
        Rule* r = &g_rule_wall->rules[RULE_COMPLETE_LOOP];
        r->discovered = true;
        r->visible = true;
        r->discovery_time = get_time_ms();
        r->position = (Vec2){WINDOW_WIDTH - 150, WINDOW_HEIGHT - 30};
        r->bounds = (Rect){
            WINDOW_WIDTH - 150, WINDOW_HEIGHT - 30,
            180, 20
        };
        
        g_rule_wall->discovered_count = 3;
    }
}

void rule_wall_on_reach_heart_door(void) {
    if (!g_rule_wall) return;
    
    // 可以连接规则
    if (g_rule_wall->current_phase < RULE_PHASE_CAN_CONNECT) {
        g_rule_wall->current_phase = RULE_PHASE_CAN_CONNECT;
        
        // 使所有规则可交互
        for (int i = 0; i < 3; i++) {
            g_rule_wall->rules[i].visible = true;
        }
    }
}

// ==================== 规则交互 ====================

bool rule_wall_can_connect_rules(void) {
    return g_rule_wall && 
           g_rule_wall->current_phase >= RULE_PHASE_CAN_CONNECT &&
           g_rule_wall->discovered_count >= 3;
}

void rule_wall_start_connect(RuleID rule_id) {
    if (!g_rule_wall || rule_id < 0 || rule_id >= RULE_COUNT) return;
    if (!g_rule_wall->rules[rule_id].discovered) return;
    
    g_rule_wall->connecting_rule_a = rule_id;
}

void rule_wall_complete_connect(RuleID rule_id) {
    if (!g_rule_wall || rule_id < 0 || rule_id >= RULE_COUNT) return;
    if (g_rule_wall->connecting_rule_a == RULE_NONE) return;
    if (!g_rule_wall->rules[rule_id].discovered) return;
    
    g_rule_wall->connecting_rule_b = rule_id;
    g_rule_wall->rules_connected++;
    
    // 如果连接了两条不同的规则，触发改写
    if (g_rule_wall->connecting_rule_a != g_rule_wall->connecting_rule_b) {
        rule_wall_rewrite_rules(
            g_rule_wall->connecting_rule_a,
            g_rule_wall->connecting_rule_b
        );
    }
    
    g_rule_wall->connecting_rule_a = RULE_NONE;
    g_rule_wall->connecting_rule_b = RULE_NONE;
    
    // 进入规则墙
    rule_wall_enter();
}

void rule_wall_cancel_connect(void) {
    if (!g_rule_wall) return;
    
    g_rule_wall->connecting_rule_a = RULE_NONE;
    g_rule_wall->connecting_rule_b = RULE_NONE;
}

void rule_wall_rewrite_rules(RuleID rule_a, RuleID rule_b) {
    if (!g_rule_wall) return;
    if (g_rule_wall->rewrite_count >= 16) return;
    
    // 记录改写
    int idx = g_rule_wall->rewrite_count++;
    g_rule_wall->rewrites[idx].rule_a = rule_a;
    g_rule_wall->rewrites[idx].rule_b = rule_b;
    g_rule_wall->rewrites[idx].active = true;
    
    // 生成新规则文本
    // 这里可以调用AI生成，或使用预设组合
    const char* new_rules[][2] = {
        {"交叉的线会发光", "线不能交叉+每个节点只能连一次"},
        {"断裂的线会留下痕迹", "线不能交叉+心门需要完整的回路"},
        {"沉默也算一次连接", "每个节点只能连一次+心门需要完整的回路"},
    };
    
    int combo = (rule_a + rule_b) % 3;
    strcpy(g_rule_wall->rewrites[idx].new_rule_text, new_rules[combo][0]);
    
    g_rule_wall->rules_rewritten++;
    g_rule_wall->current_phase = RULE_PHASE_AFTER_REWRITE;
    
    engine_record_memory(MEM_DIALOG, rule_a, rule_b, "rule_rewrite");
}

// ==================== 进入/离开 ====================

void rule_wall_enter(void) {
    if (!g_rule_wall) return;
    
    g_rule_wall->in_rule_wall = true;
    g_rule_wall->transition_progress = 0;
    g_rule_wall->times_entered++;
    g_rule_wall->current_phase = RULE_PHASE_IN_RULE_WALL;
    
    // 设置规则位置（在规则墙内）
    for (int i = 0; i < 3; i++) {
        float angle = (float)i / 3.0f * 6.28f;
        float dist = 150;
        g_rule_wall->rules[i].position = (Vec2){
            WINDOW_WIDTH / 2 + cosf(angle) * dist,
            WINDOW_HEIGHT / 2 + sinf(angle) * dist
        };
        g_rule_wall->rules[i].bounds = (Rect){
            g_rule_wall->rules[i].position.x - 60,
            g_rule_wall->rules[i].position.y - 10,
            120, 20
        };
    }
    
    engine_record_memory(MEM_SCENE_ENTER, -1, -1, "rule_wall");
}

void rule_wall_exit(void) {
    if (!g_rule_wall) return;
    
    g_rule_wall->in_rule_wall = false;
    g_rule_wall->current_phase = RULE_PHASE_AFTER_REWRITE;
}

// ==================== 渲染 ====================

void rule_wall_render_watermarks(float global_alpha) {
    if (!g_rule_wall) return;
    
    // 根据阶段渲染已发现的规则水印
    for (int i = 0; i < 3; i++) {
        Rule* r = &g_rule_wall->rules[i];
        if (!r->discovered) continue;
        
        float alpha = r->alpha * global_alpha;
        if (alpha < 0.05f) continue;
        
        // 水印位置
        Vec2 pos = r->position;
        
        // 发光效果
        float glow = (sinf(r->glow_phase) + 1) * 0.5f;
        Color watermark_c = {
            80 + (int)(glow * 30),
            90 + (int)(glow * 30),
            100 + (int)(glow * 40),
            (uint8_t)(alpha * 80)
        };
        
        render_text(r->text, pos, watermark_c, 10);
        
        // 悬停高亮
        if (r->hovered) {
            Color highlight = {100, 150, 200, (uint8_t)(alpha * 100)};
            render_pixel_rect(r->bounds, highlight, false);
        }
    }
}

void rule_wall_render_space(void) {
    if (!g_rule_wall || g_rule_wall->transition_progress <= 0) return;
    
    float progress = g_rule_wall->transition_progress;
    
    // 背景：深黑
    uint8_t bg_alpha = (uint8_t)(progress * 255);
    SDL_SetRenderDrawBlendMode(g_engine->renderer, SDL_BLENDMODE_BLEND);
    SDL_SetRenderDrawColor(g_engine->renderer, 5, 5, 10, bg_alpha);
    SDL_Rect screen = {0, 0, WINDOW_WIDTH, WINDOW_HEIGHT};
    SDL_RenderFillRect(g_engine->renderer, &screen);
    
    if (progress < 0.5f) return;
    
    // 规则节点
    rule_wall_render_rules();
    
    // 连接中的线
    rule_wall_render_connecting_line();
}

void rule_wall_render_rules(void) {
    if (!g_rule_wall) return;
    
    for (int i = 0; i < RULE_COUNT; i++) {
        Rule* r = &g_rule_wall->rules[i];
        if (!r->discovered) continue;
        
        Vec2 pos = r->position;
        
        // 规则节点背景
        Color bg = r->hovered ? 
            (Color){60, 70, 90, 220} : (Color){30, 35, 50, 200};
        render_pixel_rect(r->bounds, bg, true);
        
        // 边框
        Color border = r->hovered ? 
            (Color){120, 150, 200, 255} : (Color){80, 100, 140, 255};
        render_pixel_rect(r->bounds, border, false);
        
        // 文字
        Color text_c = {180, 190, 210, 255};
        render_text(r->text, (Vec2){pos.x - 50, pos.y - 5}, text_c, 10);
    }
}

void rule_wall_render_connecting_line(void) {
    if (!g_rule_wall || g_rule_wall->connecting_rule_a == RULE_NONE) return;
    
    Rule* from = &g_rule_wall->rules[g_rule_wall->connecting_rule_a];
    
    Color line_c = {100, 150, 200, 200};
    render_pixel_line(from->position, g_rule_wall->connect_end, line_c);
}

// ==================== 查询 ====================

const char* rule_wall_get_text(RuleID id) {
    if (id < 0 || id >= RULE_COUNT) return "";
    return g_rule_wall->rules[id].text;
}

bool rule_wall_is_discovered(RuleID id) {
    if (id < 0 || id >= RULE_COUNT) return false;
    return g_rule_wall->rules[id].discovered;
}

int rule_wall_get_discovered_count(void) {
    return g_rule_wall ? g_rule_wall->discovered_count : 0;
}

// ==================== 草纸花反应 ====================

const char* rule_wall_get_grassflower_comment(int event_type) {
    if (event_type < 0 || event_type > RULE_EVENT_RULES_CHANGED) return "";
    return GRASSFLOWER_COMMENTS[event_type];
}
