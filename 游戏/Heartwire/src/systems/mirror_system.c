/**
 * 镜子系统实现
 * 主动工具：照出隐藏、复制连线、翻转方向、跨世界中继
 */

#include "mirror_system.h"
#include "world_3d.h"
#include "spatial_layers.h"
#include <stdlib.h>
#include <string.h>
#include <math.h>

// 全局实例
MirrorSystem* g_mirror = NULL;

// 草纸花反应
static const char* GRASSFLOWER_COMMENTS[] = {
    "那是……你？",  // MIRROR_EVENT_FIRST_RAISE
    "你看见了？用那块碎镜子。",  // MIRROR_EVENT_FIRST_HIDDEN
    "那条线……你之前画过。一模一样。你怎么办到的。",  // MIRROR_EVENT_FIRST_COPY
    "反了。你故意的？",  // MIRROR_EVENT_FIRST_FLIP
    "你老照什么。照你自己吗。",  // MIRROR_EVENT_FREQUENT_USE
    "……那是我？不对。那是你。你长这样。"  // MIRROR_EVENT_LOOK_AT_SELF
};

// ==================== 初始化 ====================
void mirror_system_init(void) {
    g_mirror = (MirrorSystem*)calloc(1, sizeof(MirrorSystem));
    
    g_mirror->has_mirror = false;
    g_mirror->is_raised = false;
    g_mirror->mirror_position = (Vec2){WINDOW_WIDTH / 2, WINDOW_HEIGHT / 2};
    g_mirror->mirror_bounds = (Rect){
        WINDOW_WIDTH / 2 - 100, WINDOW_HEIGHT / 2 - 75, 200, 150
    };
    
    g_mirror->mirror_content = MIRROR_SELF;
    
    g_mirror->recorded_line.has_recorded = false;
    g_mirror->recorded_line.from_world = -1;
    
    g_mirror->discovered_hidden = false;
    g_mirror->discovered_copy = false;
    g_mirror->discovered_flip = false;
    g_mirror->discovered_relay = false;
    
    g_mirror->raise_progress = 0;
    g_mirror->reflection_phase = 0;
    g_mirror->scanline_offset = 0;
    
    g_mirror->times_used = 0;
    g_mirror->hidden_nodes_revealed = 0;
    g_mirror->lines_copied = 0;
    g_mirror->lines_flipped = 0;
}

// ==================== 清理 ====================
void mirror_system_cleanup(void) {
    if (g_mirror) {
        free(g_mirror);
        g_mirror = NULL;
    }
}

// ==================== 更新 ====================
void mirror_system_update(float dt) {
    if (!g_mirror) return;
    
    // 举起动画
    if (g_mirror->is_raised) {
        g_mirror->raise_progress = fminf(1.0f, 
            g_mirror->raise_progress + dt / MIRROR_RAISE_TIME);
    } else {
        g_mirror->raise_progress = fmaxf(0, 
            g_mirror->raise_progress - dt / MIRROR_RAISE_TIME);
    }
    
    // 反射动画
    g_mirror->reflection_phase += dt * 3.0f;
    
    // 扫描线动画
    g_mirror->scanline_offset += dt * MIRROR_SCANLINE_SPEED;
    if (g_mirror->scanline_offset > 4) {
        g_mirror->scanline_offset = 0;
    }
}

// ==================== 举起镜子 ====================
void mirror_raise(void) {
    if (!g_mirror || !g_mirror->has_mirror) return;
    
    if (!g_mirror->is_raised) {
        g_mirror->is_raised = true;
        g_mirror->mirror_content = MIRROR_SELF;
        g_mirror->times_used++;
        
        // 第一次举起
        if (g_mirror->times_used == 1) {
            engine_record_memory(MEM_DIALOG, -1, -1, "mirror_first_raise");
        }
    }
}

// ==================== 收起镜子 ====================
void mirror_lower(void) {
    if (!g_mirror) return;
    g_mirror->is_raised = false;
}

// ==================== 切换 ====================
void mirror_toggle(void) {
    if (!g_mirror || !g_mirror->has_mirror) return;
    
    if (g_mirror->is_raised) {
        mirror_lower();
    } else {
        mirror_raise();
    }
}

// ==================== 对准区域 ====================
void mirror_point_at(Vec2 world_pos) {
    if (!g_mirror || !g_mirror->is_raised) return;
    
    (void)world_pos;
    g_mirror->mirror_content = MIRROR_HIDDEN_NODES;
}

// ==================== 记录连线 ====================
void mirror_record_line(Vec2 start, Vec2 end, Color color, int world_id) {
    if (!g_mirror || !g_mirror->has_mirror) return;
    
    g_mirror->recorded_line.has_recorded = true;
    g_mirror->recorded_line.start = start;
    g_mirror->recorded_line.end = end;
    g_mirror->recorded_line.color = color;
    g_mirror->recorded_line.from_world = world_id;
    
    // 第一次复制
    if (!g_mirror->discovered_copy) {
        g_mirror->discovered_copy = true;
        g_mirror->lines_copied++;
        engine_record_memory(MEM_DIALOG, -1, -1, "mirror_first_copy");
    }
}

// ==================== 粘贴连线 ====================
bool mirror_paste_line(Vec2* out_start, Vec2* out_end, Color* out_color) {
    if (!g_mirror || !g_mirror->recorded_line.has_recorded) return false;
    
    *out_start = g_mirror->recorded_line.start;
    *out_end = g_mirror->recorded_line.end;
    *out_color = g_mirror->recorded_line.color;
    
    g_mirror->lines_copied++;
    return true;
}

// ==================== 翻转连线 ====================
void mirror_flip_line(void) {
    if (!g_mirror || !g_mirror->recorded_line.has_recorded) return;
    
    // 交换起点和终点
    Vec2 temp = g_mirror->recorded_line.start;
    g_mirror->recorded_line.start = g_mirror->recorded_line.end;
    g_mirror->recorded_line.end = temp;
    
    // 第一次翻转
    if (!g_mirror->discovered_flip) {
        g_mirror->discovered_flip = true;
        g_mirror->lines_flipped++;
        engine_record_memory(MEM_DIALOG, -1, -1, "mirror_first_flip");
    }
}

// ==================== 作为中继 ====================
void mirror_use_as_relay(int from_world, int from_node) {
    if (!g_mirror || !g_mirror->has_mirror) return;
    
    (void)from_world;
    (void)from_node;
    
    g_mirror->discovered_relay = true;
    engine_record_memory(MEM_DIALOG, -1, -1, "mirror_relay");
}

// ==================== 检测隐藏节点 ====================
bool mirror_has_hidden_nodes_in_view(void) {
    if (!g_mirror || !g_mirror->is_raised) return false;
    if (!g_world) return false;
    
    // 检查世界中是否有隐藏节点
    for (int i = 0; i < g_world->node_count; i++) {
        Node3D* n = g_world->nodes[i];
        if (n && n->visible_from != VISIBLE_ALL) {
            return true;
        }
    }
    
    return false;
}

int mirror_get_visible_hidden_nodes(Vec2* out_positions, int max_count) {
    if (!g_mirror || !g_mirror->is_raised || !g_world) return 0;
    
    int count = 0;
    for (int i = 0; i < g_world->node_count && count < max_count; i++) {
        Node3D* n = g_world->nodes[i];
        if (n && n->visible_from != VISIBLE_ALL) {
            // 投影到2D
            out_positions[count] = (Vec2){n->position.x, n->position.y};
            count++;
            
            // 标记为已发现
            if (!n->visible) {
                n->visible = true;
                g_mirror->hidden_nodes_revealed++;
                
                if (!g_mirror->discovered_hidden) {
                    g_mirror->discovered_hidden = true;
                    engine_record_memory(MEM_DIALOG, -1, -1, "mirror_first_hidden");
                }
            }
        }
    }
    
    return count;
}

// ==================== 渲染举起状态 ====================
void mirror_render_raised(void) {
    if (!g_mirror || g_mirror->raise_progress <= 0) return;
    
    float progress = g_mirror->raise_progress;
    
    // 镜框从边缘滑入
    int frame_offset = (int)((1 - progress) * WINDOW_WIDTH);
    
    // 绘制镜框
    Rect frame = {
        g_mirror->mirror_bounds.x - frame_offset,
        g_mirror->mirror_bounds.y,
        g_mirror->mirror_bounds.w,
        g_mirror->mirror_bounds.h
    };
    
    // 镜框边框（铜色）
    Color frame_color = {140, 100, 60, (uint8_t)(progress * 255)};
    render_pixel_rect((Rect){frame.x - 4, frame.y - 4, frame.w + 8, frame.h + 8}, 
        frame_color, true);
    
    // 镜框内边（深色）
    Color inner_frame = {80, 60, 40, (uint8_t)(progress * 255)};
    render_pixel_rect((Rect){frame.x - 2, frame.y - 2, frame.w + 4, frame.h + 4},
        inner_frame, true);
    
    // 镜面
    Color mirror_bg = {40, 50, 60, (uint8_t)(progress * 200)};
    render_pixel_rect(frame, mirror_bg, true);
    
    // 渲染镜面内容
    if (progress >= 1.0f) {
        mirror_render_content();
    }
    
    // 渲染扫描线
    mirror_render_scanlines();
}

// ==================== 渲染镜面内容 ====================
void mirror_render_content(void) {
    if (!g_mirror) return;
    
    Rect bounds = g_mirror->mirror_bounds;
    
    switch (g_mirror->mirror_content) {
        case MIRROR_SELF:
            // 反射玩家自己（像素化的自拍）
            {
                // 简化：绘制一个像素人形轮廓
                Vec2 center = {bounds.x + bounds.w / 2, bounds.y + bounds.h / 2};
                
                // 轻微抖动效果
                float shake = sinf(g_mirror->reflection_phase * 10) * 0.5f;
                
                Color self_color = {180, 160, 140, 200};
                
                // 头
                render_pixel_circle((Vec2){center.x + shake, center.y - 30}, 12, self_color, true);
                // 身体
                render_pixel_rect((Rect){center.x - 8 + shake, center.y - 15, 16, 25}, 
                    self_color, true);
                
                // 扫描线叠加
                Color scan = {100, 150, 200, 50};
                for (int y = bounds.y; y < bounds.y + bounds.h; y += 4) {
                    render_pixel_rect((Rect){bounds.x, y, bounds.w, 2}, scan, true);
                }
            }
            break;
            
        case MIRROR_HIDDEN_NODES:
            // 显示隐藏节点
            {
                Vec2 hidden_pos[16];
                int count = mirror_get_visible_hidden_nodes(hidden_pos, 16);
                
                for (int i = 0; i < count; i++) {
                    // 转换到镜面坐标
                    Vec2 screen_pos = {
                        bounds.x + (hidden_pos[i].x / WINDOW_WIDTH) * bounds.w,
                        bounds.y + (hidden_pos[i].y / WINDOW_HEIGHT) * bounds.h
                    };
                    
                    // 发光隐藏节点
                    float pulse = (sinf(g_mirror->reflection_phase + i) + 1) * 0.5f;
                    Color hidden_c = {150, 200, 255, (uint8_t)(100 + pulse * 100)};
                    render_pixel_circle(screen_pos, 4, hidden_c, true);
                }
                
                // 提示文字
                if (count > 0) {
                    Color hint = {150, 180, 200, 150};
                    render_text("镜中可见", 
                        (Vec2){bounds.x + 10, bounds.y + 10}, hint, 10);
                }
            }
            break;
            
        case MIRROR_RECORDED_LINE:
            // 显示记录的线
            if (g_mirror->recorded_line.has_recorded) {
                Vec2 start = {
                    bounds.x + (g_mirror->recorded_line.start.x / WINDOW_WIDTH) * bounds.w,
                    bounds.y + (g_mirror->recorded_line.start.y / WINDOW_HEIGHT) * bounds.h
                };
                Vec2 end = {
                    bounds.x + (g_mirror->recorded_line.end.x / WINDOW_WIDTH) * bounds.w,
                    bounds.y + (g_mirror->recorded_line.end.y / WINDOW_HEIGHT) * bounds.h
                };
                
                render_pixel_line(start, end, g_mirror->recorded_line.color);
                
                // 方向指示
                Color arrow = {200, 200, 100, 200};
                render_text("→", (Vec2){end.x, end.y - 8}, arrow, 10);
            }
            break;
            
        default:
            break;
    }
}

// ==================== 渲染镜框 ====================
void mirror_render_frame(void) {
    if (!g_mirror || !g_mirror->is_raised) return;
    
    Rect bounds = g_mirror->mirror_bounds;
    
    // 镜框装饰
    Color decor = {160, 120, 80, 200};
    
    // 四角装饰
    int corner_size = 15;
    // 左上
    render_pixel_rect((Rect){bounds.x - 4, bounds.y - 4, corner_size, 4}, decor, true);
    render_pixel_rect((Rect){bounds.x - 4, bounds.y - 4, 4, corner_size}, decor, true);
    // 右上
    render_pixel_rect((Rect){bounds.x + bounds.w - corner_size + 4, bounds.y - 4, corner_size, 4}, decor, true);
    render_pixel_rect((Rect){bounds.x + bounds.w, bounds.y - 4, 4, corner_size}, decor, true);
    // 左下
    render_pixel_rect((Rect){bounds.x - 4, bounds.y + bounds.h, corner_size, 4}, decor, true);
    render_pixel_rect((Rect){bounds.x - 4, bounds.y + bounds.h - corner_size + 4, 4, corner_size}, decor, true);
    // 右下
    render_pixel_rect((Rect){bounds.x + bounds.w - corner_size + 4, bounds.y + bounds.h, corner_size, 4}, decor, true);
    render_pixel_rect((Rect){bounds.x + bounds.w, bounds.y + bounds.h - corner_size + 4, 4, corner_size}, decor, true);
}

// ==================== 渲染扫描线 ====================
void mirror_render_scanlines(void) {
    if (!g_mirror || !g_mirror->is_raised) return;
    
    Rect bounds = g_mirror->mirror_bounds;
    
    // 像素扫描线效果
    Color scanline = {60, 80, 100, 30};
    
    for (float y = bounds.y; y < bounds.y + bounds.h; y += 3) {
        int offset = ((int)(y + g_mirror->scanline_offset)) % 6;
        if (offset < 3) {
            render_pixel_rect((Rect){bounds.x, (int)y, bounds.w, 1}, scanline, true);
        }
    }
}

// ==================== 草纸花反应 ====================
const char* mirror_get_grassflower_comment(int event_type) {
    if (event_type < 0 || event_type > MIRROR_EVENT_LOOK_AT_SELF) return "";
    return GRASSFLOWER_COMMENTS[event_type];
}
