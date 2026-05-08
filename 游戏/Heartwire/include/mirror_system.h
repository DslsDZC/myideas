/**
 * 镜子系统
 * 镜子作为主动工具：照出隐藏、复制连线、翻转方向、跨世界中继
 */

#ifndef MIRROR_SYSTEM_H
#define MIRROR_SYSTEM_H

#include "engine.h"

// ==================== 镜子状态 ====================
typedef struct {
    // 是否拥有完整镜子
    bool has_mirror;
    
    // 当前是否举起镜子
    bool is_raised;
    
    // 镜面位置和大小
    Vec2 mirror_position;
    Rect mirror_bounds;
    
    // 镜面内容
    enum {
        MIRROR_SELF,         // 反射玩家自己
        MIRROR_WORLD,        // 反射游戏世界
        MIRROR_HIDDEN_NODES, // 照出隐藏节点
        MIRROR_RECORDED_LINE // 显示记录的线
    } mirror_content;
    
    // 记录的连线
    struct {
        bool has_recorded;
        Vec2 start;
        Vec2 end;
        Color color;
        int from_world;      // 来源世界ID（-1表示当前世界）
    } recorded_line;
    
    // 发现的功能
    bool discovered_hidden;
    bool discovered_copy;
    bool discovered_flip;
    bool discovered_relay;
    
    // 动画
    float raise_progress;
    float reflection_phase;
    float scanline_offset;
    
    // 使用统计
    int times_used;
    int hidden_nodes_revealed;
    int lines_copied;
    int lines_flipped;
    
} MirrorSystem;

extern MirrorSystem* g_mirror;

// ==================== 初始化/清理 ====================
void mirror_system_init(void);
void mirror_system_cleanup(void);

// ==================== 更新 ====================
void mirror_system_update(float dt);

// ==================== 操作 ====================

// 举起镜子（Tab键/双指按住）
void mirror_raise(void);

// 收起镜子
void mirror_lower(void);

// 切换镜子状态
void mirror_toggle(void);

// 将镜面对准某区域（检测隐藏节点）
void mirror_point_at(Vec2 world_pos);

// 记录当前连线（复制功能）
void mirror_record_line(Vec2 start, Vec2 end, Color color, int world_id);

// 粘贴记录的连线
bool mirror_paste_line(Vec2* out_start, Vec2* out_end, Color* out_color);

// 翻转记录的连线方向
void mirror_flip_line(void);

// 使用镜子作为跨世界连接中继
void mirror_use_as_relay(int from_world, int from_node);

// ==================== 检测 ====================

// 检查镜面中是否有隐藏节点
bool mirror_has_hidden_nodes_in_view(void);

// 获取镜面中可见的隐藏节点列表
int mirror_get_visible_hidden_nodes(Vec2* out_positions, int max_count);

// ==================== 渲染 ====================

// 渲染举起状态下的镜子
void mirror_render_raised(void);

// 渲染镜面内容
void mirror_render_content(void);

// 渲染镜框
void mirror_render_frame(void);

// 渲染扫描线效果
void mirror_render_scanlines(void);

// ==================== 草纸花反应 ====================

const char* mirror_get_grassflower_comment(int event_type);

#define MIRROR_EVENT_FIRST_RAISE     0
#define MIRROR_EVENT_FIRST_HIDDEN    1
#define MIRROR_EVENT_FIRST_COPY      2
#define MIRROR_EVENT_FIRST_FLIP      3
#define MIRROR_EVENT_FREQUENT_USE    4
#define MIRROR_EVENT_LOOK_AT_SELF    5

// ==================== 参数 ====================

#define MIRROR_RAISE_TIME 0.3f
#define MIRROR_SCANLINE_SPEED 50.0f

#endif // MIRROR_SYSTEM_H
