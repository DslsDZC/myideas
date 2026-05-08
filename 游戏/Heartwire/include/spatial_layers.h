/**
 * 三层空间架构头文件
 * 第一层：玩家视角层
 * 第二层：模拟桌面层
 * 第三层：游戏世界层（每个窗口是独立平行世界）
 */

#ifndef SPATIAL_LAYERS_H
#define SPATIAL_LAYERS_H

#include "engine.h"
#include "world_3d.h"
#include "viewport.h"

// ==================== 空间层级定义 ====================
typedef enum {
    LAYER_PLAYER_VIEW,    // 第一层：玩家视角层
    LAYER_DESKTOP,        // 第二层：模拟桌面层
    LAYER_WORLD           // 第三层：游戏世界层（窗口内）
} SpatialLayer;

// ==================== 手机端显示模式 ====================
typedef enum {
    MOBILE_MODE_FULLSCREEN,    // 全屏单世界
    MOBILE_MODE_SPLITSCREEN,   // 分屏双视口（上下）
    MOBILE_MODE_DUAL_VIEW      // 双重视角（左右：固定+陀螺仪）
} MobileDisplayMode;

// ==================== 平台类型 ====================
typedef enum {
    PLATFORM_DESKTOP,    // 电脑端：真正的多窗口
    PLATFORM_MOBILE      // 手机端：模拟桌面+虚拟窗口
} PlatformType;

// ==================== 窗口色调印记 ====================
typedef enum {
    TINT_BLUE,      // 淡蓝
    TINT_ORANGE,    // 暖橙
    TINT_PURPLE,    // 淡紫
    TINT_TEAL,      // 青绿
    TINT_PINK,      // 粉红
    TINT_GOLD,      // 金色
    TINT_COUNT
} WorldTint;

// ==================== 平行世界窗口 ====================
#define MAX_WORLDS 16

typedef struct ParallelWorld ParallelWorld;

struct ParallelWorld {
    int id;
    bool active;
    
    // 独立的世界实例
    World3D* world;
    
    // 窗口属性（电脑端：真实窗口；手机端：虚拟窗口）
    SDL_Window* window;         // 电脑端：真实SDL窗口
    SDL_Renderer* renderer;     // 电脑端：独立渲染器
    Rect bounds;                // 桌面上的位置和大小
    Rect virtual_bounds;        // 手机端：模拟桌面内的虚拟位置
    
    // 最小化状态（手机端）
    bool minimized;
    bool maximized;
    
    // 世界色调印记
    WorldTint tint;
    char tint_name[16];
    Color tint_color;
    
    // 视角预设（初始创建时的视角）
    ViewPreset initial_preset;
    
    // 世界内的角色状态（独立）
    // 每个世界有自己的草纸花、图特等
    void* entities; // Entity数组
    
    // 玩家在这个世界的访客状态
    struct {
        Vec2 position;
        int hearts_connected;
        float total_time;
        bool completed;
    } visitor_state;
    
    // 连接状态
    int internal_connections;  // 世界内连接数
    int cross_world_connections; // 跨世界连接数
    
    // 手机端：该世界是否在分屏中显示
    bool in_split_view;
    int split_position;  // 0=上半屏/左半屏，1=下半屏/右半屏
    
};

// ==================== 跨世界连接 ====================
typedef struct {
    int id;
    
    // 连接的两个世界
    int world_a_id;
    int world_b_id;
    
    // 连接的两个节点（在各自世界中的ID）
    int node_a_id;
    int node_b_id;
    
    // 桌面上的连线痕迹位置
    Vec2 desktop_line_start;
    Vec2 desktop_line_end;
    
    // 状态
    bool active;
    bool visual_only; // 是否只是视觉痕迹
    
} CrossWorldConnection;

// ==================== 模拟桌面层 ====================
typedef struct {
    // 壁纸
    bool use_real_wallpaper;
    char wallpaper_path[256];
    SDL_Texture* wallpaper_texture;
    
    // 图标
    struct {
        ViewPreset preset;
        Vec2 position;
        bool hovered;
    } icons[6]; // 正面、左侧、右侧、背面、顶视、底视
    
    // 任务栏
    bool taskbar_visible;
    Rect taskbar_bounds;
    
    // 窗口列表
    ParallelWorld* worlds[MAX_WORLDS];
    int world_count;
    
    // 跨世界连线（桌面痕迹）
    CrossWorldConnection cross_connections[MAX_CONNECTIONS];
    int cross_connection_count;
    
    // 桌面连线模式
    bool in_cross_world_mode;
    int drag_from_world;
    int drag_from_node;
    Vec2 drag_current_pos;
    
} DesktopLayer;

// ==================== 玩家视角层 ====================
typedef struct {
    // 视角参数
    Vec3 camera_pos;
    Vec3 camera_target;
    float rotation_y;      // 绕Y轴旋转
    float distance;        // 到桌面中心的距离
    
    // 全景地图
    bool panorama_visible;
    float panorama_scale;
    
    // 每个世界在全景地图上的区块位置
    struct {
        int world_id;
        Vec3 position;    // 在全景地图上的位置
        float scale;
    } panorama_regions[MAX_WORLDS];
    
    // 全景地图上的跨世界连线
    int panorama_connections[MAX_CONNECTIONS * 2];
    int panorama_connection_count;
    
} PlayerViewLayer;

// ==================== 过渡效果 ====================
typedef struct {
    // 视觉效果
    float screen_scale;         // 画面收缩比例 (1.0=正常, 0.0=完全收缩)
    float fade_alpha;           // 淡入淡出透明度
    float vignette_intensity;   // 暗角强度
    
    // 声学效果
    float sound_volume;         // 音量 (1.0=正常, 0.0=静音)
    float sound_pitch;          // 音高偏移 (1.0=正常, <1.0=低沉拉远)
    float sound_reverb;         // 混响强度 (模拟空间感)
    float sound_lowpass;        // 低通滤波 (0=全通, 1=只留低频)
    
    // 方向性（三→二 vs 二→一 不同）
    bool is_ascending;          // true=向上层(收缩), false=向下层(展开)
    
} TransitionEffect;

// ==================== 三层空间管理器 ====================
typedef struct {
    // 平台检测
    PlatformType platform;
    bool is_mobile;
    
    // 手机端显示模式
    MobileDisplayMode mobile_mode;
    bool mobile_gyroscope_enabled;  // 陀螺仪是否启用
    
    // 当前层级
    SpatialLayer current_layer;
    
    // 第一层
    PlayerViewLayer player_view;
    
    // 第二层
    DesktopLayer desktop;
    
    // 第三层：当前聚焦的世界（如果有）
    int focused_world_id;
    
    // 手机端：分屏显示的两个世界ID
    int split_world_ids[2];
    
    // 层级切换动画
    bool transitioning;
    float transition_progress;
    SpatialLayer transition_from;
    SpatialLayer transition_to;
    
    // 过渡效果
    TransitionEffect transition_effect;
    
    // 快捷键状态
    bool ctrl_held;
    bool alt_held;
    
    // 手机端触摸状态
    int touch_count;
    float three_finger_timer;
    float three_finger_swipe_y;  // 三指上滑/下滑检测
    
    // 键盘检测（手机端也可能有键盘）
    bool has_keyboard;
    
} SpatialManager;

extern SpatialManager* g_spatial;

// ==================== 管理器操作 ====================
void spatial_manager_init(void);
void spatial_manager_shutdown(void);
void spatial_manager_update(float dt);

// 层级切换
void spatial_enter_player_view(void);  // 进入第一层
void spatial_enter_desktop(void);       // 进入第二层
void spatial_focus_world(int world_id); // 聚焦某个世界

// ==================== 平行世界操作 ====================

// 创建新世界（在模拟桌面上创建窗口）
ParallelWorld* spatial_create_world(ViewPreset preset);

// 销毁世界
void spatial_destroy_world(int world_id);

// 获取世界
ParallelWorld* spatial_get_world(int world_id);

// 世界渲染
void spatial_render_world(ParallelWorld* world);

// ==================== 跨世界连接 ====================

// 开始跨世界连线
void spatial_start_cross_world_line(int world_id, int node_id);

// 更新跨世界连线
void spatial_update_cross_world_line(Vec2 pos);

// 完成跨世界连线
void spatial_complete_cross_world_line(int world_id, int node_id);

// 取消跨世界连线
void spatial_cancel_cross_world_line(void);

// 更新桌面连线痕迹
void spatial_update_desktop_lines(void);

// ==================== 全景地图 ====================

// 在全景地图上创建跨世界连接
void spatial_panorama_connect(int world_a, int node_a, int world_b, int node_b);

// 渲染全景地图
void spatial_render_panorama(void);

// ==================== 层级渲染 ====================

void spatial_render_player_view(void);
void spatial_render_desktop(void);
void spatial_render_current_layer(void);

// ==================== 快捷键 ====================

// Ctrl+Alt+D：进入模拟桌面
void spatial_shortcut_enter_desktop(void);

// Ctrl+Alt+H：返回玩家视角
void spatial_shortcut_enter_player_view(void);

// Ctrl+N：新建世界
void spatial_shortcut_new_world(void);

// Ctrl+W：关闭当前世界
void spatial_shortcut_close_world(void);

// ==================== 辅助函数 ====================

// 获取色调颜色
Color spatial_get_tint_color(WorldTint tint);

// 检查是否满足"世界网络"条件
bool spatial_check_world_network_condition(void);

// ==================== 手机端专用函数 ====================

// 设置手机端显示模式
void mobile_set_display_mode(MobileDisplayMode mode);

// 切换分屏中的世界
void mobile_switch_split_world(int position, int world_id);

// 处理手机端触摸手势
void mobile_handle_gesture(int gesture, Vec2 pos);

// 手机端渲染（分屏或双重视角）
void mobile_render(void);

// 分屏模式渲染
void mobile_render_splitscreen(void);

// 双重视角模式渲染
void mobile_render_dual_view(void);

// 切换到下一个世界（全屏模式循环）
void mobile_cycle_world(void);

// 最小化/恢复窗口（模拟桌面内）
void mobile_minimize_world(int world_id);
void mobile_restore_world(int world_id);

// 在模拟桌面内拖动虚拟窗口
void mobile_drag_virtual_window(int world_id, Vec2 delta);

// 手机端手势定义
#define GESTURE_TAP         0
#define GESTURE_DOUBLE_TAP  1
#define GESTURE_LONG_PRESS  2
#define GESTURE_SWIPE_UP    3
#define GESTURE_SWIPE_DOWN  4
#define GESTURE_SWIPE_LEFT  5
#define GESTURE_SWIPE_RIGHT 6
#define GESTURE_PINCH       7
#define GESTURE_THREE_FINGER 8

#endif // SPATIAL_LAYERS_H
