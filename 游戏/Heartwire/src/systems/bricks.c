/**
 * 砖块系统实现
 * 用于不同场景的砖块渲染
 */

#include "bricks.h"
#include <stdlib.h>
#include <math.h>

// 砖块定义表（根据砖头用途.txt）
static BrickDef g_brick_defs[BRICK_COUNT] = {
    [BRICK_STANDARD_WALL] = {
        "标准墙体砖", "images/砖块/标准墙体砖.svg",
        {60, 55, 50, 255}, "通用墙壁、建筑主体"
    },
    [BRICK_GROUND] = {
        "地面砖", "images/砖块/地面砖.svg",
        {90, 90, 95, 255}, "室内外地面的基础铺设"
    },
    [BRICK_RUIN_WALL] = {
        "废墟墙体砖", "images/砖块/废墟墙体砖.svg",
        {120, 70, 50, 255}, "旧仓库、坠落点、破损区域"
    },
    [BRICK_HALF] = {
        "半砖", "images/砖块/半砖.svg",
        {100, 90, 80, 255}, "废墟边缘、未修复区域"
    },
    [BRICK_BROKEN] = {
        "碎砖", "images/砖块/碎砖.svg",
        {90, 85, 75, 255}, "坠落点、遗忘沼泽破碎地面"
    },
    [BRICK_ANGLED] = {
        "斜角砖", "images/砖块/斜角砖.svg",
        {100, 95, 85, 255}, "门框、拱券、拐角转折"
    },
    [BRICK_GLOWING] = {
        "发光砖", "images/砖块/发光砖心之砖.svg",
        {255, 200, 100, 255}, "心门、已连接节点、关键区域"
    },
    [BRICK_DATA] = {
        "数据砖", "images/砖块/数据砖终端等.svg",
        {80, 100, 110, 255}, "终端机周围、图特底座、数据区域"
    },
    [BRICK_SWAMP] = {
        "沼泽砖", "images/砖块/沼泽砖.svg",
        {40, 70, 50, 255}, "遗忘沼泽地面、潮湿区域"
    },
    [BRICK_CLOCK_TOWER] = {
        "时钟塔砖", "images/砖块/时钟塔砖.svg",
        {180, 150, 80, 255}, "时钟塔墙壁、齿轮区域"
    },
    [BRICK_WAREHOUSE_CRATE] = {
        "旧仓库木箱砖", "images/砖块/旧仓库木箱砖.svg",
        {120, 90, 60, 255}, "旧仓库货架、储物箱"
    },
    [BRICK_ECHO_PHONE] = {
        "回音长廊电话砖", "images/砖块/回音长廊电话砖.svg",
        {100, 110, 130, 255}, "回音长廊墙壁、电话区域"
    },
    [BRICK_CLOCK_GEAR] = {
        "时钟塔齿轮砖", "images/砖块/时空塔齿轮砖.svg",
        {180, 150, 80, 255}, "时钟塔核心、齿轮浮雕"
    },
    [BRICK_HEART_DOOR_BASE] = {
        "心门基座砖", "images/砖块/心门基座砖.svg",
        {30, 25, 40, 255}, "心门区域基座"
    },
    [BRICK_WAITING_CHAIR] = {
        "候诊室椅子砖", "images/砖块/候诊室椅子砖.svg",
        {100, 60, 50, 255}, "候诊室椅子表面"
    },
    [BRICK_MIRROR_BASE] = {
        "镜片底座砖", "images/砖块/镜片底座砖.svg",
        {150, 180, 200, 255}, "镜片相关区域"
    },
    [BRICK_DATA_STREAM] = {
        "数据流砖", "images/砖块/数据流砖.svg",
        {60, 80, 100, 255}, "终端机屏幕区域"
    },
    [BRICK_RULE_FOUNDATION] = {
        "规则墙基石", "images/砖块/规则墙基石.svg",
        {20, 20, 25, 255}, "规则墙空间"
    },
    [BRICK_FALL_DEBRIS] = {
        "坠落地碎石砖", "images/砖块/坠落地碎石砖.svg",
        {70, 70, 80, 255}, "序章坠落点碎石"
    },
    [BRICK_SWAMP_DEEP_WATER] = {
        "沼泽深水砖", "images/砖块/沼泽深水砖.svg",
        {30, 60, 50, 255}, "遗忘沼泽深水区域"
    },
    [BRICK_REPAIRING] = {
        "修复中砖", "images/砖块/修复中砖.svg",
        {100, 100, 100, 255}, "正在被修复的区域"
    },
    [BRICK_FORGET_REMNANT] = {
        "遗忘残影砖", "images/砖块/遗忘残影砖.svg",
        {100, 150, 180, 128}, "遗忘沼泽残影区域"
    },
    [BRICK_TOOTER_SCREEN] = {
        "图特屏幕砖", "images/砖块/图特屏幕砖.svg",
        {200, 150, 50, 255}, "图特显示器表面"
    },
    [BRICK_GRASSFLOWER_POPUP] = {
        "草纸花弹窗砖", "images/砖块/草纸花弹窗砖.svg",
        {230, 220, 200, 255}, "草纸花出现的区域"
    },
    [BRICK_WALKER_FOOTPRINT] = {
        "转圈者足迹砖", "images/砖块/转圈者足迹砖.svg",
        {200, 180, 100, 255}, "转圈者走过的路径"
    },
    [BRICK_EXTERNAL_NODE] = {
        "外部节点砖", "images/砖块/外部接点砖.svg",
        {255, 150, 80, 255}, "AI外部节点/跨世界连接"
    },
    [BRICK_HEART_FRAGMENT] = {
        "心之碎片砖", "images/砖块/心之碎片砖.svg",
        {255, 150, 180, 255}, "心之碎片收集品区域"
    },
    [BRICK_HIDDEN_NODE] = {
        "隐藏节点砖", "images/砖块/隐藏节点砖.svg",
        {180, 200, 220, 255}, "隐藏节点区域"
    },
    [BRICK_CONNECTION_JUNCTION] = {
        "连接线交汇砖", "images/砖块/连接线交汇砖.svg",
        {150, 100, 200, 255}, "多条连接线交汇区域"
    },
    [BRICK_BOUNDARY] = {
        "边界墙砖", "images/砖块/边界墙砖.svg",
        {50, 30, 40, 255}, "场景边界"
    }
};

// 砖块系统初始化
bool bricks_init(void) {
    // 砖块定义已静态初始化
    return true;
}

// 砖块系统清理
void bricks_cleanup(void) {
    // 无动态分配
}

// 获取砖块定义
const BrickDef* bricks_get_def(BrickType type) {
    if (type >= 0 && type < BRICK_COUNT) {
        return &g_brick_defs[type];
    }
    return NULL;
}

// 绘制单个砖块（像素风格）
void render_brick(BrickType type, Vec2 pos, float scale) {
    if (type < 0 || type >= BRICK_COUNT) return;
    
    const BrickDef* def = &g_brick_defs[type];
    Color c = def->primary_color;
    
    // 特殊效果处理
    if (type == BRICK_GLOWING) {
        // 发光砖闪烁效果
        float pulse = (sinf(SDL_GetTicks() / 500.0f) + 1.0f) * 0.3f;
        c.r = (uint8_t)fminf(255, c.r + pulse * 50);
        c.g = (uint8_t)fminf(255, c.g + pulse * 30);
    }
    
    if (type == BRICK_DATA_STREAM) {
        // 数据流闪烁
        float glitch = (rand() % 100) / 100.0f;
        if (glitch > 0.9f) {
            c.r = (uint8_t)(c.r * 1.5f);
            c.b = (uint8_t)(c.b * 1.5f);
        }
    }
    
    // 绘制像素砖块
    int brick_size = (int)(16 * scale);
    for (int y = 0; y < brick_size; y += 2) {
        for (int x = 0; x < brick_size; x += 2) {
            // 添加随机纹理变化
            Color pixel = c;
            int variation = (rand() % 20) - 10;
            pixel.r = (uint8_t)fmaxf(0, fminf(255, pixel.r + variation));
            pixel.g = (uint8_t)fmaxf(0, fminf(255, pixel.g + variation));
            pixel.b = (uint8_t)fmaxf(0, fminf(255, pixel.b + variation));
            
            render_pixel_point((Vec2){pos.x + x, pos.y + y}, pixel);
        }
    }
    
    // 绘制砖块边框
    Color border = {
        (uint8_t)(c.r * 0.6f),
        (uint8_t)(c.g * 0.6f),
        (uint8_t)(c.b * 0.6f),
        c.a
    };
    render_pixel_rect((Rect){pos.x, pos.y, brick_size, brick_size}, border, false);
}

// 绘制砖墙
void render_brick_wall(BrickWall* wall) {
    if (!wall) return;
    
    float brick_size = wall->brick_size > 0 ? wall->brick_size : 16;
    
    for (int row = 0; row < wall->rows; row++) {
        for (int col = 0; col < wall->cols; col++) {
            Vec2 pos = {
                wall->start_pos.x + col * brick_size,
                wall->start_pos.y + row * brick_size
            };
            
            // 交错排列
            if (row % 2 == 1) {
                pos.x += brick_size / 2;
            }
            
            // 随机偏移
            if (wall->random_offset) {
                pos.x += ((rand() % 5) - 2);
                pos.y += ((rand() % 3) - 1);
            }
            
            render_brick(wall->brick_type, pos, brick_size / 16.0f);
        }
    }
}

// 绘制砖块区域（自动填充）
void render_brick_area(BrickType type, Rect area, float brick_size) {
    if (brick_size <= 0) brick_size = 16;
    
    int cols = (int)(area.w / brick_size) + 1;
    int rows = (int)(area.h / brick_size) + 1;
    
    for (int row = 0; row < rows; row++) {
        for (int col = 0; col < cols; col++) {
            Vec2 pos = {
                area.x + col * brick_size,
                area.y + row * brick_size
            };
            
            // 交错排列
            if (row % 2 == 1) {
                pos.x += brick_size / 2;
            }
            
            // 只绘制在区域内
            if (pos.x < area.x + area.w && pos.y < area.y + area.h) {
                render_brick(type, pos, brick_size / 16.0f);
            }
        }
    }
}

// 按场景获取推荐砖块类型
BrickType bricks_get_for_scene(const char* scene_name) {
    if (!scene_name) return BRICK_STANDARD_WALL;
    
    if (strstr(scene_name, "prologue") || strstr(scene_name, "坠落")) {
        return BRICK_FALL_DEBRIS;
    }
    if (strstr(scene_name, "warehouse") || strstr(scene_name, "仓库")) {
        return BRICK_RUIN_WALL;
    }
    if (strstr(scene_name, "swamp") || strstr(scene_name, "沼泽")) {
        return BRICK_SWAMP;
    }
    if (strstr(scene_name, "clock") || strstr(scene_name, "时钟")) {
        return BRICK_CLOCK_TOWER;
    }
    if (strstr(scene_name, "heart_door") || strstr(scene_name, "心门")) {
        return BRICK_HEART_DOOR_BASE;
    }
    if (strstr(scene_name, "waiting") || strstr(scene_name, "候诊")) {
        return BRICK_WAITING_CHAIR;
    }
    if (strstr(scene_name, "mirror") || strstr(scene_name, "镜")) {
        return BRICK_MIRROR_BASE;
    }
    
    return BRICK_STANDARD_WALL;
}

// 砖块碰撞检测
bool brick_check_collision(Vec2 point, Rect brick_rect) {
    return (point.x >= brick_rect.x && 
            point.x <= brick_rect.x + brick_rect.w &&
            point.y >= brick_rect.y && 
            point.y <= brick_rect.y + brick_rect.h);
}
