/**
 * 《心之连结》核心引擎头文件
 * Heartwire - The Heart's Connection
 */

#ifndef ENGINE_H
#define ENGINE_H

#include <SDL3/SDL.h>
#include <SDL3_image/SDL_image.h>
#include <SDL3_ttf/SDL_ttf.h>
#include <stdbool.h>
#include <stdint.h>

// ==================== 常量定义 ====================
#define WINDOW_WIDTH 1280
#define WINDOW_HEIGHT 720
#define FPS 60
#define FRAME_TIME (1000 / FPS)

// 像素化渲染参数
#define PIXEL_SIZE 4
#define PIXEL_WIDTH (WINDOW_WIDTH / PIXEL_SIZE)
#define PIXEL_HEIGHT (WINDOW_HEIGHT / PIXEL_SIZE)

// 最大数量限制
#define MAX_NODES 256
#define MAX_CONNECTIONS 512
#define MAX_ENTITIES 128
#define MAX_DIALOG_OPTIONS 4
#define MAX_TEXT_LENGTH 1024
#define MAX_SCENE_NAME 64

// ==================== 颜色定义 ====================
typedef struct {
    uint8_t r, g, b, a;
} Color;

// 游戏核心颜色
#define COLOR_BG         ((Color){10, 10, 20, 255})
#define COLOR_HEART      ((Color){80, 20, 60, 255})
#define COLOR_NODE       ((Color){100, 150, 200, 255})
#define COLOR_NODE_ACTIVE ((Color){150, 200, 255, 255})
#define COLOR_LINE       ((Color){60, 100, 140, 255})
#define COLOR_LINE_GLOW  ((Color){100, 180, 255, 255})
#define COLOR_TEXT       ((Color){200, 200, 210, 255})
#define COLOR_TEXT_DIM   ((Color){100, 100, 120, 255})
#define COLOR_WHITE      ((Color){255, 255, 255, 255})
#define COLOR_BLACK      ((Color){0, 0, 0, 255})
#define COLOR_CYAN       ((Color){80, 180, 220, 255})
#define COLOR_MAGENTA    ((Color){180, 80, 180, 255})

// ==================== 数学类型 ====================
typedef struct { float x, y; } Vec2;
typedef struct { int x, y, w, h; } Rect;

Vec2 vec2_add(Vec2 a, Vec2 b);
Vec2 vec2_sub(Vec2 a, Vec2 b);
Vec2 vec2_scale(Vec2 v, float s);
float vec2_length(Vec2 v);
float vec2_distance(Vec2 a, Vec2 b);
Vec2 vec2_normalize(Vec2 v);

// ==================== 节点系统 ====================
typedef enum {
    NODE_DEFAULT,
    NODE_HEART,
    NODE_MEMORY,
    NODE_RULE,
    NODE_CHARACTER,
    NODE_HIDDEN
} NodeType;

typedef struct {
    int id;
    Vec2 position;
    Vec2 target_position;
    float radius;
    Color color;
    NodeType type;
    bool connected;
    bool visible;
    bool draggable;
    char label[64];
    void* data; // 自定义数据
} Node;

// ==================== 连接线系统 ====================
typedef struct {
    int id;
    int node_a;
    int node_b;
    Color color;
    float thickness;
    bool active;
    bool glowing;
    float glow_phase;
} Connection;

// ==================== 对话系统 ====================
typedef struct {
    char text[MAX_TEXT_LENGTH];
    char speaker[64];
    char options[MAX_DIALOG_OPTIONS][256];
    int option_count;
    int selected_option;
    bool has_options;
    bool waiting_for_input;
    float typewriter_pos; // 打字机效果位置
} Dialog;

// ==================== 世界记忆系统 ====================
typedef enum {
    MEM_CONNECT,
    MEM_DIALOG,
    MEM_WAIT,
    MEM_MOVE,
    MEM_SILENCE,
    MEM_SCENE_ENTER,
    MEM_SCENE_LEAVE
} MemoryType;

typedef struct {
    MemoryType type;
    uint32_t timestamp;
    int entity_id;
    int target_id;
    char data[256];
} Memory;

// ==================== 场景系统 ====================
typedef struct Scene Scene;

typedef void (*SceneInitFunc)(Scene* scene);
typedef void (*SceneUpdateFunc)(Scene* scene, float dt);
typedef void (*SceneRenderFunc)(Scene* scene);
typedef void (*SceneEventFunc)(Scene* scene, SDL_Event* event);
typedef void (*SceneCleanupFunc)(Scene* scene);

struct Scene {
    char name[MAX_SCENE_NAME];
    void* data;
    SceneInitFunc init;
    SceneUpdateFunc update;
    SceneRenderFunc render;
    SceneEventFunc handle_event;
    SceneCleanupFunc cleanup;
    bool initialized;
};

// ==================== 引擎状态 ====================
typedef struct {
    // SDL
    SDL_Window* window;
    SDL_Renderer* renderer;
    TTF_Font* font;
    bool running;
    float delta_time;
    uint32_t last_frame;
    
    // 像素化渲染表面
    SDL_Surface* pixel_surface;
    SDL_Texture* pixel_texture;
    
    // 输入状态
    Vec2 mouse_pos;
    Vec2 mouse_world_pos;
    bool mouse_down;
    bool mouse_pressed;
    bool mouse_released;
    Vec2 view_offset;
    float view_zoom;
    
    // 屏幕缩放（用于适配不同分辨率）
    float screen_scale;
    Vec2 screen_offset;
    
    // 连线状态
    Node* nodes[MAX_NODES];
    int node_count;
    Connection connections[MAX_CONNECTIONS];
    int connection_count;
    int dragging_node;
    int connecting_from;
    Vec2 connect_end;
    
    // 对话系统
    Dialog current_dialog;
    bool in_dialog;
    bool dialog_box_visible;
    
    // 场景系统
    Scene* current_scene;
    Scene* next_scene;
    
    // 世界记忆
    Memory memories[4096];
    int memory_count;
    
    // 游戏状态
    bool ai_enabled; // "外面的声音"是否启用
    bool game_started;
    bool in_connection_mode;
    float total_play_time;
    int total_connections;
    int total_silences;
    
    // 视角探索
    bool perspective_moved;
    float perspective_distance;
    
    // 脱离模式（Detach Mode）
    bool in_detach_mode;
    bool detach_held;           // Ctrl是否按住
    bool middle_mouse_held;     // 中键是否按住
    int detach_trigger_method;
    
    // 多窗口支持
    bool multi_window_enabled;
    int active_viewport_id;
    
    // 平台检测
    bool is_mobile;
    int touch_count;            // 当前触摸点数
    float three_finger_timer;   // 三指长按计时
    
} Engine;

// ==================== 全局引擎 ====================
extern Engine* g_engine;

// ==================== 引擎函数 ====================
bool engine_init(void);
void engine_cleanup(void);
void engine_run(void);
void engine_quit(void);

// 场景管理
void engine_set_scene(Scene* scene);
Scene* engine_create_scene(const char* name, 
    SceneInitFunc init,
    SceneUpdateFunc update,
    SceneRenderFunc render,
    SceneEventFunc handle_event,
    SceneCleanupFunc cleanup);

// 节点操作
Node* engine_create_node(Vec2 pos, NodeType type);
void engine_remove_node(int id);
Node* engine_get_node(int id);
Node* engine_get_node_at(Vec2 pos, float radius);
void engine_connect_nodes(int node_a, int node_b);
bool engine_nodes_connected(int node_a, int node_b);

// 连接线操作
Connection* engine_create_connection(int node_a, int node_b);
void engine_remove_connection(int id);

// 对话系统
void engine_show_dialog(const char* speaker, const char* text);
void engine_show_dialog_with_options(const char* speaker, const char* text, 
    const char** options, int count);
void engine_advance_dialog(void);
void engine_close_dialog(void);

// 世界记忆
void engine_record_memory(MemoryType type, int entity_id, int target_id, const char* data);
Memory* engine_get_recent_memory(MemoryType type);

// 渲染函数
void render_pixel_point(Vec2 pos, Color color);
void render_pixel_line(Vec2 a, Vec2 b, Color color);
void render_pixel_rect(Rect rect, Color color, bool filled);
void render_pixel_circle(Vec2 center, float radius, Color color, bool filled);
void render_text(const char* text, Vec2 pos, Color color, int size);
void render_text_wrapped(const char* text, Rect bounds, Color color, int size);

// 工具函数
uint32_t get_time_ms(void);
float lerp(float a, float b, float t);
float ease_in_out(float t);
int random_int(int min, int max);
float random_float(float min, float max);

#endif // ENGINE_H
