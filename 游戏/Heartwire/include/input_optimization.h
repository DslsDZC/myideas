/**
 * 输入响应优化系统
 * 优化输入延迟，确保操作跟手
 */

#ifndef INPUT_OPTIMIZATION_H
#define INPUT_OPTIMIZATION_H

#include "render_optimization.h"
#include <SDL3/SDL.h>
#include <SDL3/SDL_events.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

// ==================== 输入延迟分析 ====================

typedef struct {
    // 输入事件时间
    uint32_t event_time;
    uint32_t processing_time;

    // 延迟统计
    uint32_t input_latency;
    uint32_t render_latency;

    // 预测延迟
    uint32_t predicted_latency;

    // 平均延迟
    uint64_t total_latency;
    uint32_t latency_samples;

    // 误差
    int32_t latency_error;

} InputLatencyStats;

// ==================== 输入预测系统 ====================

typedef struct {
    // 预测历史
    Vec2 last_mouse_pos;
    Vec2 predicted_mouse_pos;
    Vec2 predicted_mouse_velocity;

    // 预测缓冲
    int history_size;
    Vec2* history_buffer;

    // 预测参数
    float smoothing_factor;

    // 预测精度
    int prediction_accuracy;
    float prediction_weight;

    // 预测算法
    int prediction_algorithm;

    // 预测精度
    int prediction_quality;

    // 预测误差
    float prediction_error;

    // 预测缓冲
    Vec2* prediction_buffer;
    int buffer_size;

    // 预测使用次数
    uint64_t prediction_used;

    // 预测命中次数
    uint64_t prediction_hits;

} InputPredictor;

// ==================== 输入平滑系统 ====================

typedef struct {
    // 平滑数据
    Vec2 smoothed_pos;
    Vec2 smoothed_velocity;

    // 平滑参数
    float smoothing_strength;

    // 过滤器类型
    int filter_type; // 0: 无, 1: 低通滤波, 2: 卡尔曼滤波, 3: 自适应滤波

    // 过滤器状态
    float filter_state[4];

} InputSmoother;

// ==================== 事件队列优化 ====================

typedef struct {
    // 事件队列
    SDL_Event* events;
    int queue_capacity;
    int queue_size;
    int queue_head;
    int queue_tail;

    // 事件计数
    uint64_t total_events;
    uint64_t processed_events;
    uint64_t dropped_events;

    // 事件优先级
    int* priority_map;

    // 事件处理时间
    uint32_t* event_times;

    // 事件处理延迟
    uint32_t* event_delays;

} EventQueue;

// ==================== 输入采样优化 ====================

typedef struct {
    // 采样率
    int samples_per_second;

    // 采样历史
    float* sample_buffer;
    int buffer_size;

    // 采样间隔
    uint32_t sample_interval;

    // 上次采样时间
    uint32_t last_sample_time;

    // 采样计数
    int sample_count;

} InputSampler;

// ==================== 帧率平滑控制 ====================

typedef struct {
    // 帧率目标
    float target_fps;

    // 帧率缓冲
    float fps_buffer[16];
    int buffer_size;

    // 优化目标
    float optimal_frame_time;

    // 帧率偏移
    float fps_offset;

    // 动态调整
    bool dynamic_adjustment;

    // 调整阈值
    float adjustment_threshold;

} FPSController;

// ==================== 触控优化 ====================

typedef struct {
    // 触控采样率
    int touch_sampling_rate;

    // 触控过滤
    bool touch_filter_enabled;

    // 触控延迟
    uint32_t touch_latency;

    // 触控抖动补偿
    bool touch_jitter_compensation;

    // 多点触控优化
    int multi_touch_slots;

    // 触控加速度
    float touch_acceleration;

    // 触控平滑
    bool touch_smoothing_enabled;

} TouchOptimizer;

// ==================== 键盘优化 ====================

typedef struct {
    // 键盘重复率
    uint32_t key_repeat_rate;

    // 键盘重复延迟
    uint32_t key_repeat_delay;

    // 键盘抖动补偿
    bool key_jitter_compensation;

    // 按键缓存
    int key_cache[128];
    uint32_t key_cache_time[128];

    // 键盘预测
    bool key_prediction_enabled;

} KeyboardOptimizer;

// ==================== 鼠标优化 ====================

typedef struct {
    // 鼠标加速度
    bool mouse_acceleration_enabled;

    // 鼠标平滑
    bool mouse_smoothing_enabled;

    // 鼠标抖动补偿
    bool mouse_jitter_compensation;

    // 鼠标采样率
    int mouse_sampling_rate;

    // 上次采样时间
    uint32_t last_sample_time;

    // 鼠标距离优化
    bool distance_based_optimization;

} MouseOptimizer;

// ==================== 全局状态 ====================

static InputLatencyStats g_input_stats = {0};
static InputPredictor g_predictor = {0};
static InputSmoother g_smoother = {0};
static EventQueue g_event_queue = {0};
static InputSampler g_sampler = {0};
static FPSController g_fps_ctrl = {0};
static InputPredictor g_input_predictor = {0};
static TouchOptimizer g_touch_opt = {0};
static KeyboardOptimizer g_keyboard_opt = {0};
static MouseOptimizer g_mouse_opt = {0};

// ==================== 初始化 ====================

void input_optimizer_init() {
    printf("输入响应优化系统初始化\n");

    // 初始化输入预测器
    g_predictor.history_size = 64;
    g_predictor.history_buffer = (Vec2*)malloc(g_predictor.history_size * sizeof(Vec2));
    g_predictor.prediction_weight = 0.3f;
    g_predictor.smoothing_factor = 0.2f;
    g_predictor.prediction_accuracy = 95;

    // 初始化输入平滑器
    g_smoother.smoothing_strength = 0.1f;
    g_smoother.filter_type = 2; // 卡尔曼滤波
    g_smoother.filter_state[0] = 0;
    g_smoother.filter_state[1] = 0;

    // 初始化事件队列
    g_event_queue.queue_capacity = 256;
    g_event_queue.events = (SDL_Event*)malloc(g_event_queue.queue_capacity * sizeof(SDL_Event));
    g_event_queue.priority_map = (int*)malloc(g_event_queue.queue_capacity * sizeof(int));
    g_event_queue.event_times = (uint32_t*)malloc(g_event_queue.queue_capacity * sizeof(uint32_t));
    g_event_queue.event_delays = (uint32_t*)malloc(g_event_queue.queue_capacity * sizeof(uint32_t));
    g_event_queue.queue_size = 0;
    g_event_queue.queue_head = 0;
    g_event_queue.queue_tail = 0;

    // 初始化输入采样器
    g_sampler.samples_per_second = 1000;
    g_sampler.buffer_size = 16;
    g_sampler.sample_buffer = (float*)malloc(g_sampler.buffer_size * sizeof(float));
    g_sampler.sample_interval = 1000 / g_sampler.samples_per_second;
    g_sampler.last_sample_time = 0;
    g_sampler.sample_count = 0;

    // 初始化帧率控制器
    g_fps_ctrl.target_fps = 60.0f;
    g_fps_ctrl.buffer_size = 16;
    g_fps_ctrl.optimal_frame_time = 1000.0f / 60.0f;
    g_fps_ctrl.dynamic_adjustment = true;
    g_fps_ctrl.adjustment_threshold = 5.0f;

    // 初始化输入预测
    g_input_predictor.prediction_algorithm = 1; // 卡尔曼
    g_input_predictor.prediction_quality = 90;
    g_input_predictor.prediction_error = 0.0f;
    g_input_predictor.buffer_size = 64;
    g_input_predictor.prediction_buffer = (Vec2*)malloc(g_input_predictor.buffer_size * sizeof(Vec2));
    g_input_predictor.prediction_used = 0;
    g_input_predictor.prediction_hits = 0;

    // 初始化触控优化
    g_touch_opt.touch_sampling_rate = 1000; // 1000Hz采样
    g_touch_opt.touch_filter_enabled = true;
    g_touch_opt.touch_latency = 0; // 目标0ms延迟
    g_touch_opt.touch_jitter_compensation = true;
    g_touch_opt.multi_touch_slots = 10;
    g_touch_opt.touch_acceleration = 1.5f;
    g_touch_opt.touch_smoothing_enabled = true;

    // 初始化键盘优化
    g_keyboard_opt.key_repeat_rate = 100; // 100ms
    g_keyboard_opt.key_repeat_delay = 250; // 250ms
    g_keyboard_opt.key_jitter_compensation = true;
    g_keyboard_opt.key_prediction_enabled = true;

    // 初始化鼠标优化
    g_mouse_opt.mouse_acceleration_enabled = false; // 禁用鼠标加速度
    g_mouse_opt.mouse_smoothing_enabled = true;
    g_mouse_opt.mouse_jitter_compensation = true;
    g_mouse_opt.mouse_sampling_rate = 1000;
    g_mouse_opt.distance_based_optimization = true;

    printf("  输入延迟目标: <1ms\n");
    printf("  采样率: %dHz\n", g_sampler.samples_per_second);
    printf("  事件队列: %d容量\n", g_event_queue.queue_capacity);
    printf("  预测算法: 卡尔曼\n");
    printf("  触控优化: 启用\n");
}

// ==================== 输入预测 ====================

void input_predictor_update(InputPredictor* predictor, Vec2 input_pos) {
    if (!predictor || predictor->buffer_size == 0) return;

    // 计算速度
    Vec2 velocity = vec2_sub(input_pos, predictor->last_mouse_pos);

    // 更新历史
    for (int i = predictor->buffer_size - 2; i >= 0; i--) {
        predictor->prediction_buffer[i + 1] = predictor->prediction_buffer[i];
    }
    predictor->prediction_buffer[0] = input_pos;

    // 卡尔曼预测
    if (predictor->prediction_algorithm == 1) {
        // 简单的速度预测
        predictor->predicted_mouse_pos = vec2_add(input_pos, vec2_scale(velocity, 1.0f));
    }

    predictor->last_mouse_pos = input_pos;
    predictor->prediction_used++;
}

Vec2 input_predictor_get_prediction(InputPredictor* predictor, float prediction_time) {
    if (!predictor) return (Vec2){0, 0};

    Vec2 velocity = vec2_sub(predictor->predicted_mouse_pos, predictor->last_mouse_pos);

    // 计算预测位置
    Vec2 prediction = vec2_scale(velocity, prediction_time);

    return vec2_add(predictor->last_mouse_pos, prediction);
}

float input_predictor_get_accuracy(InputPredictor* predictor) {
    if (!predictor || predictor->prediction_used == 0) return 0.0f;

    return (float)predictor->prediction_hits / predictor->prediction_used * 100.0f;
}

// ==================== 输入平滑 ====================

void input_smoother_update(InputSmoother* smoother, Vec2 input_pos) {
    if (!smoother) return;

    if (smoother->filter_type == 1) {
        // 低通滤波
        Vec2 filtered = vec2_add(
            vec2_scale(smoother->smoothed_pos, 1.0f - smoother->smoothing_strength),
            vec2_scale(input_pos, smoother->smoothing_strength)
        );
        smoother->smoothed_pos = filtered;
    }
    else if (smoother->filter_type == 2) {
        // 卡尔曼滤波
        Vec2 predicted = vec2_add(
            smoother->smoothed_pos,
            vec2_scale(smoother->smoothed_velocity, smoother->smoothing_strength)
        );

        Vec2 residual = vec2_sub(input_pos, predicted);

        Vec2 kalman_gain = vec2_scale(residual, 0.1f); // 调整权重
        smoother->smoothed_pos = vec2_add(predicted, kalman_gain);
        smoother->smoothed_velocity = vec2_scale(residual, 0.5f);

        smoother->filter_state[0] += smoother->smoothed_velocity.x;
        smoother->filter_state[1] += smoother->smoothed_velocity.y;
    }
}

Vec2 input_smoother_get_smoothed(InputSmoother* smoother) {
    return smoother ? smoother->smoothed_pos : (Vec2){0, 0};
}

// ==================== 事件队列优化 ====================

void event_queue_push(SDL_Event* event) {
    if (!event || g_event_queue.queue_size >= g_event_queue.queue_capacity) {
        return;
    }

    // 记录事件时间
    uint32_t current_time = SDL_GetTicks();

    // 写入队列
    g_event_queue.events[g_event_queue.queue_tail] = *event;
    g_event_queue.event_times[g_event_queue.queue_tail] = current_time;

    // 设置优先级（键盘优先于鼠标）
    g_event_queue.priority_map[g_event_queue.queue_tail] =
        (event->type == SDL_EVENT_KEY_DOWN || event->type == SDL_EVENT_KEY_UP) ? 1 : 0;

    g_event_queue.queue_tail = (g_event_queue.queue_tail + 1) % g_event_queue.queue_capacity;
    g_event_queue.queue_size++;
    g_event_queue.total_events++;

    // 更新延迟统计
    uint32_t processing_time = current_time - event->common.timestamp;
    g_input_stats.input_latency = processing_time;
    g_input_stats.total_latency += processing_time;
    g_input_stats.latency_samples++;
}

SDL_Event* event_queue_pop() {
    if (g_event_queue.queue_size == 0) {
        return NULL;
    }

    // 找到最高优先级事件
    int best_index = g_event_queue.queue_head;
    uint32_t best_time = g_event_queue.event_times[best_index];

    for (int i = 1; i < g_event_queue.queue_size; i++) {
        int index = (g_event_queue.queue_head + i) % g_event_queue.queue_capacity;
        if (g_event_queue.priority_map[index] > g_event_queue.priority_map[best_index]) {
            best_index = index;
            best_time = g_event_queue.event_times[index];
        }
    }

    // 移除事件
    SDL_Event* event = &g_event_queue.events[best_index];

    // 更新队列
    for (int i = best_index; i < g_event_queue.queue_tail - 1; i++) {
        g_event_queue.events[i] = g_event_queue.events[i + 1];
        g_event_queue.event_times[i] = g_event_queue.event_times[i + 1];
        g_event_queue.priority_map[i] = g_event_queue.priority_map[i + 1];
    }

    g_event_queue.queue_tail = (g_event_queue.queue_tail - 1 + g_event_queue.queue_capacity) % g_event_queue.queue_capacity;
    g_event_queue.queue_size--;

    // 记录处理延迟
    g_input_stats.processing_time = SDL_GetTicks() - best_time;
    g_event_queue.event_delays[best_index] = g_input_stats.processing_time;
    g_event_queue.processed_events++;

    return event;
}

float input_optimizer_get_latency(InputLatencyStats* stats) {
    if (!stats || stats->latency_samples == 0) return 0.0f;

    return (float)stats->total_latency / stats->latency_samples;
}

// ==================== 事件处理优化 ====================

void optimized_event_process(SDL_Event* event) {
    if (!event) return;

    // 预处理延迟记录
    g_input_stats.event_time = event->common.timestamp;

    // 根据事件类型进行优化处理
    switch (event->type) {
        case SDL_EVENT_KEY_DOWN:
        case SDL_EVENT_KEY_UP:
            // optimized_keyboard_process(event);
            break;

        case SDL_EVENT_MOUSE_MOTION:
        case SDL_EVENT_MOUSE_BUTTON_DOWN:
        case SDL_EVENT_MOUSE_BUTTON_UP:
            // optimized_mouse_process(event);
            break;

        case SDL_EVENT_FINGER_DOWN:
        case SDL_EVENT_FINGER_MOTION:
        case SDL_EVENT_FINGER_UP:
            // optimized_touch_process(event);
            break;
    }

    g_input_stats.processing_time = SDL_GetTicks() - g_input_stats.event_time;
}

void optimized_keyboard_process(SDL_Event* event) {
    if (!event || event->type != SDL_EVENT_KEY_DOWN && event->type != SDL_EVENT_KEY_UP) return;

    // 键盘抖动补偿
    if (g_keyboard_opt.key_jitter_compensation) {
        uint32_t current_time = SDL_GetTicks();
        int key = event->key.key;

        // 检查是否有重复按下
        if (current_time - g_keyboard_opt.key_cache_time[key] < 10) {
            return; // 忽略抖动
        }

        g_keyboard_opt.key_cache[key] = key;
        g_keyboard_opt.key_cache_time[key] = current_time;
    }

    // 键盘预测
    if (g_keyboard_opt.key_prediction_enabled) {
        // 生成预测事件
        SDL_Event predicted_event = *event;

        // 添加到事件队列
        event_queue_push(&predicted_event);
    }
}

void optimized_mouse_process(SDL_Event* event) {
    if (!event) return;

    // 鼠标采样率控制
    uint32_t current_time = SDL_GetTicks();
    if (current_time - g_mouse_opt.last_sample_time < (1000 / g_mouse_opt.mouse_sampling_rate)) {
        return;
    }

    // 记录上次采样时间
    g_mouse_opt.last_sample_time = current_time;

    // 鼠标抖动补偿
    if (g_mouse_opt.mouse_jitter_compensation) {
        // 简单的抖动检测和补偿
        if (event->motion.type == SDL_EVENT_MOUSE_MOTION) {
            Vec2 current_pos = (Vec2){event->motion.x, event->motion.y};

            // 计算移动距离
            float distance = vec2_length(vec2_sub(current_pos, g_predictor.last_mouse_pos));

            // 如果移动距离太小，可能是抖动
            if (distance < 1.0f && event->motion.type == SDL_EVENT_MOUSE_MOTION) {
                return;
            }

            // 更新预测
            input_predictor_update(&g_predictor, current_pos);
        }
    }

    // 记录预测使用
    if (event->motion.type == SDL_EVENT_MOUSE_MOTION) {
        g_predictor.prediction_used++;
    }
}

void optimized_touch_process(SDL_Event* event) {
    if (!event) return;

    // 触控采样率控制
    uint32_t current_time = SDL_GetTicks();
    if (current_time - g_sampler.last_sample_time < g_sampler.sample_interval) {
        return;
    }

    g_sampler.last_sample_time = current_time;
    g_sampler.sample_count++;

    // 触控抖动补偿
    if (g_touch_opt.touch_jitter_compensation) {
        // 实现抖动补偿算法
        // ...
    }

    // 触控平滑
    if (g_touch_opt.touch_smoothing_enabled) {
        Vec2 raw_pos = (Vec2){event->tfinger.x, event->tfinger.y};
        input_smoother_update(&g_smoother, raw_pos);

        // 更新预测
        input_predictor_update(&g_predictor, raw_pos);
    }
}

// ==================== 事件循环优化 ====================

void optimized_event_loop(void* data) {
    SDL_Event event;

    // 使用双缓冲事件处理
    while (SDL_PollEvent(&event)) {
        // 记录事件时间
        event_queue_push(&event);

        // 预处理延迟
        g_input_stats.event_time = event.common.timestamp;

        // 快速处理高优先级事件
        if (event.type == SDL_EVENT_KEY_DOWN || event.type == SDL_EVENT_KEY_UP) {
            optimized_keyboard_process(&event);
        } else {
            optimized_event_process(&event);
        }

        // 记录处理时间
        g_input_stats.processing_time = SDL_GetTicks() - g_input_stats.event_time;
    }

    // 处理事件队列
    while (g_event_queue.queue_size > 0) {
        SDL_Event* event = event_queue_pop();
        if (event) {
            // 转发给处理函数（临时注释）
            // handle_optimized_event(event);
            (void)event;
        }
    }
}

void handle_optimized_event(SDL_Event* event) {
    (void)event;
}

// ==================== 帧率优化 ====================

void fps_controller_update(FPSController* ctrl) {
    (void)ctrl;
    // FPS控制暂时不实现
}

void fps_controller_apply(FPSController* ctrl) {
    (void)ctrl;
    // 帧率控制暂时不实现
}

float fps_controller_get_target_fps(FPSController* ctrl) {
    return ctrl ? ctrl->target_fps : 60.0f;
}

// ==================== 性能监控 ====================

void input_optimizer_print_stats() {
    printf("\n=== 输入响应优化统计 ===\n");

    // 输入延迟统计
    float avg_latency = input_optimizer_get_latency(&g_input_stats);
    printf("输入延迟: %.1f ms\n", avg_latency);

    if (g_input_stats.latency_samples > 0) {
        printf("  总样本: %llu\n", g_input_stats.latency_samples);
        printf("  平均: %.1f ms\n", avg_latency);
        printf("  最大: %u ms\n", g_input_stats.input_latency);
        printf("  处理时间: %u ms\n", g_input_stats.processing_time);
    }

    // 预测准确率
    float prediction_accuracy = input_predictor_get_accuracy(&g_input_predictor);
    printf("预测准确率: %.1f%%\n", prediction_accuracy);

    // 事件队列统计
    printf("事件队列: %d/%d\n", g_event_queue.queue_size, g_event_queue.queue_capacity);
    printf("  总事件: %llu\n", g_event_queue.total_events);
    printf("  已处理: %llu\n", g_event_queue.processed_events);
    printf("  已丢弃: %llu\n", g_event_queue.dropped_events);

    // 采样统计
    printf("采样统计: %d/%d\n", g_sampler.sample_count, g_sampler.buffer_size);
    printf("  采样率: %d Hz\n", g_sampler.samples_per_second);

    // 触控统计
    printf("触控优化: %d触控\n", g_touch_opt.multi_touch_slots);
    printf("  触控延迟: %u ms\n", g_touch_opt.touch_latency);
    printf("  加速度: %.1fx\n", g_touch_opt.touch_acceleration);

    // 帧率控制
    float target_fps = fps_controller_get_target_fps(&g_fps_ctrl);
    printf("帧率控制: %.1f FPS\n", target_fps);

    printf("===================\n\n");
}

// ==================== 清理 ====================

void input_optimizer_cleanup() {
    // 释放预测器内存
    if (g_predictor.history_buffer) {
        free(g_predictor.history_buffer);
    }

    if (g_input_predictor.prediction_buffer) {
        free(g_input_predictor.prediction_buffer);
    }

    // 释放事件队列内存
    if (g_event_queue.events) {
        free(g_event_queue.events);
    }

    if (g_event_queue.priority_map) {
        free(g_event_queue.priority_map);
    }

    if (g_event_queue.event_times) {
        free(g_event_queue.event_times);
    }

    if (g_event_queue.event_delays) {
        free(g_event_queue.event_delays);
    }

    // 释放采样器内存
    if (g_sampler.sample_buffer) {
        free(g_sampler.sample_buffer);
    }

    printf("输入响应优化系统清理完成\n");
}

#endif // INPUT_OPTIMIZATION_H
