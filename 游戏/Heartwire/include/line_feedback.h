/**
 * 连线质感反馈系统
 * 定义连线的触感、音效、视觉层次反馈
 */

#ifndef LINE_FEEDBACK_H
#define LINE_FEEDBACK_H

#include "engine.h"

// ==================== 连线失败类型 ====================
typedef enum {
    FAIL_NONE,
    FAIL_LIGHT_CROSS,      // 轻微交叉
    FAIL_CLEAR_CROSS,      // 明确交叉
    FAIL_TOO_FAST,         // 拉扯太急
    FAIL_HESITATE,         // 犹豫太久
    FAIL_CANCEL            // 主动放弃
} LineFailType;

// ==================== 连线成功类型 ====================
typedef enum {
    SUCCESS_NORMAL,        // 普通节点连接
    SUCCESS_COMPLETE_LOOP, // 完成整个回路
    SUCCESS_TO_SCREEN_OUT, // 首次连到屏幕外
    SUCCESS_CROSS_WORLD    // 首次跨世界连接
} LineSuccessType;

// ==================== 连线状态 ====================
typedef struct {
    // 当前状态
    bool is_drawing;
    float draw_time;
    float draw_speed;
    float last_speed;
    float hesitation_time;
    
    // 交叉检测
    int cross_count;
    float cross_intensity;
    
    // 阻力区域
    bool in_resistance_zone;
    float resistance_strength;
    
    // 边缘探测
    bool at_edge;
    float edge_timer;
    
    // 视觉效果
    float glow_phase;
    float tremor_amount;
    float crack_phase;
    Color line_color;
    float line_alpha;
    
    // 反馈状态
    bool feedback_triggered;
    LineFailType last_fail;
    LineSuccessType last_success;
    
} LineFeedback;

// 全局连线反馈
extern LineFeedback* g_line_feedback;

// ==================== 初始化/清理 ====================
void line_feedback_init(void);
void line_feedback_cleanup(void);

// ==================== 更新 ====================
void line_feedback_update(float dt);

// ==================== 事件触发 ====================

// 开始划线
void line_feedback_start(Vec2 start_pos);

// 划线中
void line_feedback_update_drawing(Vec2 current_pos, Vec2 last_pos, float dt);

// 停止划线
void line_feedback_stop(void);

// 检测到交叉
void line_feedback_on_cross(Vec2 cross_point, float intensity);

// 进入阻力区域
void line_feedback_enter_resistance(float strength);

// 离开阻力区域
void line_feedback_exit_resistance(void);

// 到达屏幕边缘
void line_feedback_at_edge(int edge_side);

// 离开边缘
void line_feedback_leave_edge(void);

// 连接成功
void line_feedback_on_success(LineSuccessType type, int node_a, int node_b);

// 连接失败
void line_feedback_on_fail(LineFailType type);

// ==================== 草纸花反应 ====================

// 获取草纸花对失败的评论
const char* line_feedback_get_grassflower_fail_comment(LineFailType type);

// 获取草纸花对成功的评论
const char* line_feedback_get_grassflower_success_comment(LineSuccessType type);

// ==================== 渲染 ====================

// 渲染连线（带所有视觉反馈）
void line_feedback_render_line(Vec2 start, Vec2 end, Color base_color);

// 渲染节点（带连接状态）
void line_feedback_render_node(Vec2 pos, float radius, Color base_color, bool connected);

// 渲染水印规则（背景半透明文字）
void line_feedback_render_rule_watermark(int rule_index, float alpha);

// 渲染失败效果
void line_feedback_render_fail_effect(void);

// 渲染成功效果
void line_feedback_render_success_effect(void);

// ==================== 参数 ====================

#define LINE_BASE_SPEED 300.0f
#define LINE_TOO_FAST_THRESHOLD 500.0f
#define LINE_HESITATE_THRESHOLD 3.0f
#define EDGE_BREAK_THRESHOLD 2.0f
#define TREMOR_MAX 5.0f
#define CRACK_SPREAD_SPEED 100.0f

#endif // LINE_FEEDBACK_H
