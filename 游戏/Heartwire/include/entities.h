/**
 * 实体系统头文件
 * 包含游戏中的所有角色和物体定义
 */

#ifndef ENTITIES_H
#define ENTITIES_H

#include "engine.h"

// ==================== 草纸花 (GrassFlower) ====================
typedef struct {
    int entity_id;
    Vec2 position;
    
    // 弹窗状态
    int popup_count;
    char popup_texts[32][256];
    float popup_offsets[32];
    float popup_angles[32];
    
    // 线条状态（背面的乱线）
    int wire_count;
    Vec2 wire_points[64];
    
    // 动画
    float bob_phase;
    float glitch_timer;
    
    // 对话
    bool has_met_player;
    int last_connection_quality;
    
    // 状态文本
    char status_text[64];
    
} GrassFlower;

GrassFlower* grassflower_create(Vec2 pos);
void grassflower_update(GrassFlower* gf, float dt);
void grassflower_render(GrassFlower* gf);
void grassflower_set_status(GrassFlower* gf, const char* text);
void grassflower_say(GrassFlower* gf, const char* text);
void grassflower_say_with_options(GrassFlower* gf, const char* text, 
    const char** options, int count);

// ==================== 图特 (Tooter) - 老旧CRT显示器 ====================
typedef struct {
    int entity_id;
    Vec2 position;
    
    // 屏幕状态
    float screen_brightness;
    Rect visible_area;
    Rect hidden_area;
    
    // 记忆
    bool memory_recovered;
    bool name_known;
    char typewriter_name[64];
    
    // 照片
    bool photo_visible;
    Rect photo_rect;
    char photo_date[32];
    
    // 动画
    float scanline_offset;
    float flicker_timer;
    
} Tooter;

Tooter* tooter_create(Vec2 pos);
void tooter_update(Tooter* t, float dt);
void tooter_render(Tooter* t);
void tooter_show_photo(Tooter* t);
void tooter_recover_memory(Tooter* t);

// ==================== 转圈者 (Walker) ====================
typedef struct {
    int entity_id;
    Vec2 position;
    
    // 循环状态
    int step_count;
    int side_length;
    int current_side;
    Vec2 corner_positions[4];
    
    // 状态
    bool is_looping;
    bool is_rescued;
    bool following_player;
    
    // 动画
    float move_speed;
    float rotation;
    
} Walker;

Walker* walker_create(Vec2 pos);
void walker_update(Walker* w, float dt);
void walker_render(Walker* w);
void walker_rescue(Walker* w);

// ==================== 镜片 (MirrorShard) ====================
typedef struct {
    int entity_id;
    Vec2 position;
    
    // 颜色
    int color_index;
    Color color;
    char color_name[16];
    
    // 可见性
    bool visible;
    float visible_angle;
    float current_view_angle;
    
    // 状态
    bool color_sorted;
    bool combined;
    
    // 反射
    bool reflecting;
    char reflection_memory[256];
    
} MirrorShard;

MirrorShard* mirrorshard_create(Vec2 pos, int color_index);
void mirrorshard_update(MirrorShard* ms, float dt);
void mirrorshard_render(MirrorShard* ms);
bool mirrorshard_check_visibility(MirrorShard* ms, float view_angle);

// ==================== 完整镜子 (FullMirror) ====================
typedef struct {
    int entity_id;
    Vec2 position;
    
    // 组成
    MirrorShard* shards[7];
    int shard_count;
    
    // 状态
    bool complete;
    bool showing_reflection;
    
    // 反射效果
    float reflection_phase;
    
} FullMirror;

FullMirror* fullmirror_create(Vec2 pos);
void fullmirror_update(FullMirror* m, float dt);
void fullmirror_render(FullMirror* m);
void fullmirror_add_shard(FullMirror* m, MirrorShard* shard);
void fullmirror_show_player(FullMirror* m);

// ==================== 玩家 (Player) ====================
typedef struct {
    int entity_id;
    Vec2 position;
    Vec2 velocity;
    
    // 心的状态
    Node* heart_node;
    int heart_connections;
    bool heart_complete;
    
    // 能力
    bool can_connect;
    bool can_drag;
    bool can_perspective;
    
    // 统计
    int nodes_connected;
    int npcs_helped;
    float total_wait_time;
    int total_steps;
    
} Player;

Player* player_create(Vec2 pos);
void player_update(Player* p, float dt);
void player_render(Player* p);
void player_move_to(Player* p, Vec2 target);

// ==================== 残影 (Remnant) - 遗忘沼泽中的记忆残影 ====================
typedef struct {
    int entity_id;
    Vec2 position;
    
    // 类型
    enum { REMNANT_PRINTER, REMNANT_CALCULATOR, REMNANT_MIC } type;
    
    // 状态
    bool activated;
    float fade_level;
    
    // 动画
    float pulse_phase;
    char display_text[64];
    
} Remnant;

Remnant* remnant_create(Vec2 pos, int type);
void remnant_update(Remnant* r, float dt);
void remnant_render(Remnant* r);
void remnant_activate(Remnant* r);

#endif // ENTITIES_H
