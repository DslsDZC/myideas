/**
 * 砖块系统
 * 定义游戏中用于不同场景的砖块类型
 */

#ifndef BRICKS_H
#define BRICKS_H

#include "engine.h"

// 砖块类型枚举（根据砖头用途.txt）
typedef enum {
    BRICK_STANDARD_WALL = 0,      // 标准墙体砖 - 通用墙壁
    BRICK_GROUND,                 // 地面砖 - 室内外地面
    BRICK_RUIN_WALL,              // 废墟墙体砖 - 旧仓库、坠落点
    BRICK_HALF,                   // 半砖 - 废墟边缘
    BRICK_BROKEN,                 // 碎砖 - 坠落点、遗忘沼泽
    BRICK_ANGLED,                 // 斜角砖 - 门框、拐角
    BRICK_GLOWING,                // 发光砖 - 心门、关键区域
    BRICK_DATA,                   // 数据砖 - 终端机、数据区域
    BRICK_SWAMP,                  // 沼泽砖 - 遗忘沼泽地面
    BRICK_CLOCK_TOWER,            // 时钟塔砖 - 时钟塔墙壁
    BRICK_WAREHOUSE_CRATE,        // 旧仓库木箱砖 - 货架、储物箱
    BRICK_ECHO_PHONE,             // 回音长廊电话砖
    BRICK_CLOCK_GEAR,             // 时钟塔齿轮砖
    BRICK_HEART_DOOR_BASE,        // 心门基座砖
    BRICK_WAITING_CHAIR,          // 候诊室椅子砖
    BRICK_MIRROR_BASE,            // 镜片底座砖
    BRICK_DATA_STREAM,            // 数据流砖
    BRICK_RULE_FOUNDATION,        // 规则墙基石
    BRICK_FALL_DEBRIS,            // 坠落地碎石砖
    BRICK_SWAMP_DEEP_WATER,       // 沼泽深水砖
    BRICK_REPAIRING,              // 修复中砖
    BRICK_FORGET_REMNANT,         // 遗忘残影砖
    BRICK_TOOTER_SCREEN,          // 图特屏幕砖
    BRICK_GRASSFLOWER_POPUP,      // 草纸花弹窗砖
    BRICK_WALKER_FOOTPRINT,       // 转圈者足迹砖
    BRICK_EXTERNAL_NODE,          // 外部节点砖
    BRICK_HEART_FRAGMENT,         // 心之碎片砖
    BRICK_HIDDEN_NODE,            // 隐藏节点砖
    BRICK_CONNECTION_JUNCTION,    // 连接线交汇砖
    BRICK_BOUNDARY,               // 边界墙砖
    BRICK_COUNT                   // 砖块总数
} BrickType;

// 砖块主色调
typedef struct {
    const char* name;             // 砖块名称
    const char* svg_path;         // SVG 文件路径
    Color primary_color;          // 主色调
    const char* usage;            // 主要用途
} BrickDef;

// 砖块实例
typedef struct {
    BrickType type;
    Vec2 position;
    float rotation;
    float scale;
    bool visible;
    bool collidable;
    
    // 动画状态
    float glow_phase;             // 发光砖闪烁
    float glitch_timer;           // 故障效果
} Brick;

// 砖块组（用于绘制砖墙）
typedef struct {
    BrickType brick_type;
    Vec2 start_pos;
    int cols;
    int rows;
    float brick_size;             // 单个砖块尺寸
    bool random_rotation;         // 随机旋转
    bool random_offset;           // 随机偏移
} BrickWall;

// 砖块系统初始化
bool bricks_init(void);
void bricks_cleanup(void);

// 获取砖块定义
const BrickDef* bricks_get_def(BrickType type);

// 绘制单个砖块（像素风格）
void render_brick(BrickType type, Vec2 pos, float scale);

// 绘制砖墙
void render_brick_wall(BrickWall* wall);

// 绘制砖块区域（自动填充）
void render_brick_area(BrickType type, Rect area, float brick_size);

// 按场景获取推荐砖块类型
BrickType bricks_get_for_scene(const char* scene_name);

// 砖块碰撞检测
bool brick_check_collision(Vec2 point, Rect brick_rect);

#endif // BRICKS_H
