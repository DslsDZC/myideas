/**
 * 多窗口视口系统实现
 * 每个窗口都是观察同一世界的独立视口
 */

#include "viewport.h"
#include <stdlib.h>
#include <string.h>

// 预设布局
LayoutPreset LAYOUT_PRESETS[] = {
    {"三视图（正、左、右）", 
        {VIEW_FRONT, VIEW_LEFT, VIEW_RIGHT, VIEW_FREE},
        {{0, 0, 400, 600}, {400, 0, 400, 300}, {400, 300, 400, 300}, {0, 0, 0, 0}}},
    {"四视图（正、背、左、右）",
        {VIEW_FRONT, VIEW_BACK, VIEW_LEFT, VIEW_RIGHT},
        {{0, 0, 400, 300}, {400, 0, 400, 300}, {0, 300, 400, 300}, {400, 300, 400, 300}}},
    {"顶底侧",
        {VIEW_FRONT, VIEW_TOP, VIEW_BOTTOM, VIEW_FREE},
        {{0, 0, 400, 600}, {400, 0, 400, 300}, {400, 300, 400, 300}, {0, 0, 0, 0}}},
};

// ==================== 视口管理器初始化 ====================
void viewport_manager_init(World3D* world) {
    g_viewports = (ViewportManager*)calloc(1, sizeof(ViewportManager));
    g_viewports->world = world;
    g_viewports->viewport_count = 0;
    g_viewports->main_viewport_id = -1;
    g_viewports->needs_sync = false;
    g_viewports->desktop_layer_active = false;
    g_viewports->desktop_connection_count = 0;
    
    // 创建主窗口
    Viewport* main = viewport_create(VIEW_FRONT);
    if (main) {
        main->is_main = true;
        g_viewports->main_viewport_id = main->id;
        
        // 使用引擎已创建的窗口
        main->window = g_engine->window;
        main->renderer = g_engine->renderer;
        main->bounds = (Rect){0, 0, WINDOW_WIDTH, WINDOW_HEIGHT};
        main->state = VIEWPORT_ACTIVE;
    }
    
    SDL_Log("视口管理器初始化，主窗口ID: %d", g_viewports->main_viewport_id);
}

// ==================== 视口管理器关闭 ====================
void viewport_manager_shutdown(void) {
    if (!g_viewports) return;
    
    // 销毁所有非主窗口
    for (int i = 0; i < g_viewports->viewport_count; i++) {
        Viewport* vp = &g_viewports->viewports[i];
        if (!vp->is_main && vp->window) {
            SDL_DestroyRenderer(vp->renderer);
            SDL_DestroyWindow(vp->window);
        }
    }
    
    free(g_viewports);
    g_viewports = NULL;
}

// ==================== 视口管理器更新 ====================
void viewport_manager_update(float dt) {
    if (!g_viewports) return;
    
    for (int i = 0; i < g_viewports->viewport_count; i++) {
        Viewport* vp = &g_viewports->viewports[i];
        
        if (vp->state == VIEWPORT_CLOSED) continue;
        
        // 更新脱离模式
        if (vp->in_detach_mode) {
            detach_update(&vp->detach, dt);
        }
        
        // 更新窗口位置
        if (!vp->is_main && vp->window) {
            int x, y, w, h;
            SDL_GetWindowPosition(vp->window, &x, &y);
            SDL_GetWindowSize(vp->window, &w, &h);
            vp->bounds = (Rect){x, y, w, h};
        }
    }
    
    // 检查是否满足"全视者"条件
    if (check_all_seer_condition()) {
        create_external_node_at_desktop_center();
    }
}

// ==================== 创建视口 ====================
Viewport* viewport_create(ViewPreset preset) {
    if (g_viewports->viewport_count >= MAX_VIEWPORTS) return NULL;
    
    // 找到空槽位
    int slot = -1;
    for (int i = 0; i < MAX_VIEWPORTS; i++) {
        if (g_viewports->viewports[i].state == VIEWPORT_CLOSED) {
            slot = i;
            break;
        }
    }
    if (slot < 0) {
        slot = g_viewports->viewport_count;
        g_viewports->viewport_count++;
    }
    
    Viewport* vp = &g_viewports->viewports[slot];
    vp->id = slot;
    vp->preset = preset;
    vp->is_main = false;
    vp->state = VIEWPORT_OPENING;
    vp->in_detach_mode = false;
    
    // 初始化脱离模式
    detach_init(&vp->detach);
    
    // 设置预设视角
    viewport_set_preset(vp, preset);
    
    // 创建窗口（非主窗口）
    if (slot != g_viewports->main_viewport_id) {
        char title[64];
        const char* preset_names[] = {"正面", "背面", "左侧", "右侧", "顶视", "底视", "自由"};
        snprintf(title, 63, "心之连结 - %s视角", preset_names[preset]);
        
        vp->window = SDL_CreateWindow(
            title,
            640, 480,
            SDL_WINDOW_RESIZABLE
        );
        
        if (vp->window) {
            vp->renderer = SDL_CreateRenderer(vp->window, NULL);
            if (vp->renderer) {
                SDL_SetRenderVSync(vp->renderer, 1);
            }
            vp->bounds = (Rect){SDL_WINDOWPOS_CENTERED, SDL_WINDOWPOS_CENTERED, 640, 480};
            vp->state = VIEWPORT_ACTIVE;
        }
    }
    
    SDL_Log("创建视口 %d, 预设: %d", slot, preset);
    return vp;
}

// ==================== 销毁视口 ====================
void viewport_destroy(Viewport* vp) {
    if (!vp) return;
    
    // 主窗口不能单独销毁
    if (vp->is_main) return;
    
    if (vp->window) {
        SDL_DestroyRenderer(vp->renderer);
        SDL_DestroyWindow(vp->window);
        vp->window = NULL;
        vp->renderer = NULL;
    }
    
    vp->state = VIEWPORT_CLOSED;
    SDL_Log("销毁视口 %d", vp->id);
}

// ==================== 获取视口 ====================
Viewport* viewport_get(int id) {
    if (id < 0 || id >= MAX_VIEWPORTS) return NULL;
    if (g_viewports->viewports[id].state == VIEWPORT_CLOSED) return NULL;
    return &g_viewports->viewports[id];
}

Viewport* viewport_get_main(void) {
    return viewport_get(g_viewports->main_viewport_id);
}

// ==================== 设置预设视角 ====================
void viewport_set_preset(Viewport* vp, ViewPreset preset) {
    if (!vp) return;
    
    vp->preset = preset;
    
    // 设置对应的脱离模式角度
    switch (preset) {
        case VIEW_FRONT:
            vp->detach.rotation_x = 0;
            vp->detach.rotation_y = 0;
            break;
        case VIEW_BACK:
            vp->detach.rotation_y = 3.14159f; // 180度
            break;
        case VIEW_LEFT:
            vp->detach.rotation_y = 1.5708f; // 90度
            break;
        case VIEW_RIGHT:
            vp->detach.rotation_y = -1.5708f; // -90度
            break;
        case VIEW_TOP:
            vp->detach.rotation_x = 1.5708f; // 90度俯视
            break;
        case VIEW_BOTTOM:
            vp->detach.rotation_x = -1.5708f; // -90度仰视
            break;
        case VIEW_FREE:
        default:
            // 保持当前角度
            break;
    }
}

// ==================== 进入脱离模式 ====================
void viewport_enter_detach(Viewport* vp) {
    if (!vp || vp->in_detach_mode) return;
    
    vp->in_detach_mode = true;
    detach_enter(&vp->detach, TRIGGER_KEYBOARD);
}

// ==================== 退出脱离模式 ====================
void viewport_exit_detach(Viewport* vp) {
    if (!vp || !vp->in_detach_mode) return;
    
    vp->in_detach_mode = false;
    detach_exit(&vp->detach);
}

// ==================== 渲染单个视口 ====================
void viewport_render(Viewport* vp) {
    if (!vp || !vp->renderer) return;
    
    SDL_SetRenderDrawColor(vp->renderer, COLOR_BG.r, COLOR_BG.g, COLOR_BG.b, COLOR_BG.a);
    SDL_RenderClear(vp->renderer);
    
    // 渲染世界
    Rect viewport_rect = {0, 0, vp->bounds.w, vp->bounds.h};
    render_world_3d(g_viewports->world, &vp->detach, viewport_rect);
    
    // 渲染跨窗口连线
    if (g_viewports->cross_line.active) {
        // 在边缘显示连接提示
        // TODO: 渲染边缘连接指示器
    }
    
    SDL_RenderPresent(vp->renderer);
}

// ==================== 渲染所有视口 ====================
void viewport_render_all(void) {
    if (!g_viewports) return;
    
    for (int i = 0; i < g_viewports->viewport_count; i++) {
        Viewport* vp = &g_viewports->viewports[i];
        if (vp->state == VIEWPORT_ACTIVE) {
            viewport_render(vp);
        }
    }
    
    // 渲染桌面连接层
    if (g_viewports->desktop_layer_active) {
        viewport_render_desktop_layer();
    }
}

// ==================== 渲染桌面连接层 ====================
void viewport_render_desktop_layer(void) {
    // 这需要平台特定的实现
    // 在Windows/Mac/Linux上，可能需要：
    // 1. 创建一个透明的覆盖窗口
    // 2. 或者使用桌面合成器API
    
    // 简化版本：在游戏窗口之间绘制连接线
    for (int i = 0; i < g_viewports->desktop_connection_count; i += 2) {
        Vec2 start = g_viewports->desktop_connections[i];
        Vec2 end = g_viewports->desktop_connections[i + 1];
        
        // 需要一个覆盖层窗口来渲染
        // TODO: 实现桌面覆盖层
        (void)start;
        (void)end;
    }
}

// ==================== 检查是否在窗口边缘 ====================
bool viewport_is_at_edge(Viewport* vp, Vec2 pos, int* edge_side) {
    const int edge_threshold = 20;
    
    if (pos.x < edge_threshold) {
        *edge_side = 0; // 左
        return true;
    }
    if (pos.x > vp->bounds.w - edge_threshold) {
        *edge_side = 1; // 右
        return true;
    }
    if (pos.y < edge_threshold) {
        *edge_side = 2; // 上
        return true;
    }
    if (pos.y > vp->bounds.h - edge_threshold) {
        *edge_side = 3; // 下
        return true;
    }
    
    return false;
}

// ==================== 获取窗口桌面位置 ====================
Rect viewport_get_desktop_rect(Viewport* vp) {
    if (!vp) return (Rect){0, 0, 0, 0};
    
    if (vp->is_main) {
        int x, y;
        SDL_GetWindowPosition(vp->window, &x, &y);
        return (Rect){x, y, vp->bounds.w, vp->bounds.h};
    }
    
    return vp->bounds;
}

// ==================== 检查"全视者"条件 ====================
bool check_all_seer_condition(void) {
    if (g_viewports->viewport_count < 4) return false;
    
    // 检查是否有四个窗口分别看向正面、背面、左侧、右侧
    bool has_front = false, has_back = false;
    bool has_left = false, has_right = false;
    
    for (int i = 0; i < g_viewports->viewport_count; i++) {
        Viewport* vp = &g_viewports->viewports[i];
        if (vp->state != VIEWPORT_ACTIVE) continue;
        
        switch (vp->preset) {
            case VIEW_FRONT: has_front = true; break;
            case VIEW_BACK:  has_back = true; break;
            case VIEW_LEFT:  has_left = true; break;
            case VIEW_RIGHT: has_right = true; break;
            default: break;
        }
    }
    
    return has_front && has_back && has_left && has_right;
}

// ==================== 在桌面中心创建外部节点 ====================
void create_external_node_at_desktop_center(void) {
    // 这是一个隐藏功能，需要特殊处理
    // TODO: 在桌面坐标中心创建一个特殊节点
    
    engine_record_memory(MEM_DIALOG, -1, -1, "all_seer_triggered");
    
    SDL_Log("全视者条件达成！外部节点已创建。");
}

// ==================== 快捷键：新建视口 ====================
void viewport_shortcut_new(void) {
    // 根据当前视口数量选择下一个预设
    ViewPreset presets[] = {VIEW_FRONT, VIEW_RIGHT, VIEW_LEFT, VIEW_BACK};
    int preset_index = g_viewports->viewport_count % 4;
    
    viewport_create(presets[preset_index]);
}

// ==================== 快捷键：新建并排列 ====================
void viewport_shortcut_new_arranged(void) {
    viewport_apply_layout(0); // 三视图布局
}

// ==================== 快捷键：关闭当前 ====================
void viewport_shortcut_close_current(void) {
    // 找到鼠标所在的窗口
    for (int i = 0; i < g_viewports->viewport_count; i++) {
        Viewport* vp = &g_viewports->viewports[i];
        if (vp->mouse_in_window && !vp->is_main) {
            viewport_destroy(vp);
            return;
        }
    }
}

// ==================== 应用布局 ====================
void viewport_apply_layout(int layout_index) {
    if (layout_index < 0 || layout_index >= 3) return;
    
    LayoutPreset* layout = &LAYOUT_PRESETS[layout_index];
    
    // 关闭所有非主窗口
    for (int i = 0; i < g_viewports->viewport_count; i++) {
        Viewport* vp = &g_viewports->viewports[i];
        if (!vp->is_main) {
            viewport_destroy(vp);
        }
    }
    
    // 创建新窗口并设置位置
    for (int i = 0; i < 4; i++) {
        if (layout->bounds[i].w == 0) continue;
        
        Viewport* vp = viewport_create(layout->presets[i]);
        if (vp && vp->window) {
            SDL_SetWindowPosition(vp->window, 
                layout->bounds[i].x, layout->bounds[i].y);
            SDL_SetWindowSize(vp->window,
                layout->bounds[i].w, layout->bounds[i].h);
        }
    }
}
