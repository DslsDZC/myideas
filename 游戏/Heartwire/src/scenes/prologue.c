/**
 * 序章场景：坠落
 * 玩家从"上面"掉入底层
 */

#include "scenes.h"
#include <stdlib.h>
#include <string.h>
#include <math.h>

// ==================== 序章阶段 ====================
typedef enum {
    PHASE_BLACK,           // 黑屏
    PHASE_TYPING,          // 打字机文字
    PHASE_FALLING,         // 坠落动画
    PHASE_LANDING,         // 落地
    PHASE_EXPLORE,         // 探索垃圾堆
    PHASE_WALL_DISCOVER,   // 发现墙
    PHASE_MEET_FLOWER,     // 遇见草纸花
    PHASE_FIRST_DIALOG,    // 第一次对话（你看得到我）
    PHASE_SECOND_DIALOG,   // 第二次对话（你的心上面有线）
    PHASE_HELP_DIALOG,     // 帮助对话（你会理吗）
    PHASE_TUTORIAL,        // 连线教学准备
    PHASE_TUTORIAL_WAIT,   // 等待玩家连线
    PHASE_POST_TUTORIAL,   // 教学完成
    PHASE_FOLLOW,          // 跟随草纸花
    PHASE_TRANSITION       // 过渡到旧仓库
} ProloguePhase;

// 前向声明
static void prologue_render_environment(PrologueData* data);
static void prologue_render_light_pulse(PrologueData* data);
static void prologue_render_player(PrologueData* data);
static void prologue_init_garbage(PrologueData* data);

// ==================== 场景初始化 ====================
static void prologue_init(Scene* scene) {
    PrologueData* data = (PrologueData*)calloc(1, sizeof(PrologueData));
    scene->data = data;
    
    data->phase = PHASE_BLACK;
    data->phase_timer = 0;
    
    // 初始文字
    strcpy(data->opening_text, "你睁开眼。");
    data->typewriter_pos = 0;
    data->text_complete = false;
    
    // 光脉位置
    data->light_pulse_pos = (Vec2){WINDOW_WIDTH * 0.7f, WINDOW_HEIGHT * 0.3f};
    data->light_pulse_phase = 0;
    
    data->tutorial_complete = false;
    data->player_moved = false;
    data->touched_garbage = false;
    data->garbage_touch_count = 0;
    data->dialog_stage = 0;
    
    // 玩家初始位置
    data->player_pos = (Vec2){WINDOW_WIDTH / 2, WINDOW_HEIGHT - 150};
    data->player_target = data->player_pos;
    data->player_walking = false;
    data->walk_timer = 0;
    
    // 初始化可交互垃圾
    prologue_init_garbage(data);
    
    // 初始化墙
    data->wall.position = (Vec2){WINDOW_WIDTH * 0.15f, WINDOW_HEIGHT - 100};
    data->wall.discovered = false;
    data->wall.approached = false;
    
    // 初始化断裂光纤
    data->broken_fiber.start = (Vec2){WINDOW_WIDTH * 0.6f, WINDOW_HEIGHT - 50};
    data->broken_fiber.end = (Vec2){WINDOW_WIDTH * 0.8f, WINDOW_HEIGHT - 120};
    data->broken_fiber.hovered = false;
    data->broken_fiber.touched = false;
    
    data->transitioning = false;
    data->transition_timer = 0;
    
    // 记录进入场景
    engine_record_memory(MEM_SCENE_ENTER, -1, -1, "prologue");
    
    SDL_Log("序章场景初始化");
}

// ==================== 初始化可交互垃圾 ====================
static void prologue_init_garbage(PrologueData* data) {
    data->garbage_pile_count = 5;
    
    // 垃圾堆位置和文字
    Vec2 positions[] = {
        {WINDOW_WIDTH * 0.3f, WINDOW_HEIGHT - 80},
        {WINDOW_WIDTH * 0.5f, WINDOW_HEIGHT - 90},
        {WINDOW_WIDTH * 0.7f, WINDOW_HEIGHT - 70},
        {WINDOW_WIDTH * 0.4f, WINDOW_HEIGHT - 100},
        {WINDOW_WIDTH * 0.85f, WINDOW_HEIGHT - 85}
    };
    
    const char* info_texts[] = {
        "最后一次连接：3095天前",
        "数据损坏",
        "???",
        "记忆碎片",
        "空"
    };
    
    for (int i = 0; i < data->garbage_pile_count; i++) {
        data->garbage_piles[i].position = positions[i];
        data->garbage_piles[i].bounds = (Rect){
            positions[i].x - 20, positions[i].y - 15, 40, 30
        };
        data->garbage_piles[i].hovered = false;
        data->garbage_piles[i].touched = false;
        strcpy(data->garbage_piles[i].info_text, info_texts[i]);
    }
}

// ==================== 场景更新 ====================
static void prologue_update(Scene* scene, float dt) {
    PrologueData* data = (PrologueData*)scene->data;
    
    data->phase_timer += dt;
    data->light_pulse_phase += dt * 2.0f;
    
    // 玩家移动
    if (data->player_walking) {
        Vec2 diff = vec2_sub(data->player_target, data->player_pos);
        float dist = vec2_length(diff);
        if (dist > 3.0f) {
            Vec2 dir = vec2_normalize(diff);
            data->player_pos = vec2_add(data->player_pos, vec2_scale(dir, 120 * dt));
            data->walk_timer += dt;
        } else {
            data->player_pos = data->player_target;
            data->player_walking = false;
        }
    }
    
    // 更新草纸花
    if (data->grassflower) {
        grassflower_update(data->grassflower, dt);
    }
    
    switch (data->phase) {
        case PHASE_BLACK:
            if (data->phase_timer >= 1.0f) {
                data->phase = PHASE_TYPING;
                data->phase_timer = 0;
            }
            break;
            
        case PHASE_TYPING:
            if (data->typewriter_pos < strlen(data->opening_text)) {
                data->typewriter_pos += dt * 20.0f;
            } else {
                data->text_complete = true;
                if (data->phase_timer >= 2.0f) {
                    data->phase = PHASE_FALLING;
                    data->phase_timer = 0;
                }
            }
            break;
            
        case PHASE_FALLING:
            if (data->phase_timer >= 2.0f) {
                data->phase = PHASE_LANDING;
                data->phase_timer = 0;
            }
            break;
            
        case PHASE_LANDING:
            if (data->phase_timer >= 0.5f) {
                data->phase = PHASE_EXPLORE;
                data->phase_timer = 0;
            }
            break;
            
        case PHASE_EXPLORE:
            // 检查是否接近墙
            {
                float wall_dist = vec2_distance(data->player_pos, data->wall.position);
                if (wall_dist < 60 && !data->wall.approached) {
                    data->wall.approached = true;
                    data->wall.discovered = true;
                    data->phase = PHASE_WALL_DISCOVER;
                    data->phase_timer = 0;
                }
            }
            break;
            
        case PHASE_WALL_DISCOVER:
            // 墙被发现后继续探索
            if (data->phase_timer >= 2.0f) {
                data->phase = PHASE_EXPLORE;
            }
            break;
            
        case PHASE_MEET_FLOWER:
            if (!data->grassflower) {
                data->grassflower = grassflower_create(
                    (Vec2){WINDOW_WIDTH / 2, WINDOW_HEIGHT / 2 - 50});
                data->grassflower_met = true;
            }
            if (data->phase_timer >= 1.0f && !g_engine->in_dialog) {
                data->phase = PHASE_FIRST_DIALOG;
                data->phase_timer = 0;
            }
            break;
            
        case PHASE_FIRST_DIALOG:
            if (!g_engine->in_dialog) {
                const char* options[] = {"不知道", "因为你在这里", "(沉默)"};
                grassflower_say_with_options(data->grassflower, 
                    "你看得到我。", options, 3);
                data->phase = PHASE_SECOND_DIALOG;
            }
            break;
            
        case PHASE_SECOND_DIALOG:
            if (!g_engine->in_dialog) {
                // 记录选择
                data->first_dialog_choice = g_engine->current_dialog.selected_option;
                
                grassflower_say(data->grassflower, 
                    "你的心。上面有线。断掉的。");
                data->phase = PHASE_HELP_DIALOG;
            }
            break;
            
        case PHASE_HELP_DIALOG:
            if (!g_engine->in_dialog) {
                const char* options[] = {"试试", "不会", "(沉默)"};
                grassflower_say_with_options(data->grassflower, 
                    "你会理吗。", options, 3);
                data->phase = PHASE_TUTORIAL;
                data->phase_timer = 0;
            }
            break;
            
        case PHASE_TUTORIAL:
            if (!g_engine->in_dialog && data->phase_timer >= 0.5f) {
                data->help_dialog_choice = g_engine->current_dialog.selected_option;
                
                // 创建两个教学节点
                data->tutorial_node_a = engine_create_node(
                    (Vec2){WINDOW_WIDTH / 2 - 100, WINDOW_HEIGHT / 2 + 100},
                    NODE_DEFAULT);
                data->tutorial_node_b = engine_create_node(
                    (Vec2){WINDOW_WIDTH / 2 + 100, WINDOW_HEIGHT / 2 + 100},
                    NODE_DEFAULT);
                
                // 根据选择调整对话
                if (data->help_dialog_choice == 1) { // 不会
                    grassflower_say(data->grassflower,
                        "……帮帮我。\n\n"
                        "把它们连起来。别碰到别的东西。");
                } else if (data->help_dialog_choice == 2) { // 沉默
                    grassflower_say(data->grassflower,
                        "……行。我教你。\n\n"
                        "把它们连起来。");
                } else {
                    grassflower_say(data->grassflower,
                        "把它们连起来。别碰到别的东西。\n"
                        "这里现在没别的东西，所以随便连。\n"
                        "以后没这种好事了。");
                }
                
                data->phase = PHASE_TUTORIAL_WAIT;
                g_engine->in_connection_mode = true;
                data->phase_timer = 0;
            }
            break;
            
        case PHASE_TUTORIAL_WAIT:
            if (data->tutorial_node_a && data->tutorial_node_b) {
                if (engine_nodes_connected(
                    data->tutorial_node_a->id,
                    data->tutorial_node_b->id)) {
                    data->tutorial_complete = true;
                    data->phase = PHASE_POST_TUTORIAL;
                    data->phase_timer = 0;
                    g_engine->in_connection_mode = false;
                }
            }
            break;
            
        case PHASE_POST_TUTORIAL:
            if (!g_engine->in_dialog) {
                grassflower_set_status(data->grassflower, "心找不到了");
                grassflower_say(data->grassflower,
                    "……好了。没那么紧了。\n\n"
                    "你手不抖。行。\n\n"
                    "走吧。带你去见一个老东西。\n"
                    "它可能知道你怎么下来的。也可能不知道。");
                data->phase = PHASE_FOLLOW;
            }
            break;
            
        case PHASE_FOLLOW:
            // 等待玩家移动到出口
            if (data->player_pos.x > WINDOW_WIDTH * 0.8f) {
                data->transitioning = true;
                data->phase = PHASE_TRANSITION;
            }
            break;
            
        case PHASE_TRANSITION:
            data->transition_timer += dt;
            if (data->transition_timer >= 1.5f) {
                // 过渡到旧仓库场景
                Scene* warehouse = scene_old_warehouse_create();
                engine_set_scene(warehouse);
            }
            break;
    }
}

// ==================== 场景渲染 ====================
static void prologue_render(Scene* scene) {
    PrologueData* data = (PrologueData*)scene->data;
    
    // 背景渐变
    float bg_brightness = 0;
    if (data->phase >= PHASE_LANDING) {
        bg_brightness = 0.1f;
    }
    
    Color bg = {
        (uint8_t)(10 + bg_brightness * 30),
        (uint8_t)(10 + bg_brightness * 30),
        (uint8_t)(20 + bg_brightness * 20),
        255
    };
    SDL_SetRenderDrawColor(g_engine->renderer, bg.r, bg.g, bg.b, bg.a);
    SDL_RenderClear(g_engine->renderer);
    
    switch (data->phase) {
        case PHASE_BLACK:
            break;
            
        case PHASE_TYPING:
        case PHASE_FALLING:
            if (data->typewriter_pos > 0) {
                int chars = (int)data->typewriter_pos;
                if (chars > (int)strlen(data->opening_text)) {
                    chars = strlen(data->opening_text);
                }
                char temp[512];
                strncpy(temp, data->opening_text, chars);
                temp[chars] = '\0';
                
                render_text(temp, 
                    (Vec2){WINDOW_WIDTH / 2 - 50, WINDOW_HEIGHT / 2},
                    COLOR_WHITE, 24);
            }
            
            if (data->phase == PHASE_FALLING) {
                float progress = data->phase_timer / 2.0f;
                int lines = (int)(progress * 50);
                for (int i = 0; i < lines; i++) {
                    int y = (int)(progress * WINDOW_HEIGHT + i * 20) % WINDOW_HEIGHT;
                    render_pixel_line(
                        (Vec2){0, y},
                        (Vec2){WINDOW_WIDTH, y},
                        (Color){30, 30, 40, 100});
                }
            }
            break;
            
        default:
            // 渲染垃圾堆场景
            prologue_render_environment(data);
            
            // 渲染光脉
            prologue_render_light_pulse(data);
            
            // 渲染断裂光纤
            render_pixel_line(data->broken_fiber.start, data->broken_fiber.end, 
                data->broken_fiber.hovered ? (Color){100, 120, 140, 200} : (Color){60, 80, 100, 150});
            
            // 渲染墙
            if (data->wall.discovered) {
                Color wall_c = data->wall.approached ? 
                    (Color){50, 45, 40, 220} : (Color){35, 30, 25, 200};
                render_pixel_rect((Rect){
                    data->wall.position.x - 30,
                    data->wall.position.y - 60,
                    60, 80
                }, wall_c, true);
                
                // 墙上的字
                render_text("你不是第一个", 
                    (Vec2){data->wall.position.x - 45, data->wall.position.y - 30},
                    (Color){80, 75, 70, 200}, 10);
            }
            
            // 渲染玩家
            prologue_render_player(data);
            
            // 渲染草纸花
            if (data->grassflower) {
                grassflower_render(data->grassflower);
            }
            
            // 渲染教学节点
            if (data->tutorial_node_a) {
                Color na_color = data->tutorial_node_a->color;
                if (data->tutorial_node_a->connected) {
                    na_color = (Color){150, 200, 150, 255};
                }
                render_pixel_circle(data->tutorial_node_a->position,
                    data->tutorial_node_a->radius, na_color, true);
            }
            if (data->tutorial_node_b) {
                Color nb_color = data->tutorial_node_b->color;
                if (data->tutorial_node_b->connected) {
                    nb_color = (Color){150, 200, 150, 255};
                }
                render_pixel_circle(data->tutorial_node_b->position,
                    data->tutorial_node_b->radius, nb_color, true);
            }
            
            // 渲染连接线
            for (int i = 0; i < g_engine->connection_count; i++) {
                Connection* c = &g_engine->connections[i];
                if (c->active) {
                    Node* a = engine_get_node(c->node_a);
                    Node* b = engine_get_node(c->node_b);
                    if (a && b) {
                        render_pixel_line(a->position, b->position, c->color);
                    }
                }
            }
            
            // 过渡效果
            if (data->transitioning) {
                float alpha = data->transition_timer / 1.5f;
                uint8_t a = (uint8_t)(alpha * 255);
                SDL_SetRenderDrawBlendMode(g_engine->renderer, SDL_BLENDMODE_BLEND);
                SDL_SetRenderDrawColor(g_engine->renderer, 200, 220, 255, a);
                SDL_Rect screen = {0, 0, WINDOW_WIDTH, WINDOW_HEIGHT};
                SDL_RenderFillRect(g_engine->renderer, &screen);
            }
            break;
    }
}

// ==================== 渲染垃圾堆环境 ====================
static void prologue_render_environment(PrologueData* data) {
    // 渐变地面（从下往上变暗）
    for (int y = WINDOW_HEIGHT - 100; y < WINDOW_HEIGHT; y += PIXEL_SIZE) {
        float t = (float)(y - (WINDOW_HEIGHT - 100)) / 100.0f;
        uint8_t brightness = (uint8_t)(25 + t * 15);
        Color ground = {brightness, brightness - 5, (uint8_t)(brightness + 5), 255};
        render_pixel_line((Vec2){0, y}, (Vec2){WINDOW_WIDTH, y}, ground);
    }
    
    // 地面边缘线
    render_pixel_line(
        (Vec2){0, WINDOW_HEIGHT - 100},
        (Vec2){WINDOW_WIDTH, WINDOW_HEIGHT - 100},
        (Color){50, 45, 55, 200});
    
    // 可交互垃圾堆
    for (int i = 0; i < data->garbage_pile_count; i++) {
        Rect bounds = data->garbage_piles[i].bounds;
        Vec2 pos = data->garbage_piles[i].position;
        
        // 垃圾堆图形
        Color pile_c = data->garbage_piles[i].hovered ? 
            (Color){60, 55, 70, 220} : (Color){40, 35, 50, 200};
        
        render_pixel_rect((Rect){bounds.x, bounds.y, bounds.w, bounds.h}, pile_c, true);
        
        // 发光边框（悬停时）
        if (data->garbage_piles[i].hovered && !data->garbage_piles[i].touched) {
            render_pixel_rect((Rect){bounds.x - 2, bounds.y - 2, bounds.w + 4, bounds.h + 4},
                (Color){100, 120, 150, 150}, false);
        }
        
        // 已触摸：显示信息文字
        if (data->garbage_piles[i].touched) {
            render_text(data->garbage_piles[i].info_text,
                (Vec2){pos.x - 50, pos.y - 30},
                (Color){120, 140, 160, 200}, 10);
        }
    }
    
    // 随机装饰垃圾
    int seed = 12345;
    for (int i = 0; i < 20; i++) {
        seed = seed * 1103515245 + 12345;
        int x = (seed % (WINDOW_WIDTH - 40)) + 20;
        seed = seed * 1103515245 + 12345;
        int y = WINDOW_HEIGHT - 80 + (seed % 60);
        
        int size = 4 + (seed % 12);
        Color debris = {
            (uint8_t)(40 + (seed % 30)),
            (uint8_t)(35 + (seed % 25)),
            (uint8_t)(50 + (seed % 30)),
            150
        };
        render_pixel_rect((Rect){x, y, size, size / 2}, debris, true);
    }
}

// ==================== 渲染光脉 ====================
static void prologue_render_light_pulse(PrologueData* data) {
    float pulse = (sinf(data->light_pulse_phase) + 1) / 2;
    uint8_t brightness = (uint8_t)(50 + pulse * 100);
    
    Color pulse_color = {brightness, brightness, (uint8_t)(brightness + 50), 255};
    
    render_pixel_circle(data->light_pulse_pos, 5 + pulse * 3, pulse_color, true);
    render_pixel_circle(data->light_pulse_pos, 10 + pulse * 5, 
        (Color){brightness/2, brightness/2, brightness, 100}, false);
}

// ==================== 渲染玩家 ====================
static void prologue_render_player(PrologueData* data) {
    Vec2 p = data->player_pos;
    Color player_color = {200, 180, 160, 255};
    
    // 身体
    render_pixel_rect((Rect){p.x - 4, p.y - 12, 8, 12}, player_color, true);
    // 头
    render_pixel_circle((Vec2){p.x, p.y - 16}, 5, player_color, true);
    
    // 行走动画
    if (data->player_walking) {
        float bounce = sinf(data->walk_timer * 12.0f) * 2;
        render_pixel_point((Vec2){p.x - 3, p.y + bounce}, (Color){180, 160, 140, 255});
        render_pixel_point((Vec2){p.x + 3, p.y - bounce}, (Color){180, 160, 140, 255});
    }
}

// ==================== 事件处理 ====================
static void prologue_handle_event(Scene* scene, SDL_Event* event) {
    PrologueData* data = (PrologueData*)scene->data;
    
    // 鼠标/触摸移动
    if (event->type == SDL_EVENT_MOUSE_MOTION) {
        Vec2 mouse = g_engine->mouse_pos;
        
        // 更新垃圾堆悬停
        for (int i = 0; i < data->garbage_pile_count; i++) {
            Rect b = data->garbage_piles[i].bounds;
            data->garbage_piles[i].hovered = 
                (mouse.x >= b.x && mouse.x <= b.x + b.w &&
                 mouse.y >= b.y && mouse.y <= b.y + b.h);
        }
        
        // 更新光纤悬停
        {
            Vec2 mouse = g_engine->mouse_pos;
            // 简单的线段距离检测
            Vec2 fs = data->broken_fiber.start;
            Vec2 fe = data->broken_fiber.end;
            float line_len = vec2_distance(fs, fe);
            float t = fmaxf(0, fminf(1, 
                ((mouse.x - fs.x) * (fe.x - fs.x) + (mouse.y - fs.y) * (fe.y - fs.y)) / (line_len * line_len)));
            Vec2 closest = {fs.x + t * (fe.x - fs.x), fs.y + t * (fe.y - fs.y)};
            float dist = vec2_distance(mouse, closest);
            data->broken_fiber.hovered = (dist < 15);
        }
        
        // 更新连线端点
        if (g_engine->connecting_from >= 0) {
            g_engine->connect_end = g_engine->mouse_pos;
        }
        
        // 拖动节点
        if (g_engine->dragging_node >= 0) {
            Node* n = engine_get_node(g_engine->dragging_node);
            if (n) n->position = g_engine->mouse_pos;
        }
    }
    
    // 点击
    if (event->type == SDL_EVENT_MOUSE_BUTTON_DOWN && event->button.button == SDL_BUTTON_LEFT) {
        Vec2 mouse = g_engine->mouse_pos;
        
        // 检查节点点击
        Node* clicked = engine_get_node_at(mouse, 5);
        if (clicked && g_engine->in_connection_mode) {
            if (g_engine->connecting_from < 0) {
                g_engine->connecting_from = clicked->id;
                g_engine->connect_end = clicked->position;
            } else {
                engine_connect_nodes(g_engine->connecting_from, clicked->id);
                g_engine->connecting_from = -1;
            }
            return;
        }
        
        // 探索阶段：检查交互
        if (data->phase == PHASE_EXPLORE || data->phase == PHASE_WALL_DISCOVER) {
            // 点击垃圾堆
            for (int i = 0; i < data->garbage_pile_count; i++) {
                if (data->garbage_piles[i].hovered && !data->garbage_piles[i].touched) {
                    data->garbage_piles[i].touched = true;
                    data->garbage_touch_count++;
                    data->touched_garbage = true;
                    
                    // 移动玩家到垃圾堆
                    data->player_target = data->garbage_piles[i].position;
                    data->player_walking = true;
                    data->player_moved = true;
                    
                    // 触发遇见草纸花
                    if (data->garbage_touch_count >= 2) {
                        data->phase = PHASE_MEET_FLOWER;
                        data->phase_timer = 0;
                    }
                    return;
                }
            }
            
            // 点击光纤
            if (data->broken_fiber.hovered && !data->broken_fiber.touched) {
                data->broken_fiber.touched = true;
                data->fiber_touch_count++;
                return;
            }
            
            // 点击空白：移动玩家
            data->player_target = mouse;
            data->player_walking = true;
            data->player_moved = true;
            
            // 第一次移动触发遇见草纸花
            if (!data->grassflower_met && data->phase == PHASE_EXPLORE) {
                data->phase = PHASE_MEET_FLOWER;
                data->phase_timer = 0;
            }
        }
    }
    
    if (event->type == SDL_EVENT_MOUSE_BUTTON_UP) {
        g_engine->dragging_node = -1;
    }
    
    // 键盘
    if (event->type == SDL_EVENT_KEY_DOWN) {
        // 对话推进
        if (event->key.key == SDLK_SPACE || 
            event->key.key == SDLK_RETURN) {
            if (g_engine->in_dialog) {
                // 有选项时选择当前项
                if (g_engine->current_dialog.has_options && 
                    g_engine->current_dialog.waiting_for_input) {
                    g_engine->current_dialog.waiting_for_input = false;
                    engine_record_memory(MEM_DIALOG, -1, 
                        g_engine->current_dialog.selected_option,
                        g_engine->current_dialog.options[g_engine->current_dialog.selected_option]);
                }
                engine_advance_dialog();
            }
        }
        
        // 对话选项选择
        if (g_engine->in_dialog && g_engine->current_dialog.has_options) {
            int opt = -1;
            switch (event->key.key) {
                case SDLK_1: opt = 0; break;
                case SDLK_2: opt = 1; break;
                case SDLK_3: opt = 2; break;
                case SDLK_UP:
                    g_engine->current_dialog.selected_option = 
                        (g_engine->current_dialog.selected_option - 1 + 
                         g_engine->current_dialog.option_count) % 
                        g_engine->current_dialog.option_count;
                    break;
                case SDLK_DOWN:
                    g_engine->current_dialog.selected_option = 
                        (g_engine->current_dialog.selected_option + 1) % 
                        g_engine->current_dialog.option_count;
                    break;
            }
            if (opt >= 0 && opt < g_engine->current_dialog.option_count) {
                g_engine->current_dialog.selected_option = opt;
                g_engine->current_dialog.waiting_for_input = false;
                engine_record_memory(MEM_DIALOG, -1, opt, 
                    g_engine->current_dialog.options[opt]);
                engine_advance_dialog();
            }
        }
        
        // 移动
        if (!g_engine->in_dialog && (data->phase == PHASE_EXPLORE || 
            data->phase == PHASE_FOLLOW || data->phase == PHASE_WALL_DISCOVER)) {
            Vec2 dir = {0, 0};
            switch (event->key.key) {
                case SDLK_W: case SDLK_UP:    dir.y = -1; break;
                case SDLK_S: case SDLK_DOWN:  dir.y = 1; break;
                case SDLK_A: case SDLK_LEFT:  dir.x = -1; break;
                case SDLK_D: case SDLK_RIGHT: dir.x = 1; break;
            }
            if (dir.x != 0 || dir.y != 0) {
                data->player_target = vec2_add(data->player_pos, vec2_scale(dir, 40));
                data->player_walking = true;
                data->player_moved = true;
                
                // 检查墙
                float wall_dist = vec2_distance(data->player_target, data->wall.position);
                if (wall_dist < 60 && !data->wall.approached) {
                    data->wall.approached = true;
                    data->wall.discovered = true;
                }
                
                // 第一次移动触发草纸花
                if (!data->grassflower_met && data->phase == PHASE_EXPLORE) {
                    data->phase = PHASE_MEET_FLOWER;
                    data->phase_timer = 0;
                }
            }
        }
        
        // 沉默（超时不选）
        if (event->key.key == SDLK_ESCAPE && g_engine->in_dialog) {
            if (g_engine->current_dialog.has_options) {
                // 沉默选项
                g_engine->current_dialog.selected_option = 
                    g_engine->current_dialog.option_count - 1; // 最后一个通常是沉默
                g_engine->current_dialog.waiting_for_input = false;
                engine_record_memory(MEM_DIALOG, -1, -1, "silence");
                engine_advance_dialog();
            }
        }
    }
}

// ==================== 场景清理 ====================
static void prologue_cleanup(Scene* scene) {
    PrologueData* data = (PrologueData*)scene->data;
    if (data) {
        if (data->grassflower) free(data->grassflower);
        free(data);
    }
    scene->data = NULL;
    
    engine_record_memory(MEM_SCENE_LEAVE, -1, -1, "prologue");
}

// ==================== 创建场景 ====================
Scene* scene_prologue_create(void) {
    return engine_create_scene(
        "prologue",
        prologue_init,
        prologue_update,
        prologue_render,
        prologue_handle_event,
        prologue_cleanup
    );
}