/**
 * 规则墙渐进揭示系统
 * 从序章到心门前逐步显示规则水印，最终可以连接规则进入规则墙
 */

#ifndef RULE_WALL_H
#define RULE_WALL_H

#include "engine.h"

// ==================== 规则定义 ====================
typedef enum {
    RULE_NONE = -1,
    RULE_NO_CROSS,          // 线不能交叉
    RULE_ONE_CONNECTION,    // 每个节点只能连一次
    RULE_COMPLETE_LOOP,     // 心门需要完整的回路才能打开
    RULE_CUSTOM_1,          // AI/玩家生成的自定义规则1
    RULE_CUSTOM_2,          // AI/玩家生成的自定义规则2
    RULE_COUNT
} RuleID;

// ==================== 规则状态 ====================
typedef struct {
    RuleID id;
    char text[128];
    bool discovered;        // 是否已被发现
    bool visible;           // 当前是否可见
    float discovery_time;   // 发现时间
    
    // 位置（用于渲染和交互）
    Vec2 position;
    Rect bounds;
    
    // 动画
    float alpha;
    float glow_phase;
    bool hovered;
    
} Rule;

// ==================== 规则墙系统 ====================
typedef struct {
    // 规则列表
    Rule rules[RULE_COUNT];
    int discovered_count;
    
    // 当前阶段
    enum {
        RULE_PHASE_NONE,           // 未开始
        RULE_PHASE_PROLOGUE,        // 序章：第一行水印隐约可见
        RULE_PHASE_AFTER_HELP_1,    // 帮助1个角色后：第二行水印暗淡
        RULE_PHASE_AFTER_HELP_3,    // 帮助3个角色后：第三行水印在心门前
        RULE_PHASE_CAN_CONNECT,     // 可以连接水印
        RULE_PHASE_IN_RULE_WALL,    // 在规则墙内
        RULE_PHASE_AFTER_REWRITE    // 改写规则后
    } current_phase;
    
    // 规则墙空间
    bool in_rule_wall;
    float transition_progress;
    
    // 连接中的规则
    int connecting_rule_a;
    int connecting_rule_b;
    Vec2 connect_end;
    
    // 改写历史
    struct {
        RuleID rule_a;
        RuleID rule_b;
        char new_rule_text[128];
        bool active;
    } rewrites[16];
    int rewrite_count;
    
    // 触发统计
    int times_entered;
    int rules_connected;
    int rules_rewritten;
    
} RuleWallSystem;

extern RuleWallSystem* g_rule_wall;

// ==================== 初始化/清理 ====================
void rule_wall_init(void);
void rule_wall_cleanup(void);

// ==================== 更新 ====================
void rule_wall_update(float dt);

// ==================== 阶段推进 ====================

// 序章完成教学连线后调用
void rule_wall_on_prologue_tutorial_complete(void);

// 帮助角色后调用
void rule_wall_on_character_helped(int total_helped);

// 到达心门前调用
void rule_wall_on_reach_heart_door(void);

// ==================== 规则交互 ====================

// 检查是否可以连接规则
bool rule_wall_can_connect_rules(void);

// 开始连接规则
void rule_wall_start_connect(RuleID rule_id);

// 完成规则连接
void rule_wall_complete_connect(RuleID rule_id);

// 取消规则连接
void rule_wall_cancel_connect(void);

// 改写规则（连接两条规则后生成新规则）
void rule_wall_rewrite_rules(RuleID rule_a, RuleID rule_b);

// ==================== 进入/离开 ====================

// 进入规则墙
void rule_wall_enter(void);

// 离开规则墙
void rule_wall_exit(void);

// ==================== 渲染 ====================

// 渲染规则水印（在连线界面背景）
void rule_wall_render_watermarks(float global_alpha);

// 渲染规则墙空间
void rule_wall_render_space(void);

// 渲染规则节点（在规则墙内）
void rule_wall_render_rules(void);

// 渲染连接中的线
void rule_wall_render_connecting_line(void);

// ==================== 查询 ====================

// 获取规则文本
const char* rule_wall_get_text(RuleID id);

// 检查规则是否已发现
bool rule_wall_is_discovered(RuleID id);

// 获取已发现的规则数量
int rule_wall_get_discovered_count(void);

// ==================== 草纸花反应 ====================

const char* rule_wall_get_grassflower_comment(int event_type);

#define RULE_EVENT_FIRST_DISCOVER   0
#define RULE_EVENT_FIRST_CONNECT    1
#define RULE_EVENT_FIRST_REWRITE    2
#define RULE_EVENT_RULES_CHANGED    3

#endif // RULE_WALL_H
