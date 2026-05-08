/**
 * 3D世界系统实现
 * 体素空间、坐标系统、脱离模式
 */

#include "world_3d.h"
#include "viewport.h"
#include <stdlib.h>
#include <string.h>
#include <math.h>

// 全局世界实例
World3D* g_world = NULL;
ViewportManager* g_viewports = NULL;

// ==================== 3D数学函数 ====================
Vec3 vec3_add(Vec3 a, Vec3 b) { return (Vec3){a.x + b.x, a.y + b.y, a.z + b.z}; }
Vec3 vec3_sub(Vec3 a, Vec3 b) { return (Vec3){a.x - b.x, a.y - b.y, a.z - b.z}; }
Vec3 vec3_scale(Vec3 v, float s) { return (Vec3){v.x * s, v.y * s, v.z * s}; }
float vec3_length(Vec3 v) { return sqrtf(v.x*v.x + v.y*v.y + v.z*v.z); }
float vec3_distance(Vec3 a, Vec3 b) { return vec3_length(vec3_sub(a, b)); }

Vec3 vec3_normalize(Vec3 v) {
    float len = vec3_length(v);
    return len > 0 ? vec3_scale(v, 1.0f / len) : (Vec3){0, 0, 0};
}

Vec3 vec3_cross(Vec3 a, Vec3 b) {
    return (Vec3){
        a.y * b.z - a.z * b.y,
        a.z * b.x - a.x * b.z,
        a.x * b.y - a.y * b.x
    };
}

float vec3_dot(Vec3 a, Vec3 b) {
    return a.x * b.x + a.y * b.y + a.z * b.z;
}

// ==================== 矩阵函数 ====================
Mat4 mat4_identity(void) {
    Mat4 m = {0};
    m.m[0] = m.m[5] = m.m[10] = m.m[15] = 1.0f;
    return m;
}

Mat4 mat4_multiply(Mat4 a, Mat4 b) {
    Mat4 result = {0};
    for (int col = 0; col < 4; col++) {
        for (int row = 0; row < 4; row++) {
            for (int k = 0; k < 4; k++) {
                result.m[col * 4 + row] += a.m[k * 4 + row] * b.m[col * 4 + k];
            }
        }
    }
    return result;
}

Mat4 mat4_translate(Vec3 t) {
    Mat4 m = mat4_identity();
    m.m[12] = t.x;
    m.m[13] = t.y;
    m.m[14] = t.z;
    return m;
}

Mat4 mat4_rotate_x(float angle) {
    Mat4 m = mat4_identity();
    float c = cosf(angle), s = sinf(angle);
    m.m[5] = c; m.m[6] = s;
    m.m[9] = -s; m.m[10] = c;
    return m;
}

Mat4 mat4_rotate_y(float angle) {
    Mat4 m = mat4_identity();
    float c = cosf(angle), s = sinf(angle);
    m.m[0] = c; m.m[2] = -s;
    m.m[8] = s; m.m[10] = c;
    return m;
}

Mat4 mat4_rotate_z(float angle) {
    Mat4 m = mat4_identity();
    float c = cosf(angle), s = sinf(angle);
    m.m[0] = c; m.m[1] = s;
    m.m[4] = -s; m.m[5] = c;
    return m;
}

Mat4 mat4_scale(Vec3 s) {
    Mat4 m = mat4_identity();
    m.m[0] = s.x;
    m.m[5] = s.y;
    m.m[10] = s.z;
    return m;
}

Mat4 mat4_perspective(float fov, float aspect, float near, float far) {
    Mat4 m = {0};
    float f = 1.0f / tanf(fov / 2.0f);
    m.m[0] = f / aspect;
    m.m[5] = f;
    m.m[10] = (far + near) / (near - far);
    m.m[11] = -1.0f;
    m.m[14] = (2.0f * far * near) / (near - far);
    return m;
}

Mat4 mat4_look_at(Vec3 eye, Vec3 target, Vec3 up) {
    Vec3 f = vec3_normalize(vec3_sub(target, eye));
    Vec3 r = vec3_normalize(vec3_cross(f, up));
    Vec3 u = vec3_cross(r, f);
    
    Mat4 m = mat4_identity();
    m.m[0] = r.x; m.m[4] = r.y; m.m[8] = r.z;
    m.m[1] = u.x; m.m[5] = u.y; m.m[9] = u.z;
    m.m[2] = -f.x; m.m[6] = -f.y; m.m[10] = -f.z;
    m.m[12] = -vec3_dot(r, eye);
    m.m[13] = -vec3_dot(u, eye);
    m.m[14] = vec3_dot(f, eye);
    return m;
}

Vec3 mat4_transform_vec3(Mat4 m, Vec3 v) {
    float w = m.m[3] * v.x + m.m[7] * v.y + m.m[11] * v.z + m.m[15];
    return (Vec3){
        (m.m[0] * v.x + m.m[4] * v.y + m.m[8] * v.z + m.m[12]) / w,
        (m.m[1] * v.x + m.m[5] * v.y + m.m[9] * v.z + m.m[13]) / w,
        (m.m[2] * v.x + m.m[6] * v.y + m.m[10] * v.z + m.m[14]) / w
    };
}

// ==================== 世界操作 ====================
World3D* world3d_create(void) {
    World3D* world = (World3D*)calloc(1, sizeof(World3D));
    
    // 初始化体素容量
    world->voxel_capacity = 10000;
    world->voxels = (Voxel*)calloc(world->voxel_capacity, sizeof(Voxel));
    world->voxel_count = 0;
    
    // 世界边界
    world->min_bound = (Vec3){-500, -500, -100};
    world->max_bound = (Vec3){500, 500, 100};
    world->center = (Vec3){0, 0, 0};
    
    // 默认背景
    world->background_type = BG_GRID;
    
    g_world = world;
    return world;
}

void world3d_destroy(World3D* world) {
    if (world) {
        free(world->voxels);
        for (int i = 0; i < world->node_count; i++) {
            free(world->nodes[i]);
        }
        free(world);
    }
    g_world = NULL;
}

void world3d_clear(World3D* world) {
    world->voxel_count = 0;
    world->node_count = 0;
    world->connection_count = 0;
}

// ==================== 体素操作 ====================
Voxel* world3d_add_voxel(World3D* world, Vec3 pos, Color color, int size) {
    if (world->voxel_count >= world->voxel_capacity) return NULL;
    
    Voxel* v = &world->voxels[world->voxel_count++];
    v->position = pos;
    v->color = color;
    v->size = size;
    v->visible = true;
    v->interactive = false;
    v->label[0] = '\0';
    v->entity = NULL;
    
    world->dirty = true;
    return v;
}

void world3d_remove_voxel(World3D* world, int index) {
    if (index < 0 || index >= world->voxel_count) return;
    
    // 移动最后一个到此位置
    world->voxels[index] = world->voxels[--world->voxel_count];
    world->dirty = true;
}

// ==================== 节点操作 ====================
Node3D* world3d_add_node(World3D* world, Vec3 pos, NodeType type) {
    if (world->node_count >= MAX_NODES) return NULL;
    
    Node3D* node = (Node3D*)calloc(1, sizeof(Node3D));
    node->id = world->node_count;
    node->position = pos;
    node->radius = 10.0f;
    node->type = type;
    node->visible = true;
    node->connected = false;
    node->hidden_from_front = false;
    node->visible_from = VISIBLE_ALL;
    
    switch (type) {
        case NODE_HEART: node->color = COLOR_HEART; break;
        case NODE_HIDDEN: 
            node->color = COLOR_TEXT_DIM;
            node->visible_from = VISIBLE_BACK | VISIBLE_LEFT | VISIBLE_RIGHT;
            break;
        default: node->color = COLOR_NODE; break;
    }
    
    world->nodes[world->node_count++] = node;
    world->dirty = true;
    return node;
}

Node3D* world3d_get_node(World3D* world, int id) {
    if (id < 0 || id >= world->node_count) return NULL;
    return world->nodes[id];
}

Node3D* world3d_get_node_at_3d(World3D* world, Vec3 pos, float radius) {
    for (int i = 0; i < world->node_count; i++) {
        Node3D* n = world->nodes[i];
        if (n && n->visible && vec3_distance(pos, n->position) < n->radius + radius) {
            return n;
        }
    }
    return NULL;
}

// ==================== 连接操作 ====================
Connection3D* world3d_connect_nodes(World3D* world, int node_a, int node_b) {
    if (node_a < 0 || node_b < 0) return NULL;
    if (world3d_nodes_connected(world, node_a, node_b)) return NULL;
    if (world->connection_count >= MAX_CONNECTIONS) return NULL;
    
    Node3D* a = world3d_get_node(world, node_a);
    Node3D* b = world3d_get_node(world, node_b);
    if (!a || !b) return NULL;
    
    Connection3D* c = &world->connections[world->connection_count++];
    c->id = world->connection_count - 1;
    c->node_a = node_a;
    c->node_b = node_b;
    c->start_pos = a->position;
    c->end_pos = b->position;
    c->color = COLOR_LINE;
    c->cross_window = false;
    c->window_a = 0;
    c->window_b = 0;
    
    a->connected = true;
    b->connected = true;
    
    world->dirty = true;
    return c;
}

bool world3d_nodes_connected(World3D* world, int node_a, int node_b) {
    for (int i = 0; i < world->connection_count; i++) {
        Connection3D* c = &world->connections[i];
        if ((c->node_a == node_a && c->node_b == node_b) ||
            (c->node_a == node_b && c->node_b == node_a)) {
            return true;
        }
    }
    return false;
}

// ==================== 同步 ====================
void world3d_sync(World3D* world) {
    world->dirty = false;
    // 通知所有视口更新
    if (g_viewports) {
        g_viewports->needs_sync = true;
    }
}

// ==================== 脱离模式 ====================
void detach_init(DetachMode* detach) {
    detach->state = DETACH_NONE;
    detach->camera_pos = (Vec3){0, 0, 500};
    detach->camera_target = (Vec3){0, 0, 0};
    detach->camera_up = (Vec3){0, 1, 0};
    
    detach->rotation_x = 0;
    detach->rotation_y = 0;
    detach->rotation_z = 0;
    
    detach->distance = 500.0f;
    detach->min_distance = 200.0f;
    detach->max_distance = 1000.0f;
    
    detach->trigger_method = TRIGGER_KEYBOARD;
    detach->transition_progress = 0;
    detach->use_gyroscope = false;
}

void detach_enter(DetachMode* detach, int trigger_method) {
    if (detach->state != DETACH_NONE) return;
    
    detach->state = DETACH_ENTERING;
    detach->trigger_method = trigger_method;
    detach->transition_progress = 0;
    detach->start_pos = detach->camera_pos;
    
    // 记录开始位置用于动画
    engine_record_memory(MEM_DIALOG, -1, -1, "detach_enter");
}

void detach_exit(DetachMode* detach) {
    if (detach->state != DETACH_ACTIVE) return;
    
    detach->state = DETACH_EXITING;
    detach->transition_progress = 0;
    detach->start_pos = detach->camera_pos;
    detach->target_pos = (Vec3){0, 0, 500}; // 回到正面
}

void detach_update(DetachMode* detach, float dt) {
    switch (detach->state) {
        case DETACH_ENTERING:
            detach->transition_progress += dt * 2.0f;
            if (detach->transition_progress >= 1.0f) {
                detach->state = DETACH_ACTIVE;
                detach->transition_progress = 1.0f;
            }
            break;
            
        case DETACH_EXITING:
            detach->transition_progress += dt * 2.0f;
            // 相机回到正面
            detach->rotation_x *= (1.0f - detach->transition_progress);
            detach->rotation_y *= (1.0f - detach->transition_progress);
            
            if (detach->transition_progress >= 1.0f) {
                detach->state = DETACH_NONE;
                detach->rotation_x = 0;
                detach->rotation_y = 0;
                detach->rotation_z = 0;
            }
            break;
            
        case DETACH_ACTIVE:
            // 更新相机位置
            {
                float rx = detach->rotation_x;
                float ry = detach->rotation_y;
                float d = detach->distance;
                
                detach->camera_pos = (Vec3){
                    d * sinf(ry) * cosf(rx),
                    d * sinf(rx),
                    d * cosf(ry) * cosf(rx)
                };
                
                detach->view = mat4_look_at(
                    detach->camera_pos,
                    detach->camera_target,
                    detach->camera_up
                );
            }
            break;
            
        default:
            break;
    }
}

void detach_rotate(DetachMode* detach, float dx, float dy) {
    if (detach->state != DETACH_ACTIVE) return;
    
    detach->rotation_y += dx * 0.01f; // 水平拖动 -> Y轴旋转
    detach->rotation_x += dy * 0.01f; // 垂直拖动 -> X轴旋转
    
    // 限制俯仰角
    detach->rotation_x = fmaxf(-1.5f, fminf(1.5f, detach->rotation_x));
}

void detach_zoom(DetachMode* detach, float delta) {
    if (detach->state != DETACH_ACTIVE) return;
    
    detach->distance += delta * 50.0f;
    detach->distance = fmaxf(detach->min_distance, 
        fminf(detach->max_distance, detach->distance));
}

void detach_pan(DetachMode* detach, float dx, float dy) {
    if (detach->state != DETACH_ACTIVE) return;
    
    detach->camera_target.x -= dx * 0.5f;
    detach->camera_target.y += dy * 0.5f;
}

// ==================== 3D渲染 ====================
void render_world_3d(World3D* world, DetachMode* detach, Rect viewport) {
    if (!world || !detach) return;
    
    // 计算投影矩阵
    float aspect = (float)viewport.w / viewport.h;
    Mat4 proj = mat4_perspective(1.0f, aspect, 1.0f, 2000.0f);
    
    // 计算视图矩阵
    Mat4 view = detach->view;
    if (detach->state == DETACH_NONE) {
        // 正面视角
        view = mat4_look_at(
            (Vec3){0, 0, 500},
            (Vec3){0, 0, 0},
            (Vec3){0, 1, 0}
        );
    }
    
    // 渲染背景
    switch (world->background_type) {
        case BG_DESKTOP:
            // 半透明 - 显示桌面
            // TODO: 捕获桌面
            break;
        case BG_CAMERA:
            // 摄像头画面（像素化）
            // TODO: 摄像头输入
            break;
        case BG_GRID:
        default:
            // 网格背景
            {
                Color grid_c = {30, 30, 40, 100};
                for (int i = -10; i <= 10; i++) {
                    Vec3 start = {i * 50.0f, -500, 0};
                    Vec3 end = {i * 50.0f, 500, 0};
                    // 投影到屏幕
                    // TODO: 3D到2D投影渲染
                }
            }
            break;
    }
    
    // 渲染体素
    for (int i = 0; i < world->voxel_count; i++) {
        Voxel* v = &world->voxels[i];
        if (!v->visible) continue;
        
        // 投影体素位置
        Vec3 projected = mat4_transform_vec3(
            mat4_multiply(proj, view), v->position);
        
        // 转换到屏幕坐标
        Vec2 screen = {
            (projected.x + 1.0f) * 0.5f * viewport.w + viewport.x,
            (1.0f - projected.y) * 0.5f * viewport.h + viewport.y
        };
        
        // 深度测试 - 使用Z值调整大小
        float depth_scale = 1.0f - (projected.z + 1.0f) * 0.3f;
        int render_size = (int)(v->size * depth_scale);
        
        render_pixel_rect((Rect){
            screen.x - render_size/2,
            screen.y - render_size/2,
            render_size, render_size
        }, v->color, true);
    }
    
    // 渲染3D节点
    for (int i = 0; i < world->node_count; i++) {
        Node3D* n = world->nodes[i];
        if (!n->visible) continue;
        
        // 检查当前视角是否可见
        // TODO: 根据detach->rotation判断当前面
        
        Vec3 projected = mat4_transform_vec3(
            mat4_multiply(proj, view), n->position);
        
        Vec2 screen = {
            (projected.x + 1.0f) * 0.5f * viewport.w + viewport.x,
            (1.0f - projected.y) * 0.5f * viewport.h + viewport.y
        };
        
        float depth_scale = 1.0f - (projected.z + 1.0f) * 0.3f;
        float render_radius = n->radius * depth_scale;
        
        // 节点发光效果
        if (n->connected) {
            Color glow = {n->color.r + 30, n->color.g + 30, n->color.b + 40, 100};
            render_pixel_circle(screen, render_radius + 5, glow, false);
        }
        
        render_pixel_circle(screen, render_radius, n->color, true);
    }
    
    // 渲染3D连接线
    for (int i = 0; i < world->connection_count; i++) {
        Connection3D* c = &world->connections[i];
        
        Vec3 proj_start = mat4_transform_vec3(
            mat4_multiply(proj, view), c->start_pos);
        Vec3 proj_end = mat4_transform_vec3(
            mat4_multiply(proj, view), c->end_pos);
        
        Vec2 screen_start = {
            (proj_start.x + 1.0f) * 0.5f * viewport.w + viewport.x,
            (1.0f - proj_start.y) * 0.5f * viewport.h + viewport.y
        };
        Vec2 screen_end = {
            (proj_end.x + 1.0f) * 0.5f * viewport.w + viewport.x,
            (1.0f - proj_end.y) * 0.5f * viewport.h + viewport.y
        };
        
        // 跨窗口连线特殊效果
        Color line_color = c->color;
        if (c->cross_window) {
            line_color = (Color){100, 180, 200, 255};
        }
        
        render_pixel_line(screen_start, screen_end, line_color);
    }
}

// ==================== 跨窗口连线 ====================
static CrossWindowLine g_cross_line = {0};

void cross_window_line_start(int node_id, int window_id, Vec3 world_pos) {
    g_cross_line.active = true;
    g_cross_line.from_node = node_id;
    g_cross_line.from_window = window_id;
    g_cross_line.start_world_pos = world_pos;
    g_cross_line.in_other_window = false;
    g_cross_line.target_window = -1;
}

void cross_window_line_update(Vec2 mouse_pos) {
    if (!g_cross_line.active) return;
    g_cross_line.edge_pos = mouse_pos;
}

void cross_window_line_complete(int node_id, int window_id) {
    if (!g_cross_line.active) return;
    
    // 在世界中创建跨窗口连接
    Connection3D* conn = world3d_connect_nodes(g_world, 
        g_cross_line.from_node, node_id);
    
    if (conn) {
        conn->cross_window = true;
        conn->window_a = g_cross_line.from_window;
        conn->window_b = window_id;
        
        // 记录记忆
        engine_record_memory(MEM_CONNECT, 
            g_cross_line.from_node, node_id, "cross_window");
    }
    
    g_cross_line.active = false;
}

void cross_window_line_cancel(void) {
    g_cross_line.active = false;
}
