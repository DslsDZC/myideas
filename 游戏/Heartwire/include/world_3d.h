/**
 * 3D世界架构头文件
 * 体素空间、坐标系统、3D渲染
 */

#ifndef WORLD_3D_H
#define WORLD_3D_H

#include "engine.h"
#include <math.h>

// ==================== 3D数学类型 ====================
typedef struct { float x, y, z; } Vec3;

Vec3 vec3_add(Vec3 a, Vec3 b);
Vec3 vec3_sub(Vec3 a, Vec3 b);
Vec3 vec3_scale(Vec3 v, float s);
float vec3_length(Vec3 v);
float vec3_distance(Vec3 a, Vec3 b);
Vec3 vec3_normalize(Vec3 v);
Vec3 vec3_cross(Vec3 a, Vec3 b);
float vec3_dot(Vec3 a, Vec3 b);

// ==================== 4x4矩阵 ====================
typedef struct {
    float m[16]; // 列主序
} Mat4;

Mat4 mat4_identity(void);
Mat4 mat4_multiply(Mat4 a, Mat4 b);
Mat4 mat4_translate(Vec3 t);
Mat4 mat4_rotate_x(float angle);
Mat4 mat4_rotate_y(float angle);
Mat4 mat4_rotate_z(float angle);
Mat4 mat4_scale(Vec3 s);
Mat4 mat4_perspective(float fov, float aspect, float near, float far);
Mat4 mat4_look_at(Vec3 eye, Vec3 target, Vec3 up);
Vec3 mat4_transform_vec3(Mat4 m, Vec3 v);

// ==================== 体素定义 ====================
typedef struct {
    Vec3 position;
    Color color;
    int size;         // 体素边长（像素）
    bool visible;
    bool interactive;
    char label[32];
    void* entity;     // 关联的实体
} Voxel;

// ==================== 3D节点 ====================
typedef struct {
    int id;
    Vec3 position;    // 世界空间位置
    float radius;
    Color color;
    NodeType type;
    char label[64];
    bool connected;
    bool visible;
    bool hidden_from_front; // 仅在背面/侧面可见
    int visible_from;  // 位掩码：哪些角度可见
} Node3D;

#define VISIBLE_FRONT   0x01
#define VISIBLE_BACK    0x02
#define VISIBLE_LEFT    0x04
#define VISIBLE_RIGHT   0x08
#define VISIBLE_TOP     0x10
#define VISIBLE_BOTTOM  0x20
#define VISIBLE_ALL     0x3F

// ==================== 3D连接线 ====================
typedef struct {
    int id;
    int node_a;
    int node_b;
    Vec3 start_pos;
    Vec3 end_pos;
    Color color;
    bool cross_window; // 是否跨窗口
    int window_a;      // 起始窗口ID
    int window_b;      // 目标窗口ID
} Connection3D;

// ==================== 世界空间 ====================
typedef struct {
    // 体素网格
    Voxel* voxels;
    int voxel_count;
    int voxel_capacity;
    
    // 3D节点
    Node3D* nodes[MAX_NODES];
    int node_count;
    
    // 3D连接
    Connection3D connections[MAX_CONNECTIONS];
    int connection_count;
    
    // 世界边界
    Vec3 min_bound;
    Vec3 max_bound;
    
    // 世界中心（旋转中心）
    Vec3 center;
    
    // 背景环境
    enum {
        BG_DESKTOP,    // 桌面壁纸
        BG_CAMERA,     // 摄像头
        BG_GRID        // 默认网格
    } background_type;
    
    // 同步状态
    bool dirty;       // 是否需要同步到所有窗口
    
} World3D;

// 全局世界实例
extern World3D* g_world;

// ==================== 世界操作 ====================
World3D* world3d_create(void);
void world3d_destroy(World3D* world);
void world3d_clear(World3D* world);

// 体素操作
Voxel* world3d_add_voxel(World3D* world, Vec3 pos, Color color, int size);
void world3d_remove_voxel(World3D* world, int index);

// 节点操作
Node3D* world3d_add_node(World3D* world, Vec3 pos, NodeType type);
Node3D* world3d_get_node(World3D* world, int id);
Node3D* world3d_get_node_at_3d(World3D* world, Vec3 pos, float radius);

// 连接操作
Connection3D* world3d_connect_nodes(World3D* world, int node_a, int node_b);
bool world3d_nodes_connected(World3D* world, int node_a, int node_b);

// 同步
void world3d_sync(World3D* world);

// ==================== 脱离模式 ====================
typedef enum {
    DETACH_NONE,
    DETACH_ENTERING,
    DETACH_ACTIVE,
    DETACH_EXITING
} DetachState;

typedef struct {
    DetachState state;
    
    // 相机参数
    Vec3 camera_pos;
    Vec3 camera_target;
    Vec3 camera_up;
    
    // 旋转（欧拉角）
    float rotation_x;  // 俯仰
    float rotation_y;  // 偏航
    float rotation_z;  // 滚转
    
    // 距离
    float distance;
    float min_distance;
    float max_distance;
    
    // 投影
    Mat4 projection;
    Mat4 view;
    
    // 触发方式
    enum {
        TRIGGER_KEYBOARD,
        TRIGGER_DRAG,
        TRIGGER_TOUCH
    } trigger_method;
    
    // 动画
    float transition_progress;
    Vec3 start_pos;
    Vec3 target_pos;
    
    // 手机陀螺仪
    bool use_gyroscope;
    float gyro_offset_x;
    float gyro_offset_y;
    float gyro_offset_z;
    
} DetachMode;

// 脱离模式操作
void detach_init(DetachMode* detach);
void detach_enter(DetachMode* detach, int trigger_method);
void detach_exit(DetachMode* detach);
void detach_update(DetachMode* detach, float dt);
void detach_rotate(DetachMode* detach, float dx, float dy);
void detach_zoom(DetachMode* detach, float delta);
void detach_pan(DetachMode* detach, float dx, float dy);

// 渲染
void render_world_3d(World3D* world, DetachMode* detach, Rect viewport);

// ==================== 跨窗口连线状态 ====================
typedef struct {
    bool active;
    int from_node;
    int from_window;
    Vec3 start_world_pos;
    Vec2 start_screen_pos;
    Vec2 edge_pos;       // 窗口边缘位置
    int edge_side;       // 0=左, 1=右, 2=上, 3=下
    bool in_other_window;
    int target_window;
    
} CrossWindowLine;

void cross_window_line_start(int node_id, int window_id, Vec3 world_pos);
void cross_window_line_update(Vec2 mouse_pos);
void cross_window_line_complete(int node_id, int window_id);
void cross_window_line_cancel(void);

// ==================== 外部节点（桌面上的节点）====================
typedef struct {
    int id;
    Vec2 desktop_pos;    // 桌面坐标系
    Color color;
    bool visible;
    char label[64];
    
    // 触发条件：需要同时打开的窗口数
    int required_windows;
    // 触发条件：需要覆盖的视角
    int required_views;
    
} ExternalNode;

// 检查是否满足外部节点出现条件
bool external_node_check_visible(ExternalNode* node);

#endif // WORLD_3D_H
