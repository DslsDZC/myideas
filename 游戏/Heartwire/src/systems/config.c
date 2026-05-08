/**
 * 配置系统实现
 */

#include "config.h"
#include <stdlib.h>
#include <string.h>
#include <stdio.h>

// 全局配置
Config* g_config = NULL;

// 默认值
void config_set_defaults(void) {
    if (!g_config) return;
    
    Config* c = g_config;
    
    // Game
    strcpy(c->game.name, "心之连结");
    strcpy(c->game.name_en, "Heartwire");
    strcpy(c->game.version, "0.1.0");
    c->game.target_fps = 60;
    c->game.pixel_size = 4;
    
    // Display
    c->display.window_width = 1280;
    c->display.window_height = 720;
    c->display.fullscreen = false;
    c->display.vsync = true;
    c->display.render_scale = 1.0f;
    
    // Audio
    c->audio.master_volume = 0.8f;
    c->audio.music_volume = 0.8f;
    c->audio.sfx_volume = 1.0f;
    c->audio.ambient_volume = 0.5f;
    
    // Input
    c->input.sensitivity = 1.0f;
    c->input.touch_sensitivity = 1.2f;
    c->input.gyroscope_enabled = true;
    c->input.gyroscope_sensitivity = 1.0f;
    
    // Line
    c->line.base_thickness = 2.0f;
    c->line.glow_intensity = 0.5f;
    c->line.tremor_max = 5.0f;
    c->line.hesitation_threshold = 3.0f;
    c->line.too_fast_threshold = 500.0f;
    c->line.edge_break_threshold = 2.0f;
    
    // Node
    c->node.default_radius = 8.0f;
    c->node.hidden_radius_multiplier = 1.2f;
    c->node.glow_phase_speed = 2.0f;
    
    // World
    c->world.max_nodes = 256;
    c->world.max_connections = 512;
    c->world.max_memories = 4096;
    c->world.max_worlds = 16;
    c->world.world_tick_rate = 60;
    
    // AI
    c->ai.enabled = false;
    strcpy(c->ai.mode, "local");
    strcpy(c->ai.api_endpoint, "");
    strcpy(c->ai.api_key, "");
    c->ai.request_timeout = 10;
    c->ai.max_tokens = 512;
    c->ai.temperature = 0.7f;
    
    c->ai.local_decision.enabled = true;
    c->ai.local_decision.decision_interval = 5.0f;
    c->ai.local_decision.max_iterations = 3;
    c->ai.local_decision.confidence_threshold = 0.8f;
    
    c->ai.external_decision.enabled = false;
    c->ai.external_decision.cache_responses = true;
    c->ai.external_decision.fallback_to_local = true;
    
    c->ai.experience_signatures.text_offset_probability = 0.15f;
    c->ai.experience_signatures.pixel_tremor_max = 2.0f;
    c->ai.experience_signatures.noise_layer_volume = 0.05f;
    
    // Save
    c->save.auto_save = true;
    c->save.auto_save_interval = 300;
    c->save.max_slots = 5;
    strcpy(c->save.save_path, "saves/");
    
    // Debug
    c->debug.show_fps = false;
    c->debug.show_colliders = false;
    strcpy(c->debug.log_level, "info");
    c->debug.enable_console = false;
}

// 初始化
bool config_init(const char* config_path) {
    g_config = (Config*)calloc(1, sizeof(Config));
    if (!g_config) return false;
    
    // 先设置默认值
    config_set_defaults();
    
    // 如果有配置文件，尝试加载
    if (config_path) {
        config_load(config_path);
    }
    
    return true;
}

// 清理
void config_cleanup(void) {
    if (g_config) {
        free(g_config);
        g_config = NULL;
    }
}

// 简化的JSON解析（不使用外部库）
static bool parse_bool(const char* json, const char* key, bool default_val) {
    char search[64];
    snprintf(search, 63, "\"%s\"", key);
    char* pos = strstr(json, search);
    if (!pos) return default_val;
    
    pos = strchr(pos, ':');
    if (!pos) return default_val;
    pos++;
    while (*pos == ' ' || *pos == '\t' || *pos == '\n') pos++;
    
    if (strncmp(pos, "true", 4) == 0) return true;
    if (strncmp(pos, "false", 5) == 0) return false;
    return default_val;
}

static int parse_int(const char* json, const char* key, int default_val) {
    char search[64];
    snprintf(search, 63, "\"%s\"", key);
    char* pos = strstr(json, search);
    if (!pos) return default_val;
    
    pos = strchr(pos, ':');
    if (!pos) return default_val;
    pos++;
    while (*pos == ' ' || *pos == '\t' || *pos == '\n') pos++;
    
    return atoi(pos);
}

static float parse_float(const char* json, const char* key, float default_val) {
    char search[64];
    snprintf(search, 63, "\"%s\"", key);
    char* pos = strstr(json, search);
    if (!pos) return default_val;
    
    pos = strchr(pos, ':');
    if (!pos) return default_val;
    pos++;
    while (*pos == ' ' || *pos == '\t' || *pos == '\n') pos++;
    
    return (float)atof(pos);
}

static void parse_string(const char* json, const char* key, char* output, int max_len, const char* default_val) {
    char search[64];
    snprintf(search, 63, "\"%s\"", key);
    char* pos = strstr(json, search);
    if (!pos) {
        strncpy(output, default_val, max_len - 1);
        return;
    }
    
    pos = strchr(pos, ':');
    if (!pos) {
        strncpy(output, default_val, max_len - 1);
        return;
    }
    pos++;
    while (*pos == ' ' || *pos == '\t' || *pos == '\n') pos++;
    if (*pos != '"') {
        strncpy(output, default_val, max_len - 1);
        return;
    }
    pos++;
    
    int i = 0;
    while (pos[i] && pos[i] != '"' && i < max_len - 1) {
        output[i] = pos[i];
        i++;
    }
    output[i] = '\0';
}

// 加载配置
bool config_load(const char* path) {
    FILE* f = fopen(path, "r");
    if (!f) return false;
    
    // 读取整个文件
    fseek(f, 0, SEEK_END);
    long size = ftell(f);
    fseek(f, 0, SEEK_SET);
    
    char* buffer = (char*)malloc(size + 1);
    if (!buffer) {
        fclose(f);
        return false;
    }
    
    fread(buffer, 1, size, f);
    buffer[size] = '\0';
    fclose(f);
    
    // 解析JSON
    Config* c = g_config;
    
    // Game
    parse_string(buffer, "name", c->game.name, 64, c->game.name);
    parse_string(buffer, "name_en", c->game.name_en, 64, c->game.name_en);
    parse_string(buffer, "version", c->game.version, 16, c->game.version);
    c->game.target_fps = parse_int(buffer, "target_fps", c->game.target_fps);
    c->game.pixel_size = parse_int(buffer, "pixel_size", c->game.pixel_size);
    
    // Display
    c->display.window_width = parse_int(buffer, "window_width", c->display.window_width);
    c->display.window_height = parse_int(buffer, "window_height", c->display.window_height);
    c->display.fullscreen = parse_bool(buffer, "fullscreen", c->display.fullscreen);
    c->display.vsync = parse_bool(buffer, "vsync", c->display.vsync);
    c->display.render_scale = parse_float(buffer, "render_scale", c->display.render_scale);
    
    // Audio
    c->audio.master_volume = parse_float(buffer, "master_volume", c->audio.master_volume);
    c->audio.music_volume = parse_float(buffer, "music_volume", c->audio.music_volume);
    c->audio.sfx_volume = parse_float(buffer, "sfx_volume", c->audio.sfx_volume);
    c->audio.ambient_volume = parse_float(buffer, "ambient_volume", c->audio.ambient_volume);
    
    // Input
    c->input.sensitivity = parse_float(buffer, "sensitivity", c->input.sensitivity);
    c->input.touch_sensitivity = parse_float(buffer, "touch_sensitivity", c->input.touch_sensitivity);
    c->input.gyroscope_enabled = parse_bool(buffer, "gyroscope_enabled", c->input.gyroscope_enabled);
    c->input.gyroscope_sensitivity = parse_float(buffer, "gyroscope_sensitivity", c->input.gyroscope_sensitivity);
    
    // AI
    c->ai.enabled = parse_bool(buffer, "enabled", c->ai.enabled);
    parse_string(buffer, "mode", c->ai.mode, 16, c->ai.mode);
    parse_string(buffer, "api_endpoint", c->ai.api_endpoint, 256, c->ai.api_endpoint);
    c->ai.request_timeout = parse_int(buffer, "request_timeout", c->ai.request_timeout);
    c->ai.max_tokens = parse_int(buffer, "max_tokens", c->ai.max_tokens);
    c->ai.temperature = parse_float(buffer, "temperature", c->ai.temperature);
    
    c->ai.local_decision.enabled = parse_bool(buffer, "local_decision_enabled", c->ai.local_decision.enabled);
    c->ai.local_decision.decision_interval = parse_float(buffer, "decision_interval", c->ai.local_decision.decision_interval);
    c->ai.local_decision.max_iterations = parse_int(buffer, "max_iterations", c->ai.local_decision.max_iterations);
    c->ai.local_decision.confidence_threshold = parse_float(buffer, "confidence_threshold", c->ai.local_decision.confidence_threshold);
    
    // Save
    c->save.auto_save = parse_bool(buffer, "auto_save", c->save.auto_save);
    c->save.auto_save_interval = parse_int(buffer, "auto_save_interval", c->save.auto_save_interval);
    c->save.max_slots = parse_int(buffer, "max_slots", c->save.max_slots);
    parse_string(buffer, "save_path", c->save.save_path, 128, c->save.save_path);
    
    // Debug
    c->debug.show_fps = parse_bool(buffer, "show_fps", c->debug.show_fps);
    c->debug.show_colliders = parse_bool(buffer, "show_colliders", c->debug.show_colliders);
    parse_string(buffer, "log_level", c->debug.log_level, 16, c->debug.log_level);
    c->debug.enable_console = parse_bool(buffer, "enable_console", c->debug.enable_console);
    
    free(buffer);
    return true;
}

// 保存配置
bool config_save(const char* path) {
    FILE* f = fopen(path, "w");
    if (!f) return false;
    
    Config* c = g_config;
    
    fprintf(f, "{\n");
    fprintf(f, "  \"name\": \"%s\",\n", c->game.name);
    fprintf(f, "  \"name_en\": \"%s\",\n", c->game.name_en);
    fprintf(f, "  \"version\": \"%s\",\n", c->game.version);
    fprintf(f, "  \"target_fps\": %d,\n", c->game.target_fps);
    fprintf(f, "  \"pixel_size\": %d,\n", c->game.pixel_size);
    fprintf(f, "  \n");
    fprintf(f, "  \"window_width\": %d,\n", c->display.window_width);
    fprintf(f, "  \"window_height\": %d,\n", c->display.window_height);
    fprintf(f, "  \"fullscreen\": %s,\n", c->display.fullscreen ? "true" : "false");
    fprintf(f, "  \"vsync\": %s,\n", c->display.vsync ? "true" : "false");
    fprintf(f, "  \"render_scale\": %.1f,\n", c->display.render_scale);
    fprintf(f, "  \n");
    fprintf(f, "  \"master_volume\": %.2f,\n", c->audio.master_volume);
    fprintf(f, "  \"music_volume\": %.2f,\n", c->audio.music_volume);
    fprintf(f, "  \"sfx_volume\": %.2f,\n", c->audio.sfx_volume);
    fprintf(f, "  \"ambient_volume\": %.2f,\n", c->audio.ambient_volume);
    fprintf(f, "  \n");
    fprintf(f, "  \"sensitivity\": %.2f,\n", c->input.sensitivity);
    fprintf(f, "  \"touch_sensitivity\": %.2f,\n", c->input.touch_sensitivity);
    fprintf(f, "  \"gyroscope_enabled\": %s,\n", c->input.gyroscope_enabled ? "true" : "false");
    fprintf(f, "  \"gyroscope_sensitivity\": %.2f,\n", c->input.gyroscope_sensitivity);
    fprintf(f, "  \n");
    fprintf(f, "  \"enabled\": %s,\n", c->ai.enabled ? "true" : "false");
    fprintf(f, "  \"mode\": \"%s\",\n", c->ai.mode);
    fprintf(f, "  \"api_endpoint\": \"%s\",\n", c->ai.api_endpoint);
    fprintf(f, "  \"request_timeout\": %d,\n", c->ai.request_timeout);
    fprintf(f, "  \"max_tokens\": %d,\n", c->ai.max_tokens);
    fprintf(f, "  \"temperature\": %.2f,\n", c->ai.temperature);
    fprintf(f, "  \"local_decision_enabled\": %s,\n", c->ai.local_decision.enabled ? "true" : "false");
    fprintf(f, "  \"decision_interval\": %.1f,\n", c->ai.local_decision.decision_interval);
    fprintf(f, "  \"max_iterations\": %d,\n", c->ai.local_decision.max_iterations);
    fprintf(f, "  \"confidence_threshold\": %.2f,\n", c->ai.local_decision.confidence_threshold);
    fprintf(f, "  \n");
    fprintf(f, "  \"auto_save\": %s,\n", c->save.auto_save ? "true" : "false");
    fprintf(f, "  \"auto_save_interval\": %d,\n", c->save.auto_save_interval);
    fprintf(f, "  \"max_slots\": %d,\n", c->save.max_slots);
    fprintf(f, "  \"save_path\": \"%s\",\n", c->save.save_path);
    fprintf(f, "  \n");
    fprintf(f, "  \"show_fps\": %s,\n", c->debug.show_fps ? "true" : "false");
    fprintf(f, "  \"show_colliders\": %s,\n", c->debug.show_colliders ? "true" : "false");
    fprintf(f, "  \"log_level\": \"%s\",\n", c->debug.log_level);
    fprintf(f, "  \"enable_console\": %s\n", c->debug.enable_console ? "true" : "false");
    fprintf(f, "}\n");
    
    fclose(f);
    return true;
}

// 运行时修改
void config_set_volume(float master, float music, float sfx) {
    g_config->audio.master_volume = master;
    g_config->audio.music_volume = music;
    g_config->audio.sfx_volume = sfx;
}

void config_set_sensitivity(float value) {
    g_config->input.sensitivity = value;
}

void config_set_ai_enabled(bool enabled) {
    g_config->ai.enabled = enabled;
}

void config_set_ai_mode(const char* mode) {
    strncpy(g_config->ai.mode, mode, 15);
}

// 查询
float config_get_master_volume(void) {
    return g_config->audio.master_volume;
}

float config_get_sensitivity(void) {
    return g_config->input.sensitivity;
}

bool config_is_ai_enabled(void) {
    return g_config->ai.enabled;
}
