/**
 * 场景系统头文件
 * 定义所有游戏场景
 */

#ifndef SCENES_H
#define SCENES_H

#include "engine.h"
#include "entities.h"

// ==================== 场景ID ====================
typedef enum {
    SCENE_NONE,
    SCENE_TITLE,         // 启动界面
    SCENE_MAIN_MENU,     // 主菜单
    SCENE_NEW_GAME,      // 新游戏选择
    SCENE_SETTINGS,      // 设置（收音机）
    SCENE_SAVE_LOAD,     // 存档管理（纸张）
    SCENE_PROLOGUE,      // 序章：坠落
    SCENE_OLD_WAREHOUSE, // 旧仓库
    SCENE_CLOCK_TOWER,   // 时钟塔
    SCENE_FORGET_SWAMP,  // 遗忘沼泽
    SCENE_WAITING_ROOM,  // 候诊室
    SCENE_HEART_DOOR,    // 心门
    SCENE_HEALING,       // 理心
    SCENE_RETURN,        // 回归
    SCENE_ENDING         // 结局
} SceneID;

// ==================== 游戏模式 ====================
typedef enum {
    MODE_STANDARD,    // 标准体验
    MODE_SIMPLIFIED,  // 简化体验
    MODE_NARRATIVE    // 仅剧情
} GameMode;

// ==================== 主菜单功能入口 ====================
typedef enum {
    MENU_NONE,
    MENU_CONTINUE,    // 铁门 - 继续游戏
    MENU_NEW_GAME,    // 镜子 - 新游戏
    MENU_SETTINGS,    // 收音机 - 设置
    MENU_SAVE_LOAD,   // 纸张 - 存档
    MENU_QUIT         // 断线 - 退出
} MenuEntry;

// ==================== 启动界面数据 ====================
typedef struct {
    int phase;
    float phase_timer;
    
    // 标题动画
    float title_alpha;
    float title_glow;
    
    // 光脉
    float pulse_phase;
    Vec2 pulse_positions[5];
    
    // 提示文字闪烁
    float prompt_blink;
    
    // 废墟粒子
    int debris_count;
    Vec2 debris_pos[50];
    float debris_alpha[50];
    
    // 过渡
    bool transitioning;
    float transition_alpha;
    
} TitleData;

Scene* scene_title_create(void);

// ==================== 主菜单数据 ====================
typedef struct {
    // 玩家位置
    Vec2 player_pos;
    Vec2 player_target;
    
    // 功能入口位置
    Vec2 entry_positions[5]; // 门、镜子、收音机、纸张、断线
    MenuEntry hovered_entry;
    MenuEntry selected_entry;
    
    // 环境
    float ambient_phase;
    float light_pulse;
    
    // 草纸花
    GrassFlower* grassflower;
    bool grassflower_visible;
    float grassflower_timer;
    bool grassflower_hint_shown;
    int grassflower_dialog_stage;
    
    // 玩家移动状态
    bool player_walking;
    float walk_timer;
    
    // 镜头
    float camera_zoom;
    
} MainMenuData;

Scene* scene_main_menu_create(void);

// ==================== 新游戏选择数据 ====================
typedef struct {
    // 阶段
    int phase;
    float phase_timer;
    
    // 镜子
    float mirror_ripple;
    float wait_timer;
    bool auto_selected;
    
    // 选择
    GameMode selected_mode;
    int current_selection;
    float selection_glow[3];
    
    // 选项位置
    Vec2 option_positions[3];
    
    // 碎裂动画
    bool shattering;
    float shatter_phase;
    int shard_count;
    Vec2 shard_pos[30];
    Vec2 shard_vel[30];
    float shard_rot[30];
    
    // 文字
    float text_alpha;
    char prompt_text[64];
    
} NewGameData;

Scene* scene_new_game_create(void);

// ==================== 设置界面数据（收音机） ====================
typedef struct {
    // 旋钮值
    float volume_master;
    float volume_sfx;
    float volume_music;
    
    // 视角灵敏度 (0-2)
    int sensitivity;
    
    // 语言 (0=中文, 1=English, 2=日本語)
    int language;
    
    // 天线（AI开关）
    bool antenna_up;
    float antenna_height;
    
    // 当前选中的控件
    int selected_control;
    
    // 显示值
    char display_text[64];
    float display_timer;
    
    // 杂音
    float static_noise;
    
    // 重置
    float reset_hold_time;
    bool resetting;
    
    // AI提示
    bool ai_hint_shown;
    
} SettingsData;

Scene* scene_settings_create(void);

// ==================== 存档数据 ====================
typedef struct {
    bool exists;
    char slot_name[32];
    int hearts_connected;
    int total_minutes;
    SceneID last_scene;
    GameMode mode;
    bool is_visitor_ending; // 终极结局标记
} SaveSlot;

// ==================== 存档管理数据（纸张） ====================
typedef struct {
    SaveSlot slots[5];
    int current_slot;
    int slot_count;
    
    // 纸张动画
    float paper_offset[5];
    float paper_lift;
    bool paper_lifted;
    
    // 删除
    bool deleting;
    float delete_timer;
    float burn_phase;
    
    // 选择动画
    float select_phase;
    
    // 空槽位文字
    char empty_text[32];
    
} SaveLoadData;

Scene* scene_save_load_create(void);

// ==================== 序章场景数据 ====================
typedef struct {
    // 阶段
    int phase;
    float phase_timer;
    
    // 环境
    float garbage_fall_timer;
    int garbage_particles[100];
    
    // 光脉
    Vec2 light_pulse_pos;
    float light_pulse_phase;
    
    // 草纸花
    GrassFlower* grassflower;
    bool grassflower_met;
    int dialog_stage;  // 对话阶段
    
    // 教学连线
    Node* tutorial_node_a;
    Node* tutorial_node_b;
    bool tutorial_complete;
    
    // 文字
    char opening_text[512];
    float typewriter_pos;
    bool text_complete;
    
    // ===== 玩家角色 =====
    Vec2 player_pos;
    Vec2 player_target;
    bool player_walking;
    float walk_timer;
    
    // ===== 可交互垃圾 =====
    struct {
        Vec2 position;
        Rect bounds;
        bool hovered;
        bool touched;
        char info_text[64];  // 如"最后一次连接：3095天前"
    } garbage_piles[10];
    int garbage_pile_count;
    
    // 垃圾墙
    struct {
        Vec2 position;
        bool discovered;
        bool approached;
    } wall;
    
    // 断裂光纤
    struct {
        Vec2 start;
        Vec2 end;
        bool hovered;
        bool touched;
    } broken_fiber;
    
    // 玩家状态
    bool player_moved;
    bool touched_garbage;
    int garbage_touch_count;
    int wall_touch_count;
    int fiber_touch_count;
    
    // 对话选择记忆
    int first_dialog_choice;  // 0=不知道, 1=因为你在这里, 2=沉默
    int help_dialog_choice;   // 0=试试, 1=不会, 2=沉默
    
    // 过渡到旧仓库
    bool transitioning;
    float transition_timer;
    
} PrologueData;

Scene* scene_prologue_create(void);

// ==================== 旧仓库场景数据 ====================
typedef struct {
    Tooter* tooter;
    bool perspective_used;
    bool photo_found;
    bool photo_dragged;
    
    // 货架
    int shelf_count;
    Rect shelves[10];
    
    // 终端
    Rect terminal_rect;
    char terminal_input[256];
    bool terminal_active;
    
    // 碎片
    int fragment_count;
    Vec2 fragments[20];
    
} OldWarehouseData;

Scene* scene_old_warehouse_create(void);

// ==================== 时钟塔场景数据 ====================
typedef struct {
    // 循环物体
    int pendulum_count;
    int gear_count;
    int dial_count;
    
    // 大钟
    Vec2 main_dial_pos;
    int target_time;
    int current_time;
    
    // 塔顶
    bool reached_top;
    FullMirror* top_mirror;
    
    // 隐藏门
    int cycles_broken;
    bool back_door_open;
    
} ClockTowerData;

Scene* scene_clock_tower_create(void);

// ==================== 遗忘沼泽场景数据 ====================
typedef struct {
    // 残影
    int remnant_count;
    Remnant* remnants[20];
    
    // 镜片
    MirrorShard* shards[7];
    int shard_count;
    
    // 遗忘效果
    float forget_level;
    float stay_time;
    bool has_forgotten;
    
    // 图书馆
    bool library_revealed;
    
} ForgetSwampData;

Scene* scene_forget_swamp_create(void);

// ==================== 候诊室场景数据 ====================
typedef struct {
    // 座位
    Rect seats[8];
    int seated_index;
    float sit_time;
    
    // 时钟
    int clock_time;
    bool clock_moving;
    
    // 汇聚的NPC
    int npc_count;
    void* npcs[8]; // 各种NPC指针
    
    // 对话状态
    int conversation_stage;
    
} WaitingRoomData;

Scene* scene_waiting_room_create(void);

// ==================== 理心场景数据 ====================
typedef struct {
    // 心的节点
    Node* heart_nodes[32];
    int heart_node_count;
    
    // 必须完成的连接
    int required_connections;
    int completed_connections;
    
    // 每条连接对应的角色声音
    char connection_voices[32][256];
    
    // 进度
    bool heart_complete;
    float completion_glow;
    
} HealingData;

Scene* scene_healing_create(void);

// ==================== 回归场景数据 ====================
typedef struct {
    // 阶段
    int phase;
    
    // 背景
    float brightness;
    float particle_phase;
    
    // 对话
    int dialog_stage;
    bool asking_about_grass;
    
    // 选择
    bool player_will_return;
    bool player_remembers;
    
} ReturnData;

Scene* scene_return_create(void);

// ==================== 结局场景数据 ====================
typedef struct {
    // 阶段
    int phase;
    float phase_timer;
    
    // 第一次记录
    struct {
        bool recorded;
        uint32_t timestamp;
        char description[128];
    } first_times[32];
    int first_time_count;
    
    // 滚动
    float scroll_y;
    float target_scroll_y;
    
    // 当前高亮
    int highlighted_index;
    float highlight_glow;
    
    // 统计
    int total_connections;
    int total_dialogs;
    int total_silences;
    float total_time;
    int worlds_visited;
    int cross_world_connections;
    
    // 最终评价
    char ending_title[64];
    char ending_subtitle[256];
    
    // 动画
    float fade_in;
    float particle_phase;
    
    // 返回提示
    float prompt_blink;
    bool can_return;
    
} EndingData;

Scene* scene_ending_create(void);

// ==================== AI请求场景 ====================
typedef struct {
    bool shown;
    bool ai_accepted;
    float reveal_timer;
    
} AIRequestData;

void scene_show_ai_request(void);

// ==================== 场景管理函数 ====================
void scenes_init(void);
void scenes_cleanup(void);
Scene* scenes_get(SceneID id);
void scenes_transition_to(SceneID id);

#endif // SCENES_H
