/**
 * 多窗口视口系统头文件
 * 每个窗口都是观察同一世界的独立视口
 */

#ifndef VIEWPORT_H
#define VIEWPORT_H

#include "engine.h"
#include "world_3d.h"

// ==================== 视口定义 ====================
#define MAX_VIEWPORTS 8

typedef struct Viewport Viewport;

// 视口视角预设
typedef enum {
    VIEW_FRONT,     // 正面
    VIEW_BACK,      // 背面
    VIEW_LEFT,      // 左侧
    VIEW_RIGHT,     // 右侧
    VIEW_TOP,       // 顶视
    VIEW_BOTTOM,    // 底视
    VIEW_FREE       // 自由视角
} ViewPreset;

// 视口窗口状态
typedef enum {
    VIEWPORT_CLOSED,
    VIEWPORT_OPENING,
    VIEWPORT_ACTIVE,
    VIEWPORT_CLOSING
} ViewportState;

struct Viewport {
    int id;
    ViewportState state;
    
    // 窗口句柄（SDL）
    SDL_Window* window;
    SDL_Renderer* renderer;
    
    // 视角
    ViewPreset preset;
    DetachMode detach;
    
    // 窗口位置和大小（屏幕坐标）
    Rect bounds;
    
    // 是否是主窗口
    bool is_main;
    
    // 渲染目标
    SDL_Texture* render_target;
    
    // 输入状态（每个窗口独立）
    Vec2 mouse_pos;
    bool mouse_down;
    bool mouse_in_window;
    
    // 脱离模式
    bool in_detach_mode;
    
    // 跨窗口连线状态
    CrossWindowLine cross_line;
    
};

// ==================== 视口管理器 ====================
typedef struct {
    Viewport viewports[MAX_VIEWPORTS];
    int viewport_count;
    int main_viewport_id;
    
    // 世界引用
    World3D* world;
    
    // 窗口间通信
    bool needs_sync;
    
    // 桌面连接层
    bool desktop_layer_active;
    Vec2 desktop_connections[MAX_CONNECTIONS * 2];
    int desktop_connection_count;
    
    // 跨窗口连线
    struct {
        bool active;
        int from_viewport;
        int from_node;
        Vec2 current_pos;
    } cross_line;
    
} ViewportManager;

extern ViewportManager* g_viewports;

// ==================== 视口操作 ====================
void viewport_manager_init(World3D* world);
void viewport_manager_shutdown(void);
void viewport_manager_update(float dt);

// 创建/销毁视口
Viewport* viewport_create(ViewPreset preset);
void viewport_destroy(Viewport* vp);
Viewport* viewport_get(int id);
Viewport* viewport_get_main(void);

// 窗口操作
void viewport_set_preset(Viewport* vp, ViewPreset preset);
void viewport_enter_detach(Viewport* vp);
void viewport_exit_detach(Viewport* vp);

// 渲染
void viewport_render(Viewport* vp);
void viewport_render_all(void);
void viewport_render_desktop_layer(void);

// ==================== 跨窗口连线 ====================

// 检查鼠标是否在窗口边缘
bool viewport_is_at_edge(Viewport* vp, Vec2 pos, int* edge_side);

// 获取窗口在桌面上的位置
Rect viewport_get_desktop_rect(Viewport* vp);

// 计算跨窗口连线的桌面路径
void viewport_calculate_cross_line(Viewport* from, int from_edge,
    Viewport* to, int to_edge,
    Vec2* out_points, int* out_count);

// ==================== 外部节点（桌面上的节点）====================

// 检查是否满足"全视者"条件
// 四个窗口分别看向四个方向
bool check_all_seer_condition(void);

// 在桌面中心创建外部节点
void create_external_node_at_desktop_center(void);

// ==================== 快捷键 ====================

// Ctrl+N - 新建视口
void viewport_shortcut_new(void);

// Ctrl+Shift+N - 新建视口并排列
void viewport_shortcut_new_arranged(void);

// Ctrl+W - 关闭当前视口（非主窗口）
void viewport_shortcut_close_current(void);

// ==================== 预设视角布局 ====================

typedef struct {
    const char* name;
    ViewPreset presets[4];
    Rect bounds[4];
} LayoutPreset;

extern LayoutPreset LAYOUT_PRESETS[];

void viewport_apply_layout(int layout_index);

#endif // VIEWPORT_H
