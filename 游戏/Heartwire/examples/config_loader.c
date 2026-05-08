/**
 * 配置加载器示例
 * 演示如何从JSON文件加载渲染配置
 */

#include "render_optimization.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// 简单的JSON解析器（示例用）
typedef struct {
    char* key;
    char* value;
} JsonPair;

typedef struct {
    JsonPair* pairs;
    int count;
} JsonObject;

// 解析简单JSON（只支持基础类型）
bool parse_json_file(const char* filename, JsonObject* out) {
    FILE* file = fopen(filename, "r");
    if (!file) return false;

    char buffer[4096];
    size_t size = fread(buffer, 1, sizeof(buffer), file);
    fclose(file);

    // 简单解析：查找 "key": value
    out->count = 0;
    out->pairs = (JsonPair*)malloc(100 * sizeof(JsonPair));
    if (!out->pairs) return false;

    char* ptr = buffer;
    while (*ptr && out->count < 100) {
        // 跳过空白
        while (*ptr && (*ptr == ' ' || *ptr == '\t' || *ptr == '\n')) ptr++;

        if (!*ptr) break;

        // 读取key
        char key[256];
        int i = 0;
        while (*ptr && (*ptr != ':' && *ptr != '=')) {
            if (i < 255) key[i++] = *ptr;
            ptr++;
        }
        key[i] = '\0';

        // 跳过分隔符
        while (*ptr && (*ptr == ':' || *ptr == '=' || *ptr == ' ')) ptr++;

        // 读取value
        char value[256];
        int j = 0;
        bool in_string = false;
        while (*ptr) {
            if (*ptr == '"' && *(ptr-1) != '\\') {
                in_string = !in_string;
                ptr++;
                continue;
            }
            if (in_string) {
                if (j < 255) value[j++] = *ptr;
                ptr++;
                continue;
            }
            if (*ptr == ',' || *ptr == '\n' || *ptr == '}') {
                break;
            }
            if (j < 255) value[j++] = *ptr;
            ptr++;
        }
        value[j] = '\0';

        if (key[0] && value[0]) {
            out->pairs[out->count].key = strdup(key);
            out->pairs[out->count].value = strdup(value);
            out->count++;
        }
    }

    return true;
}

// 从JSON获取值
const char* json_get_string(JsonObject* obj, const char* key) {
    for (int i = 0; i < obj->count; i++) {
        if (strcmp(obj->pairs[i].key, key) == 0) {
            return obj->pairs[i].value;
        }
    }
    return NULL;
}

int json_get_int(JsonObject* obj, const char* key, int default_value) {
    const char* value = json_get_string(obj, key);
    if (!value) return default_value;
    return atoi(value);
}

bool json_get_bool(JsonObject* obj, const char* key, bool default_value) {
    const char* value = json_get_string(obj, key);
    if (!value) return default_value;
    return strcmp(value, "true") == 0 || strcmp(value, "1") == 0;
}

float json_get_float(JsonObject* obj, const char* key, float default_value) {
    const char* value = json_get_string(obj, key);
    if (!value) return default_value;
    return atof(value);
}

// 从配置文件加载渲染配置
bool load_render_config_from_file(const char* filename, RenderConfig* out_config) {
    JsonObject obj;
    if (!parse_json_file(filename, &obj)) {
        printf("无法加载配置文件: %s\n", filename);
        return false;
    }

    // 加载配置
    out_config->target_fps = json_get_float(&obj, "target_fps", 60.0f);
    out_config->vsync = json_get_bool(&obj, "vsync", true);
    out_config->particle_count = json_get_int(&obj, "particle_count", 100);
    out_config->spark_count = json_get_int(&obj, "spark_count", 20);
    out_config->enable_fog = json_get_bool(&obj, "enable_fog", true);
    out_config->enable_particles = json_get_bool(&obj, "enable_particles", true);
    out_config->enable_glows = json_get_bool(&obj, "enable_glows", true);
    out_config->enable_lines = json_get_bool(&obj, "enable_lines", true);
    out_config->enable_dither = json_get_bool(&obj, "enable_dither", true);
    out_config->enable_culling = json_get_bool(&obj, "enable_culling", true);
    out_config->enable_batching = json_get_bool(&obj, "enable_batching", true);
    out_config->enable_sparks = json_get_bool(&obj, "enable_sparks", true);
    out_config->enable_dust_texture = json_get_bool(&obj, "enable_dust_texture", true);
    out_config->enable_lod = json_get_bool(&obj, "enable_lod", true);
    out_config->show_performance = json_get_bool(&obj, "show_performance", false);
    out_config->enable_fps_monitor = json_get_bool(&obj, "enable_fps_monitor", false);

    // 释放JSON对象
    for (int i = 0; i < obj.count; i++) {
        free(obj.pairs[i].key);
        free(obj.pairs[i].value);
    }
    free(obj.pairs);

    printf("配置文件加载成功\n");
    printf("  目标FPS: %.0f\n", out_config->target_fps);
    printf("  粒子数量: %d\n", out_config->particle_count);
    printf("  视锥剔除: %s\n", out_config->enable_culling ? "启用" : "禁用");
    printf("  批处理: %s\n", out_config->enable_batching ? "启用" : "禁用");

    return true;
}

// 示例：在游戏中使用配置文件
void example_usage(void) {
    // 1. 创建默认配置
    RenderConfig config = DEFAULT_CONFIG;

    // 2. 尝试从文件加载配置
    if (load_render_config_from_file("config/render_presets.json", &config)) {
        // 3. 创建优化器
        RenderOptimizer* opt = render_optimizer_create(&config);

        // 4. 游戏循环
        while (running) {
            // 更新
            render_optimizer_update(opt, dt);

            // 渲染
            render_optimizer_begin_frame(opt);
            // ... 渲染代码
            render_optimizer_end_frame(opt);

            // 检查FPS
            float fps = render_optimizer_get_fps(opt);
            printf("FPS: %.1f\n", fps);

            // 根据FPS调整
            if (fps < config.target_fps * 0.5f) {
                // FPS过低，减少效果
                config.particle_count -= 10;
            } else if (fps > config.target_fps * 2.0f) {
                // FPS过高，增加效果
                config.particle_count += 10;
            }
        }

        // 清理
        render_optimizer_destroy(opt);
    } else {
        // 使用默认配置
        RenderOptimizer* opt = render_optimizer_create(&DEFAULT_CONFIG);
        // ... 游戏循环
        render_optimizer_destroy(opt);
    }
}

// 示例：切换渲染模式
void switch_mode(RenderOptimizer* opt, int mode) {
    switch (mode) {
        case 1:  // 高性能
            render_optimizer_apply_high_performance(opt);
            break;
        case 2:  // 平衡
            render_optimizer_apply_balanced(opt);
            break;
        case 3:  // 高质量
            render_optimizer_apply_high_quality(opt);
            break;
    }

    const RenderConfig* config = render_optimizer_get_config(opt);
    printf("切换到模式 %d:\n", mode);
    printf("  粒子数: %d\n", config->particle_count);
    printf("  目标FPS: %.0f\n", config->target_fps);
}
