/**
 * 设置界面场景
 * 收音机面板 - 旋钮、按键、天线
 */

#include "scenes.h"
#include "ai_agents.h"
#include "config.h"
#include <stdlib.h>
#include <string.h>
#include <math.h>

// ==================== 控件定义 ====================
typedef enum {
    CTRL_MASTER_VOL,    // 大旋钮 - 主音量
    CTRL_SFX_VOL,       // 小旋钮 - 音效音量
    CTRL_MUSIC_TOGGLE,  // 方形按键 - 音乐开关
    CTRL_SENSITIVITY,   // 拨动开关 - 视角灵敏度
    CTRL_LANGUAGE,      // 真空管 - 语言
    CTRL_ANTENNA,       // 天线 - AI开关
    CTRL_RESET,         // 凹槽 - 重置
    CTRL_COUNT
} ControlID;

// ==================== 场景初始化 ====================
static void settings_init(Scene* scene) {
    SettingsData* data = (SettingsData*)calloc(1, sizeof(SettingsData));
    scene->data = data;
    
    // 默认值
    data->volume_master = 0.8f;
    data->volume_sfx = 1.0f;
    data->volume_music = 0.8f;
    data->sensitivity = 1; // 中档
    data->language = 0;    // 中文
    
    // 从配置读取天线状态（是否使用外部声音）
    data->antenna_up = false;
    data->antenna_height = 0;
    if (g_config && g_config->ai.enabled && 
        strcmp(g_config->ai.mode, "external") == 0) {
        data->antenna_up = true;
        data->antenna_height = 1.0f;
    }
    
    data->selected_control = CTRL_MASTER_VOL;
    data->display_timer = 0;
    data->static_noise = 0;
    data->reset_hold_time = 0;
    data->resetting = false;
    data->ai_hint_shown = false;
    
    strcpy(data->display_text, "");
    
    SDL_Log("设置界面初始化");
}

// ==================== 场景更新 ====================
static void settings_update(Scene* scene, float dt) {
    SettingsData* data = (SettingsData*)scene->data;
    
    // 显示文字计时
    if (data->display_timer > 0) {
        data->display_timer -= dt;
        if (data->display_timer <= 0) {
            strcpy(data->display_text, "");
        }
    }
    
    // 天线动画
    if (data->antenna_up && data->antenna_height < 1.0f) {
        data->antenna_height += dt * 2.0f;
        data->static_noise = 0.5f + random_float(0, 0.5f);
    } else if (!data->antenna_up && data->antenna_height > 0) {
        data->antenna_height -= dt * 2.0f;
        if (data->antenna_height < 0) data->antenna_height = 0;
    }
    
    // 杂音效果
    if (data->antenna_height > 0 && data->antenna_height < 1.0f) {
        data->static_noise = 0.3f + random_float(0, 0.4f);
    } else if (data->antenna_height >= 1.0f) {
        data->static_noise = 0.1f + random_float(0, 0.1f);
    } else {
        data->static_noise = 0;
    }
    
    // 重置计时
    if (data->resetting) {
        data->reset_hold_time += dt;
        if (data->reset_hold_time >= 3.0f) {
            // 执行重置
            data->volume_master = 0.8f;
            data->volume_sfx = 1.0f;
            data->volume_music = 0.8f;
            data->sensitivity = 1;
            data->language = 0;
            data->antenna_up = false;  // 关闭天线
            
            // 重置到本地决策层
            if (g_ai_agents) {
                strncpy(g_ai_agents->mode, "local", 15);
            }
            if (g_config) {
                strncpy(g_config->ai.mode, "local", 15);
            }
            
            strcpy(data->display_text, "已重置");
            data->display_timer = 2.0f;
            
            data->resetting = false;
            data->reset_hold_time = 0;
        }
    } else {
        data->reset_hold_time = fmaxf(0, data->reset_hold_time - dt * 2.0f);
    }
}

// ==================== 显示文字 ====================
static void settings_show(SettingsData* data, const char* text) {
    strncpy(data->display_text, text, 63);
    data->display_timer = 2.0f;
}

// ==================== 场景渲染 ====================
static void settings_render(Scene* scene) {
    SettingsData* data = (SettingsData*)scene->data;
    
    // 背景
    SDL_SetRenderDrawColor(g_engine->renderer, 25, 20, 20, 255);
    SDL_RenderClear(g_engine->renderer);
    
    // 收音机主体
    Vec2 radio_pos = {WINDOW_WIDTH / 2, WINDOW_HEIGHT / 2};
    Color radio_body = {70, 60, 50, 240};
    render_pixel_rect((Rect){radio_pos.x - 200, radio_pos.y - 120, 400, 240}, radio_body, true);
    
    // 木纹边框
    Color frame = {50, 40, 30, 255};
    render_pixel_rect((Rect){radio_pos.x - 200, radio_pos.y - 120, 400, 240}, frame, false);
    
    // 面板
    Color panel = {80, 75, 70, 220};
    render_pixel_rect((Rect){radio_pos.x - 180, radio_pos.y - 100, 360, 200}, panel, true);
    
    // 显示窗口（顶部）
    Color display = {20, 25, 20, 200};
    render_pixel_rect((Rect){radio_pos.x - 100, radio_pos.y - 90, 200, 30}, display, true);
    
    // 显示文字
    if (strlen(data->display_text) > 0) {
        Color text_c = {150, 200, 150, 255};
        render_text(data->display_text, 
            (Vec2){radio_pos.x - strlen(data->display_text) * 4, radio_pos.y - 82}, 
            text_c, 14);
    }
    
    // 杂音效果
    if (data->static_noise > 0) {
        for (int i = 0; i < (int)(data->static_noise * 20); i++) {
            int x = radio_pos.x - 95 + random_int(0, 190);
            int y = radio_pos.y - 85 + random_int(0, 20);
            render_pixel_point((Vec2){x, y}, (Color){50 + random_int(0, 100), 60, 50, 100});
        }
    }
    
    // 大旋钮 - 主音量
    {
        Vec2 knob1 = {radio_pos.x - 120, radio_pos.y};
        bool selected = (data->selected_control == CTRL_MASTER_VOL);
        Color knob_c = {50, 45, 40, 255};
        render_pixel_circle(knob1, 30, knob_c, true);
        render_pixel_circle(knob1, 25, (Color){60, 55, 50, 255}, true);
        
        // 旋钮指示
        float angle = -2.35f + data->volume_master * 4.7f; // -135° to +135°
        Vec2 indicator = {
            knob1.x + cosf(angle) * 18,
            knob1.y + sinf(angle) * 18
        };
        render_pixel_circle(indicator, 4, (Color){200, 180, 150, 255}, true);
        
        // 选中高亮
        if (selected) {
            render_pixel_circle(knob1, 32, (Color){120, 140, 180, 150}, false);
        }
    }
    
    // 小旋钮 - 音效音量
    {
        Vec2 knob2 = {radio_pos.x - 50, radio_pos.y + 30};
        bool selected = (data->selected_control == CTRL_SFX_VOL);
        Color knob_c = {50, 45, 40, 255};
        render_pixel_circle(knob2, 20, knob_c, true);
        render_pixel_circle(knob2, 16, (Color){60, 55, 50, 255}, true);
        
        float angle = -2.35f + data->volume_sfx * 4.7f;
        Vec2 indicator = {
            knob2.x + cosf(angle) * 12,
            knob2.y + sinf(angle) * 12
        };
        render_pixel_circle(indicator, 3, (Color){200, 180, 150, 255}, true);
        
        if (selected) {
            render_pixel_circle(knob2, 22, (Color){120, 140, 180, 150}, false);
        }
    }
    
    // 方形按键 - 音乐开关
    {
        Vec2 btn = {radio_pos.x + 20, radio_pos.y + 20};
        bool selected = (data->selected_control == CTRL_MUSIC_TOGGLE);
        bool on = (data->volume_music > 0.5f);
        
        Color btn_c = on ? (Color){80, 100, 80, 255} : (Color){60, 50, 50, 255};
        render_pixel_rect((Rect){btn.x - 20, btn.y - 15, 40, 30}, btn_c, true);
        
        // 指示灯
        Color led = on ? (Color){100, 200, 100, 255} : (Color){80, 60, 60, 255};
        render_pixel_circle((Vec2){btn.x, btn.y - 25}, 4, led, true);
        
        if (selected) {
            render_pixel_rect((Rect){btn.x - 22, btn.y - 17, 44, 34}, 
                (Color){120, 140, 180, 150}, false);
        }
    }
    
    // 拨动开关 - 灵敏度
    {
        Vec2 sw = {radio_pos.x + 80, radio_pos.y - 20};
        bool selected = (data->selected_control == CTRL_SENSITIVITY);
        
        // 开关槽
        render_pixel_rect((Rect){sw.x - 8, sw.y - 25, 16, 50}, (Color){40, 35, 30, 255}, true);
        
        // 开关柄
        float handle_y = sw.y - 15 + data->sensitivity * 15;
        render_pixel_rect((Rect){sw.x - 6, handle_y - 8, 12, 16}, 
            (Color){150, 140, 130, 255}, true);
        
        // 档位标记
        for (int i = 0; i < 3; i++) {
            float mark_y = sw.y - 20 + i * 15;
            Color mark_c = (i == data->sensitivity) ? 
                (Color){180, 200, 180, 255} : (Color){80, 80, 80, 255};
            render_pixel_rect((Rect){sw.x + 12, mark_y - 2, 8, 4}, mark_c, true);
        }
        
        if (selected) {
            render_pixel_rect((Rect){sw.x - 10, sw.y - 27, 20, 54}, 
                (Color){120, 140, 180, 150}, false);
        }
    }
    
    // 真空管 - 语言
    {
        Vec2 tube = {radio_pos.x + 130, radio_pos.y - 30};
        bool selected = (data->selected_control == CTRL_LANGUAGE);
        
        // 玻璃管
        Color glass = {60, 70, 80, 150};
        render_pixel_rect((Rect){tube.x - 10, tube.y - 30, 20, 60}, glass, true);
        
        // 发光
        const char* langs[] = {"中", "EN", "日"};
        Color glow = {180, 120, 80, 200};
        render_pixel_circle((Vec2){tube.x, tube.y}, 8, glow, true);
        
        // 语言文字
        render_text(langs[data->language], (Vec2){tube.x - 4, tube.y - 5}, 
            (Color){255, 200, 150, 255}, 10);
        
        if (selected) {
            render_pixel_rect((Rect){tube.x - 12, tube.y - 32, 24, 64}, 
                (Color){120, 140, 180, 150}, false);
        }
    }
    
    // 天线
    {
        Vec2 ant_base = {radio_pos.x + 160, radio_pos.y - 80};
        bool selected = (data->selected_control == CTRL_ANTENNA);
        
        // 天线座
        render_pixel_rect((Rect){ant_base.x - 5, ant_base.y - 5, 10, 10}, 
            (Color){60, 55, 50, 255}, true);
        
        // 天线杆
        float height = data->antenna_height * 60;
        if (height > 0) {
            render_pixel_line(ant_base, (Vec2){ant_base.x + 10, ant_base.y - height}, 
                (Color){100, 100, 110, 255});
        }
        
        // 天线顶端
        if (data->antenna_height > 0.5f) {
            Color tip = data->antenna_up ? 
                (Color){100, 200, 150, 255} : (Color){80, 80, 90, 255};
            render_pixel_circle((Vec2){ant_base.x + 10, ant_base.y - height}, 4, tip, true);
        }
        
        if (selected) {
            render_pixel_circle((Vec2){ant_base.x + 5, ant_base.y - 30}, 35, 
                (Color){120, 140, 180, 100}, false);
        }
    }
    
    // 重置凹槽
    {
        Vec2 reset = {radio_pos.x - 160, radio_pos.y + 80};
        bool selected = (data->selected_control == CTRL_RESET);
        
        // 凹槽
        Color slot = {30, 25, 20, 255};
        render_pixel_rect((Rect){reset.x - 15, reset.y - 5, 30, 10}, slot, true);
        
        // 重置进度
        if (data->reset_hold_time > 0) {
            float progress = data->reset_hold_time / 3.0f;
            Color progress_c = {200, 100, 80, (uint8_t)(progress * 200)};
            render_pixel_rect((Rect){reset.x - 15, reset.y - 5, (int)(30 * progress), 10}, 
                progress_c, true);
        }
        
        if (selected) {
            render_pixel_rect((Rect){reset.x - 17, reset.y - 7, 34, 14}, 
                (Color){200, 100, 80, 150}, false);
        }
    }
    
    // 返回提示
    Color hint = {100, 100, 110, 180};
    render_text("ESC 返回", (Vec2){WINDOW_WIDTH - 100, WINDOW_HEIGHT - 30}, hint, 12);
}

// ==================== 事件处理 ====================
static void settings_handle_event(Scene* scene, SDL_Event* event) {
    SettingsData* data = (SettingsData*)scene->data;
    
    if (event->type == SDL_EVENT_KEY_DOWN) {
        switch (event->key.key) {
            case SDLK_ESCAPE:
                // 返回主菜单
                {
                    Scene* menu = scene_main_menu_create();
                    engine_set_scene(menu);
                }
                break;
                
            case SDLK_TAB:
                // 切换控件
                data->selected_control = (data->selected_control + 1) % CTRL_COUNT;
                break;
                
            case SDLK_LEFT:
            case SDLK_A:
                // 左调节
                switch (data->selected_control) {
                    case CTRL_MASTER_VOL:
                        data->volume_master = fmaxf(0, data->volume_master - 0.1f);
                        settings_show(data, "音量");
                        break;
                    case CTRL_SFX_VOL:
                        data->volume_sfx = fmaxf(0, data->volume_sfx - 0.1f);
                        settings_show(data, "音效");
                        break;
                    case CTRL_SENSITIVITY:
                        data->sensitivity = fmaxf(0, data->sensitivity - 1);
                        settings_show(data, data->sensitivity == 0 ? "低" : 
                            (data->sensitivity == 1 ? "中" : "高"));
                        break;
                    default:
                        break;
                }
                break;
                
            case SDLK_RIGHT:
            case SDLK_D:
                // 右调节
                switch (data->selected_control) {
                    case CTRL_MASTER_VOL:
                        data->volume_master = fminf(1, data->volume_master + 0.1f);
                        settings_show(data, "音量");
                        break;
                    case CTRL_SFX_VOL:
                        data->volume_sfx = fminf(1, data->volume_sfx + 0.1f);
                        settings_show(data, "音效");
                        break;
                    case CTRL_SENSITIVITY:
                        data->sensitivity = fminf(2, data->sensitivity + 1);
                        settings_show(data, data->sensitivity == 0 ? "低" : 
                            (data->sensitivity == 1 ? "中" : "高"));
                        break;
                    default:
                        break;
                }
                break;
                
            case SDLK_RETURN:
            case SDLK_SPACE:
                // 确认/切换
                switch (data->selected_control) {
                    case CTRL_MUSIC_TOGGLE:
                        data->volume_music = (data->volume_music > 0.5f) ? 0 : 0.8f;
                        settings_show(data, data->volume_music > 0.5f ? "音乐开" : "音乐关");
                        break;
                        
                    case CTRL_LANGUAGE:
                        data->language = (data->language + 1) % 3;
                        const char* langs[] = {"中文", "English", "日本語"};
                        settings_show(data, langs[data->language]);
                        break;
                        
                    case CTRL_ANTENNA:
                        {
                            // 天线开关 = 切换"外部声音"（外部AI决策层）
                            data->antenna_up = !data->antenna_up;
                            
                            if (data->antenna_up) {
                                // 打开天线 = 使用外部AI
                                if (g_ai_agents) {
                                    strncpy(g_ai_agents->mode, "external", 15);
                                    if (g_config) {
                                        strncpy(g_config->ai.mode, "external", 15);
                                    }
                                }
                                settings_show(data, "外部声音：开");
                                SDL_Log("[设置] 切换到外部决策层（AI）");
                            } else {
                                // 关闭天线 = 使用本地规则
                                if (g_ai_agents) {
                                    strncpy(g_ai_agents->mode, "local", 15);
                                    if (g_config) {
                                        strncpy(g_config->ai.mode, "local", 15);
                                    }
                                }
                                settings_show(data, "外部声音：关");
                                SDL_Log("[设置] 切换到本地决策层（规则）");
                            }
                        }
                        break;
                        
                    case CTRL_RESET:
                        data->resetting = true;
                        break;
                        
                    default:
                        break;
                }
                break;
        }
    }
    
    if (event->type == SDL_EVENT_KEY_UP) {
        if (event->key.key == SDLK_RETURN || 
            event->key.key == SDLK_SPACE) {
            if (data->selected_control == CTRL_RESET) {
                data->resetting = false;
            }
        }
    }
    
    // 鼠标点击
    if (event->type == SDL_EVENT_MOUSE_BUTTON_DOWN && event->button.button == SDL_BUTTON_LEFT) {
        Vec2 click = g_engine->mouse_pos;
        Vec2 radio = {WINDOW_WIDTH / 2, WINDOW_HEIGHT / 2};
        
        // 检查点击了哪个控件
        // 大旋钮
        if (vec2_distance(click, (Vec2){radio.x - 120, radio.y}) < 35) {
            data->selected_control = CTRL_MASTER_VOL;
        }
        // 小旋钮
        else if (vec2_distance(click, (Vec2){radio.x - 50, radio.y + 30}) < 25) {
            data->selected_control = CTRL_SFX_VOL;
        }
        // 音乐按键
        else if (click.x >= radio.x && click.x <= radio.x + 40 &&
                 click.y >= radio.y + 5 && click.y <= radio.y + 35) {
            data->volume_music = (data->volume_music > 0.5f) ? 0 : 0.8f;
            settings_show(data, data->volume_music > 0.5f ? "音乐开" : "音乐关");
        }
        // 语言
        else if (click.x >= radio.x + 120 && click.x <= radio.x + 140 &&
                 click.y >= radio.y - 60 && click.y <= radio.y) {
            data->language = (data->language + 1) % 3;
            const char* langs[] = {"中文", "English", "日本語"};
            settings_show(data, langs[data->language]);
        }
        // 天线
        else if (click.x >= radio.x + 150 && click.x <= radio.x + 180 &&
                 click.y >= radio.y - 140 && click.y <= radio.y - 60) {
            // 天线开关 = 切换"外部声音"
            data->antenna_up = !data->antenna_up;
            
            if (data->antenna_up) {
                if (g_ai_agents) {
                    strncpy(g_ai_agents->mode, "external", 15);
                    if (g_config) {
                        strncpy(g_config->ai.mode, "external", 15);
                    }
                }
                settings_show(data, "外部声音：开");
            } else {
                if (g_ai_agents) {
                    strncpy(g_ai_agents->mode, "local", 15);
                    if (g_config) {
                        strncpy(g_config->ai.mode, "local", 15);
                    }
                }
                settings_show(data, "外部声音：关");
            }
        }
    }
}

// ==================== 场景清理 ====================
static void settings_cleanup(Scene* scene) {
    SettingsData* data = (SettingsData*)scene->data;
    if (data) free(data);
    scene->data = NULL;
}

// ==================== 创建场景 ====================
Scene* scene_settings_create(void) {
    return engine_create_scene(
        "settings",
        settings_init,
        settings_update,
        settings_render,
        settings_handle_event,
        settings_cleanup
    );
}
