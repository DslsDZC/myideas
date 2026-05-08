/**
 * 配置系统
 * 从JSON文件加载和管理所有游戏配置
 */

#ifndef CONFIG_H
#define CONFIG_H

#include <stdbool.h>

// ==================== 游戏配置 ====================
typedef struct {
    char name[64];
    char name_en[64];
    char version[16];
    int target_fps;
    int pixel_size;
} GameConfig;

// ==================== 显示配置 ====================
typedef struct {
    int window_width;
    int window_height;
    bool fullscreen;
    bool vsync;
    float render_scale;
} DisplayConfig;

// ==================== 音频配置 ====================
typedef struct {
    float master_volume;
    float music_volume;
    float sfx_volume;
    float ambient_volume;
} AudioConfig;

// ==================== 输入配置 ====================
typedef struct {
    float sensitivity;
    float touch_sensitivity;
    bool gyroscope_enabled;
    float gyroscope_sensitivity;
} InputConfig;

// ==================== 连线配置 ====================
typedef struct {
    float base_thickness;
    float glow_intensity;
    float tremor_max;
    float hesitation_threshold;
    float too_fast_threshold;
    float edge_break_threshold;
} LineConfig;

// ==================== 节点配置 ====================
typedef struct {
    float default_radius;
    float hidden_radius_multiplier;
    float glow_phase_speed;
} NodeConfig;

// ==================== 世界配置 ====================
typedef struct {
    int max_nodes;
    int max_connections;
    int max_memories;
    int max_worlds;
    int world_tick_rate;
} WorldConfig;

// ==================== AI配置 ====================
typedef struct {
    bool enabled;
    char mode[16];          // "local" 或 "external"
    char api_endpoint[256];
    char api_key[128];
    int request_timeout;
    int max_tokens;
    float temperature;
    
    // 本地决策层
    struct {
        bool enabled;
        float decision_interval;
        int max_iterations;
        float confidence_threshold;
    } local_decision;
    
    // 外部决策层
    struct {
        bool enabled;
        bool cache_responses;
        bool fallback_to_local;
    } external_decision;
    
    // 体验签名
    struct {
        float text_offset_probability;
        float pixel_tremor_max;
        float noise_layer_volume;
    } experience_signatures;
    
} AIConfig;

// ==================== 存档配置 ====================
typedef struct {
    bool auto_save;
    int auto_save_interval;
    int max_slots;
    char save_path[128];
} SaveConfig;

// ==================== 调试配置 ====================
typedef struct {
    bool show_fps;
    bool show_colliders;
    char log_level[16];
    bool enable_console;
} DebugConfig;

// ==================== 渲染配置 ====================
typedef enum {
    QUALITY_MINIMAL = 0,
    QUALITY_CONSERVATIVE = 1,
    QUALITY_BALANCED = 2,
    QUALITY_ENHANCED = 3,
    QUALITY_ARTISTIC = 4
} RenderQuality;

typedef enum {
    PRIORITY_PERFORMANCE = 0,    // 性能优先
    PRIORITY_BALANCED = 1,       // 平衡
    PRIORITY_VISUAL = 2          // 视觉优先
} RenderPriority;

typedef struct {
    char quality[16];
    bool enable_batching;
    bool enable_culling;
    bool enable_particles;
    bool enable_fog;
    bool enable_glows;
    bool anti_aliased_lines;
    bool pixel_art_shading;
    int target_fps;
    bool vsync;
    char priority[16];
} RenderConfig;

// ==================== 总配置结构 ====================
typedef struct {
    GameConfig game;
    DisplayConfig display;
    AudioConfig audio;
    InputConfig input;
    LineConfig line;
    NodeConfig node;
    WorldConfig world;
    AIConfig ai;
    SaveConfig save;
    DebugConfig debug;
    RenderConfig rendering;
} Config;

// 全局配置
extern Config* g_config;

// ==================== 初始化/清理 ====================
bool config_init(const char* config_path);
void config_cleanup(void);

// ==================== 加载/保存 ====================
bool config_load(const char* path);
bool config_save(const char* path);

// ==================== 运行时修改 ====================
void config_set_volume(float master, float music, float sfx);
void config_set_sensitivity(float value);
void config_set_ai_enabled(bool enabled);
void config_set_ai_mode(const char* mode);

// ==================== 查询 ====================
float config_get_master_volume(void);
float config_get_sensitivity(void);
bool config_is_ai_enabled(void);

// ==================== 默认值 ====================
void config_set_defaults(void);

#endif // CONFIG_H
