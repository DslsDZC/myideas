/**
 * 《心之连结》核心引擎实现
 */

#include "engine.h"
#include "world_3d.h"
#include "viewport.h"
#include "render_optimization.h"
#include "input_optimization.h"
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>
#include <stdio.h>

// 全局引擎实例
Engine* g_engine = NULL;

// ==================== 数学函数 ====================
Vec2 vec2_add(Vec2 a, Vec2 b) { return (Vec2){a.x + b.x, a.y + b.y}; }
Vec2 vec2_sub(Vec2 a, Vec2 b) { return (Vec2){a.x - b.x, a.y - b.y}; }
Vec2 vec2_scale(Vec2 v, float s) { return (Vec2){v.x * s, v.y * s}; }
float vec2_length(Vec2 v) { return sqrtf(v.x * v.x + v.y * v.y); }
float vec2_distance(Vec2 a, Vec2 b) { return vec2_length(vec2_sub(a, b)); }
Vec2 vec2_normalize(Vec2 v) {
    float len = vec2_length(v);
    return len > 0 ? vec2_scale(v, 1.0f / len) : (Vec2){0, 0};
}

// ==================== 工具函数 ====================
uint32_t get_time_ms(void) { return SDL_GetTicks(); }
float lerp(float a, float b, float t) { return a + (b - a) * t; }
float ease_in_out(float t) { return t < 0.5f ? 2*t*t : 1 - powf(-2*t+2, 2)/2; }

int random_int(int min, int max) {
    return min + rand() % (max - min + 1);
}

float random_float(float min, float max) {
    return min + (max - min) * ((float)rand() / RAND_MAX);
}

// ==================== 引擎初始化 ====================
bool engine_init(void) {
    srand((unsigned int)time(NULL));
    
    g_engine = (Engine*)calloc(1, sizeof(Engine));
    if (!g_engine) return false;
    
    // 初始化SDL
    if (!SDL_Init(SDL_INIT_VIDEO | SDL_INIT_AUDIO)) {
        SDL_Log("SDL初始化失败: %s", SDL_GetError());
        return false;
    }
    
    // 创建窗口（Android 上使用全屏）
    #ifdef __ANDROID__
    g_engine->window = SDL_CreateWindow(
        "心之连结 - Heartwire",
        WINDOW_WIDTH, WINDOW_HEIGHT,
        SDL_WINDOW_FULLSCREEN
    );
    #else
    g_engine->window = SDL_CreateWindow(
        "心之连结 - Heartwire",
        WINDOW_WIDTH, WINDOW_HEIGHT,
        SDL_WINDOW_RESIZABLE
    );
    #endif
    if (!g_engine->window) return false;
    
    // 创建渲染器（支持降级到软件渲染）
    g_engine->renderer = SDL_CreateRenderer(g_engine->window, NULL);
    if (!g_engine->renderer) {
        SDL_Log("硬件渲染器创建失败，尝试软件渲染...");

        // 尝试使用软件渲染器
        SDL_SetHint(SDL_HINT_RENDER_DRIVER, "software");
        g_engine->renderer = SDL_CreateRenderer(g_engine->window, NULL);
        if (!g_engine->renderer) {
            SDL_Log("软件渲染器创建失败: %s", SDL_GetError());
            return false;
        }
        SDL_Log("使用软件渲染器成功");
    } else {
        // 检查当前使用的渲染器
        const char* renderer_name = SDL_GetRendererName(g_engine->renderer);
        SDL_Log("使用渲染器: %s", renderer_name);
    }

    // 高帧率模式：禁用垂直同步（如果使用GPU）
    if (render_optimizer_get_selected_renderer() != RENDERER_SOFTWARE) {
        SDL_SetRenderVSync(g_engine->renderer, 0);
        SDL_Log("垂直同步: 禁用（追求700+ FPS）");
    } else {
        SDL_Log("垂直同步: 禁用（软件渲染模式）");
    }

    // 设置像素化缩放模式（让边缘清晰，不模糊）
    // SDL3中SDL_SetRenderLogicalPresentation不再需要SDL_SCALEMODE参数
    SDL_SetRenderLogicalPresentation(g_engine->renderer,
        WINDOW_WIDTH, WINDOW_HEIGHT,
        SDL_LOGICAL_PRESENTATION_LETTERBOX);
    
    // SDL3中设置像素化纹理的hint可能已经改变，暂时注释
    // SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY, "nearest");
    
    // 初始化TTF
    if (TTF_Init() != 0) return false;
    
    // 加载字体（Android 使用 assets 内路径，桌面使用 assets/fonts/）
    #ifdef __ANDROID__
        g_engine->font = TTF_OpenFont("fonts/pixel.ttf", 16);
    #else
        g_engine->font = TTF_OpenFont("assets/fonts/pixel.ttf", 16);
    #endif
    if (!g_engine->font) {
        SDL_Log("字体加载失败，使用默认渲染");
    }
    
    // 初始化状态
    g_engine->running = true;
    g_engine->delta_time = 0.0f;
    g_engine->last_frame = get_time_ms();
    
    g_engine->view_offset = (Vec2){0, 0};
    g_engine->view_zoom = 1.0f;
    
    // 计算屏幕缩放和偏移
    int screen_w, screen_h;
    SDL_GetWindowSize(g_engine->window, &screen_w, &screen_h);
    g_engine->screen_scale = (float)screen_w / WINDOW_WIDTH;
    g_engine->screen_offset = (Vec2){
        (screen_w - WINDOW_WIDTH * g_engine->screen_scale) / 2.0f,
        (screen_h - WINDOW_HEIGHT * g_engine->screen_scale) / 2.0f
    };
    
    g_engine->dragging_node = -1;
    g_engine->connecting_from = -1;
    g_engine->in_dialog = false;
    g_engine->in_connection_mode = false;
    g_engine->ai_enabled = false;
    g_engine->game_started = false;
    
    // 脱离模式初始化
    g_engine->in_detach_mode = false;
    g_engine->detach_held = false;
    g_engine->middle_mouse_held = false;
    g_engine->detach_trigger_method = 0;
    
    // 多窗口支持
    g_engine->multi_window_enabled = false;
    g_engine->active_viewport_id = 0;
    
    // 平台检测
    g_engine->is_mobile = false;
    g_engine->touch_count = 0;
    g_engine->three_finger_timer = 0;
    
    // 检测是否为移动平台
    #ifdef __ANDROID__
    g_engine->is_mobile = true;
    SDL_Log("检测到移动平台 - 启用触摸和陀螺仪支持");
    #endif
    
    // 检测Termux环境
    if (getenv("TERMUX_VERSION") != NULL) {
        g_engine->is_mobile = true;
        SDL_Log("检测到Termux环境");
    }
    
    // 初始化3D世界
    g_world = world3d_create();
    if (!g_world) {
        SDL_Log("世界初始化失败");
        return false;
    }

    // 初始化渲染优化系统（可配置）
    g_render_opt = render_optimizer_create(&DEFAULT_CONFIG);
    if (!g_render_opt) {
        SDL_Log("渲染优化系统初始化失败");
        return false;
    }

    // 初始化输入响应优化系统
    input_optimizer_init();

    // 检查渲染器类型
    if (g_render_opt->is_gpu_supported) {
        SDL_Log("GPU硬件加速支持");
    } else {
        SDL_Log("使用CPU软件渲染");
    }

    // 打印配置
    render_optimizer_print_config(g_render_opt);
    input_optimizer_print_stats();

    // 初始化视口管理器（非移动端）
    if (!g_engine->is_mobile) {
        viewport_manager_init(g_world);
        g_engine->multi_window_enabled = true;
    }
    
    SDL_Log("引擎初始化完成");
    return true;
}

// ==================== 引擎清理 ====================
void engine_cleanup(void) {
    if (!g_engine) return;
    
    // 清理视口管理器
    if (!g_engine->is_mobile) {
        viewport_manager_shutdown();
    }
    
    // 清理3D世界
    if (g_world) {
        world3d_destroy(g_world);
        g_world = NULL;
    }

    // 清理渲染优化系统
    if (g_render_opt) {
        render_optimizer_destroy(g_render_opt);
        g_render_opt = NULL;
    }

    // 清理输入响应优化系统
    if (g_input_opt) {
        input_optimizer_cleanup();
        g_input_opt = NULL;
    }

    // 清理节点
    for (int i = 0; i < g_engine->node_count; i++) {
        if (g_engine->nodes[i]) free(g_engine->nodes[i]);
    }

    // 清理场景
    if (g_engine->current_scene && g_engine->current_scene->cleanup) {
        g_engine->current_scene->cleanup(g_engine->current_scene);
    }

    // SDL清理
    if (g_engine->font) TTF_CloseFont(g_engine->font);
    if (g_engine->renderer) SDL_DestroyRenderer(g_engine->renderer);
    if (g_engine->window) SDL_DestroyWindow(g_engine->window);

    TTF_Quit();
    SDL_Quit();

    free(g_engine);
    g_engine = NULL;
}

// ==================== 引擎退出 ====================
void engine_quit(void) {
    g_engine->running = false;
}

// ==================== 主循环 ====================
void engine_run(void) {
    while (g_engine->running) {
        // 计算delta time
        uint32_t current_time = get_time_ms();
        g_engine->delta_time = (current_time - g_engine->last_frame) / 1000.0f;
        g_engine->last_frame = current_time;
        g_engine->total_play_time += g_engine->delta_time;
        
        // 处理事件
        SDL_Event event;
        g_engine->mouse_pressed = false;
        g_engine->mouse_released = false;
        
        while (SDL_PollEvent(&event)) {
            // ==================== 脱离模式触发检测 ====================
            // 电脑端：Ctrl键状态
            if (event.type == SDL_EVENT_KEY_DOWN && event.key.key == SDLK_LCTRL) {
                g_engine->detach_held = true;
            }
            if (event.type == SDL_EVENT_KEY_UP && event.key.key == SDLK_LCTRL) {
                g_engine->detach_held = false;
                // 如果在脱离模式中，退出
                if (g_engine->in_detach_mode) {
                    g_engine->in_detach_mode = false;
                    engine_record_memory(MEM_DIALOG, -1, -1, "detach_exit_ctrl");
                }
            }
            
            // 鼠标中键
            if (event.type == SDL_EVENT_MOUSE_BUTTON_DOWN && event.button.button == SDL_BUTTON_MIDDLE) {
                g_engine->middle_mouse_held = true;
                // Ctrl + 中键 = 进入脱离模式
                if (g_engine->detach_held) {
                    g_engine->in_detach_mode = true;
                    g_engine->detach_trigger_method = 0; // keyboard
                    engine_record_memory(MEM_DIALOG, -1, -1, "detach_enter");
                }
            }
            if (event.type == SDL_EVENT_MOUSE_BUTTON_UP && event.button.button == SDL_BUTTON_MIDDLE) {
                g_engine->middle_mouse_held = false;
                // 松开中键，如果在脱离模式中则退出
                if (g_engine->in_detach_mode && !g_engine->detach_held) {
                    g_engine->in_detach_mode = false;
                }
            }
            
            // ==================== 触摸事件（手机端）====================
            if (event.type == SDL_EVENT_FINGER_DOWN) {
                g_engine->touch_count++;
                // 三指长按检测
                if (g_engine->touch_count >= 3) {
                    g_engine->three_finger_timer = 0;
                }
            }
            if (event.type == SDL_EVENT_FINGER_UP) {
                g_engine->touch_count--;
                if (g_engine->touch_count < 3) {
                    g_engine->three_finger_timer = 0;
                }
            }
            
            if (g_engine->next_scene != NULL && g_engine->next_scene != g_engine->current_scene) {
            // 清理当前场景
            if (g_engine->current_scene && g_engine->current_scene->cleanup) {
                g_engine->current_scene->cleanup(g_engine->current_scene);
            }
            // 切换
            g_engine->current_scene = g_engine->next_scene;
            g_engine->next_scene = NULL;
            // 初始化新场景
            if (g_engine->current_scene && !g_engine->current_scene->initialized && g_engine->current_scene->init) {
                g_engine->current_scene->init(g_engine->current_scene);
                g_engine->current_scene->initialized = true;
            }}
            // ==================== 主事件处理 ====================
            switch (event.type) {
                case SDL_EVENT_QUIT:
                    // 多窗口：如果还有其他窗口打开，不退出
                    if (g_viewports && g_viewports->viewport_count > 1) {
                        // 只关闭当前窗口
                        // TODO: 关闭当前视口
                    } else {
                        engine_quit();
                    }
                    break;
                    
                case SDL_EVENT_MOUSE_MOTION:
                    // 应用屏幕缩放转换坐标
                    {
                        float scale = g_engine->screen_scale;
                        float offset_x = g_engine->screen_offset.x;
                        float offset_y = g_engine->screen_offset.y;
                        
                        // 转换到游戏坐标系
                        float game_x = (event.motion.x - offset_x) / scale;
                        float game_y = (event.motion.y - offset_y) / scale;
                        
                        g_engine->mouse_pos = (Vec2){game_x, game_y};
                        g_engine->mouse_world_pos = (Vec2){
                            (game_x - WINDOW_WIDTH/2) / g_engine->view_zoom + g_engine->view_offset.x + WINDOW_WIDTH/2,
                            (game_y - WINDOW_HEIGHT/2) / g_engine->view_zoom + g_engine->view_offset.y + WINDOW_HEIGHT/2
                        };
                    }
                    
                    // 脱离模式：鼠标拖动旋转
                    if (g_engine->in_detach_mode && g_engine->mouse_down) {
                        // 左键拖动 = 旋转
                        // 这个需要在场景中处理
                    }
                    break;
                    
                case SDL_EVENT_MOUSE_BUTTON_DOWN:
                    if (event.button.button == SDL_BUTTON_LEFT) {
                        g_engine->mouse_down = true;
                        g_engine->mouse_pressed = true;
                    }
                    // 右键在脱离模式中用于平移
                    break;
                    
                case SDL_EVENT_MOUSE_BUTTON_UP:
                    if (event.button.button == SDL_BUTTON_LEFT) {
                        g_engine->mouse_down = false;
                        g_engine->mouse_released = true;
                    }
                    break;
                    
                case SDL_EVENT_MOUSE_WHEEL:
                    // 脱离模式：滚轮缩放
                    if (g_engine->in_detach_mode) {
                        // 传递给场景处理
                    }
                    break;
                    
                case SDL_EVENT_KEY_DOWN:
                    // ESC退出脱离模式
                    if (event.key.key == SDLK_ESCAPE) {
                        if (g_engine->in_detach_mode) {
                            g_engine->in_detach_mode = false;
                            engine_record_memory(MEM_DIALOG, -1, -1, "detach_exit_esc");
                        } else if (g_engine->in_dialog) {
                            engine_close_dialog();
                        } else {
                            engine_quit();
                        }
                    }
                    
                    // Ctrl+N：新建窗口
                    if (event.key.key == SDLK_N && g_engine->detach_held) {
                        if (!g_engine->is_mobile && g_viewports) {
                            viewport_shortcut_new();
                        }
                    }
                    
                    // Ctrl+Shift+N：新建并排列
                    if (event.key.key == SDLK_N && 
                        g_engine->detach_held && 
                        (event.key.mod & SDL_KMOD_SHIFT)) {
                        if (!g_engine->is_mobile && g_viewports) {
                            viewport_shortcut_new_arranged();
                        }
                    }
                    
                    // Ctrl+W：关闭当前窗口
                    if (event.key.key == SDLK_W && g_engine->detach_held) {
                        if (!g_engine->is_mobile && g_viewports) {
                            viewport_shortcut_close_current();
                        }
                    }
                    break;
                    
                case SDL_EVENT_WINDOW_MOVED:
                    // 窗口拖动时检测Ctrl
                    if (g_engine->detach_held && !g_engine->in_detach_mode) {
                        // Ctrl + 拖动窗口 = 进入脱离模式
                        g_engine->in_detach_mode = true;
                        g_engine->detach_trigger_method = 1; // drag
                        engine_record_memory(MEM_DIALOG, -1, -1, "detach_enter_drag");
                    }
                    break;
            }
            
        // 传递给场景
        if (g_engine->current_scene && g_engine->current_scene->handle_event) {
            g_engine->current_scene->handle_event(g_engine->current_scene, &event);
        }
    }

    // 三指长按计时（手机端脱离模式）
    if (g_engine->touch_count >= 3) {
        g_engine->three_finger_timer += g_engine->delta_time;
        if (g_engine->three_finger_timer >= 1.0f && !g_engine->in_detach_mode) {
            g_engine->in_detach_mode = true;
            g_engine->detach_trigger_method = 2; // touch
            engine_record_memory(MEM_DIALOG, -1, -1, "detach_enter_touch");
        }
    }

    // 更新视口管理器（多窗口）
    if (!g_engine->is_mobile && g_viewports) {
        viewport_manager_update(g_engine->delta_time);
    }

    // 更新场景
    if (g_engine->current_scene && g_engine->current_scene->update) {
        g_engine->current_scene->update(g_engine->current_scene, g_engine->delta_time);
    }

            // 渲染优化系统：开始帧
            render_optimizer_begin_frame(g_render_opt);

            // 更新帧率和统计
            render_optimizer_update(g_render_opt, g_engine->delta_time);

            // 渲染背景和雾效
            SDL_SetRenderDrawColor(g_engine->renderer,
                COLOR_BG.r, COLOR_BG.g, COLOR_BG.b, COLOR_BG.a);
            SDL_RenderClear(g_engine->renderer);

            // 绘制雾效（反渲染风格）
            render_optimizer_draw_fog(g_render_opt, g_engine->renderer, g_engine->delta_time);

        // 脱离模式渲染：3D世界
        if (g_engine->in_detach_mode && g_world) {
            Rect viewport_rect = {0, 0, WINDOW_WIDTH, WINDOW_HEIGHT};
            // 使用临时脱离模式状态
            static DetachMode temp_detach;

            static bool detach_initialized = false;
            if (!detach_initialized) {
                detach_init(&temp_detach);
                detach_initialized = true;
            }
            detach_update(&temp_detach, g_engine->delta_time);
            render_world_3d(g_world, &temp_detach, viewport_rect);
        } else {
            // 正常渲染场景
            if (g_engine->current_scene && g_engine->current_scene->render) {
                g_engine->current_scene->render(g_engine->current_scene);
            }
        }

        // 渲染连线（批处理）
        if (g_engine->connecting_from >= 0) {
            Node* from = engine_get_node(g_engine->connecting_from);
            if (from) {
                render_pixel_line(from->position, g_engine->connect_end, COLOR_LINE);
            }
        }

        // 渲染对话
        // TODO: dialog_render();

        // 渲染优化系统：结束帧
        render_optimizer_end_frame(g_render_opt);

        SDL_RenderPresent(g_engine->renderer);
        
        // 帧率控制
        uint32_t elapsed = get_time_ms() - current_time;
        if (elapsed < FRAME_TIME) {
            SDL_Delay(FRAME_TIME - elapsed);
        }
    }
}

// ==================== 场景管理 ====================
void engine_set_scene(Scene* scene) {
    g_engine->next_scene = scene;
}

Scene* engine_create_scene(const char* name,
    SceneInitFunc init,
    SceneUpdateFunc update,
    SceneRenderFunc render,
    SceneEventFunc handle_event,
    SceneCleanupFunc cleanup)
{
    Scene* scene = (Scene*)calloc(1, sizeof(Scene));
    strncpy(scene->name, name, MAX_SCENE_NAME - 1);
    scene->init = init;
    scene->update = update;
    scene->render = render;
    scene->handle_event = handle_event;
    scene->cleanup = cleanup;
    return scene;
}

// ==================== 节点操作 ====================
Node* engine_create_node(Vec2 pos, NodeType type) {
    if (g_engine->node_count >= MAX_NODES) return NULL;
    
    Node* node = (Node*)calloc(1, sizeof(Node));
    node->id = g_engine->node_count;
    node->position = pos;
    node->target_position = pos;
    node->radius = 8.0f;
    node->type = type;
    node->visible = true;
    node->draggable = true;
    
    switch (type) {
        case NODE_HEART: node->color = COLOR_HEART; break;
        case NODE_HIDDEN: node->color = COLOR_TEXT_DIM; break;
        default: node->color = COLOR_NODE; break;
    }
    
    g_engine->nodes[g_engine->node_count++] = node;
    return node;
}

void engine_remove_node(int id) {
    if (id < 0 || id >= g_engine->node_count) return;
    if (!g_engine->nodes[id]) return;   // 已经删除过

    // 1. 删除与该节点相关的所有连接线
    for (int i = g_engine->connection_count - 1; i >= 0; i--) {
        Connection* conn = &g_engine->connections[i];
        if (conn->node_a == id || conn->node_b == id) {
            engine_remove_connection(conn->id);
        }
    }

    // 2. 释放该节点内存
    free(g_engine->nodes[id]);

    // 3. 如果删除的不是最后一个节点，将最后一个节点移到当前位置
    int last_id = g_engine->node_count - 1;
    if (id != last_id) {
        g_engine->nodes[id] = g_engine->nodes[last_id];
        // 更新被移动节点的 id 字段（因为外界可能通过 id 引用）
        if (g_engine->nodes[id]) {
            g_engine->nodes[id]->id = id;
        }
        // 更新所有连接线中指向旧 last_id 的引用
        for (int i = 0; i < g_engine->connection_count; i++) {
            if (g_engine->connections[i].node_a == last_id)
                g_engine->connections[i].node_a = id;
            if (g_engine->connections[i].node_b == last_id)
                g_engine->connections[i].node_b = id;
        }
        // 如果当前拖拽的节点是 last_id，也需要更新
        if (g_engine->dragging_node == last_id)
            g_engine->dragging_node = id;
        if (g_engine->connecting_from == last_id)
            g_engine->connecting_from = id;
    }

    // 4. 减少节点计数，并将最后一个位置置空（可选）
    g_engine->node_count--;
    g_engine->nodes[g_engine->node_count] = NULL;  // 安全起见
}

Node* engine_get_node(int id) {
    if (id < 0 || id >= g_engine->node_count) return NULL;
    return g_engine->nodes[id];
}

Node* engine_get_node_at(Vec2 pos, float radius) {
    for (int i = 0; i < g_engine->node_count; i++) {
        Node* n = g_engine->nodes[i];
        if (n && n->visible && vec2_distance(pos, n->position) < n->radius + radius) {
            return n;
        }
    }
    return NULL;
}

void engine_connect_nodes(int node_a, int node_b) {
    if (node_a < 0 || node_b < 0) return;
    if (engine_nodes_connected(node_a, node_b)) return;
    
    engine_create_connection(node_a, node_b);
    
    g_engine->nodes[node_a]->connected = true;
    g_engine->nodes[node_b]->connected = true;
    g_engine->total_connections++;
    
    // 记录记忆
    engine_record_memory(MEM_CONNECT, node_a, node_b, "");
}

bool engine_nodes_connected(int node_a, int node_b) {
    for (int i = 0; i < g_engine->connection_count; i++) {
        Connection* c = &g_engine->connections[i];
        if ((c->node_a == node_a && c->node_b == node_b) ||
            (c->node_a == node_b && c->node_b == node_a)) {
            return true;
        }
    }
    return false;
}

// ==================== 连接线操作 ====================
Connection* engine_create_connection(int node_a, int node_b) {
    if (g_engine->connection_count >= MAX_CONNECTIONS) return NULL;
    
    Connection* c = &g_engine->connections[g_engine->connection_count++];
    c->id = g_engine->connection_count - 1;
    c->node_a = node_a;
    c->node_b = node_b;
    c->color = COLOR_LINE;
    c->thickness = 2.0f;
    c->active = true;
    c->glowing = false;
    c->glow_phase = 0.0f;
    
    return c;
}

void engine_remove_connection(int id) {
    if (id < 0 || id >= g_engine->connection_count) return;
    g_engine->connections[id].active = false;
}

// ==================== 对话系统 ====================
void engine_show_dialog(const char* speaker, const char* text) {
    Dialog* d = &g_engine->current_dialog;
    strncpy(d->speaker, speaker, 63);
    strncpy(d->text, text, MAX_TEXT_LENGTH - 1);
    d->has_options = false;
    d->waiting_for_input = true;
    d->typewriter_pos = 0;
    g_engine->in_dialog = true;
    g_engine->dialog_box_visible = true;
}

void engine_show_dialog_with_options(const char* speaker, const char* text,
    const char** options, int count)
{
    Dialog* d = &g_engine->current_dialog;
    strncpy(d->speaker, speaker, 63);
    strncpy(d->text, text, MAX_TEXT_LENGTH - 1);
    d->option_count = count < MAX_DIALOG_OPTIONS ? count : MAX_DIALOG_OPTIONS;
    for (int i = 0; i < d->option_count; i++) {
        strncpy(d->options[i], options[i], 255);
    }
    d->has_options = true;
    d->selected_option = 0;
    d->waiting_for_input = true;
    d->typewriter_pos = 0;
    g_engine->in_dialog = true;
    g_engine->dialog_box_visible = true;
}

void engine_advance_dialog(void) {
    if (!g_engine->in_dialog) return;
    
    Dialog* d = &g_engine->current_dialog;
    
    // 打字机效果未完成时，加速显示
    if (d->typewriter_pos < strlen(d->text)) {
        d->typewriter_pos = strlen(d->text);
        return;
    }
    
    // 如果有选项且还没选择
    if (d->has_options && d->waiting_for_input) {
        return;
    }
    
    engine_close_dialog();
}

void engine_close_dialog(void) {
    g_engine->in_dialog = false;
    g_engine->dialog_box_visible = false;
}

// ==================== 世界记忆 ====================
void engine_record_memory(MemoryType type, int entity_id, int target_id, const char* data) {
    if (g_engine->memory_count >= 4096) return;
    
    Memory* m = &g_engine->memories[g_engine->memory_count++];
    m->type = type;
    m->timestamp = get_time_ms();
    m->entity_id = entity_id;
    m->target_id = target_id;
    if (data) strncpy(m->data, data, 255);
}

Memory* engine_get_recent_memory(MemoryType type) {
    for (int i = g_engine->memory_count - 1; i >= 0; i--) {
        if (g_engine->memories[i].type == type) {
            return &g_engine->memories[i];
        }
    }
    return NULL;
}

// ==================== 渲染函数（直接渲染到renderer）====================
void render_pixel_point(Vec2 pos, Color color) {
    SDL_SetRenderDrawColor(g_engine->renderer, color.r, color.g, color.b, color.a);
    SDL_FRect rect = {pos.x, pos.y, PIXEL_SIZE, PIXEL_SIZE};
    SDL_RenderFillRect(g_engine->renderer, &rect);
}

void render_pixel_line(Vec2 a, Vec2 b, Color color) {
    SDL_SetRenderDrawColor(g_engine->renderer, color.r, color.g, color.b, color.a);
    SDL_RenderLine(g_engine->renderer, a.x, a.y, b.x, b.y);
}

void render_pixel_rect(Rect rect, Color color, bool filled) {
    SDL_SetRenderDrawColor(g_engine->renderer, color.r, color.g, color.b, color.a);
    SDL_FRect frect = {(float)rect.x, (float)rect.y, (float)rect.w, (float)rect.h};
    if (filled) {
        SDL_RenderFillRect(g_engine->renderer, &frect);
    } else {
        SDL_RenderRect(g_engine->renderer, &frect);
    }
}

void render_pixel_circle(Vec2 center, float radius, Color color, bool filled) {
    SDL_SetRenderDrawColor(g_engine->renderer, color.r, color.g, color.b, color.a);
    
    int cx = (int)center.x;
    int cy = (int)center.y;
    int r = (int)radius;
    
    if (filled) {
        // 填充圆：绘制水平线段
        for (int y = -r; y <= r; y++) {
            int width = (int)sqrtf(r * r - y * y);
            SDL_RenderLine(g_engine->renderer, cx - width, cy + y, cx + width, cy + y);
        }
    } else {
        // 空心圆：使用中点圆算法绘制轮廓点
        int x = r, y = 0;
        int d = 1 - r;
        
        while (x >= y) {
            // 绘制八个对称点
            SDL_RenderPoint(g_engine->renderer, cx + x, cy + y);
            SDL_RenderPoint(g_engine->renderer, cx - x, cy + y);
            SDL_RenderPoint(g_engine->renderer, cx + x, cy - y);
            SDL_RenderPoint(g_engine->renderer, cx - x, cy - y);
            SDL_RenderPoint(g_engine->renderer, cx + y, cy + x);
            SDL_RenderPoint(g_engine->renderer, cx - y, cy + x);
            SDL_RenderPoint(g_engine->renderer, cx + y, cy - x);
            SDL_RenderPoint(g_engine->renderer, cx - y, cy - x);
            
            y++;
            if (d < 0) {
                d += 2 * y + 1;
            } else {
                x--;
                d += 2 * (y - x) + 1;
            }
        }
    }
}

void render_text(const char* text, Vec2 pos, Color color, int size) {
    if (!g_engine->font) {
        // 简单像素文字渲染
        // TODO: 实现位图字体
        return;
    }
    
    SDL_Color sdl_color = {color.r, color.g, color.b, color.a};
    SDL_Surface* surface = TTF_RenderText_Blended(g_engine->font, text, 0, sdl_color);
    if (!surface) return;
    
    SDL_Texture* texture = SDL_CreateTextureFromSurface(g_engine->renderer, surface);
    if (!texture) {
        SDL_DestroySurface(surface);
        return;
    }
    
    // SDL3 逻辑渲染会自动缩放
    SDL_FRect dst = {
        pos.x, pos.y,
        (float)surface->w, (float)surface->h
    };
    SDL_RenderTexture(g_engine->renderer, texture, NULL, &dst);
    
    SDL_DestroyTexture(texture);
    SDL_DestroySurface(surface);
}

void render_text_wrapped(const char* text, Rect bounds, Color color, int size) {
    if (!g_engine->font) return;
    
    SDL_Color sdl_color = {color.r, color.g, color.b, color.a};
    SDL_Surface* surface = TTF_RenderText_Blended_Wrapped(
        g_engine->font, text, 0, sdl_color, bounds.w);
    if (!surface) return;
    
    SDL_Texture* texture = SDL_CreateTextureFromSurface(g_engine->renderer, surface);
    if (!texture) {
        SDL_DestroySurface(surface);
        return;
    }
    
    // SDL3 逻辑渲染会自动缩放
    SDL_FRect dst = {
        bounds.x, bounds.y,
        (float)surface->w, (float)surface->h
    };
    SDL_RenderTexture(g_engine->renderer, texture, NULL, &dst);
    
    SDL_DestroyTexture(texture);
    SDL_DestroySurface(surface);
}
