/**
 * 输入响应优化系统实现
 */

#include "input_optimization.h"
#include <SDL3/SDL.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>

// ==================== 鼠标处理 ====================

void handle_mouse_motion(SDL_Event* event) {
    if (!event || event->type != SDL_EVENT_MOUSE_MOTION) return;

    // 获取预测位置
    Vec2 predicted_pos = input_predictor_get_prediction(&g_predictor, 0.0f);

    // 记录当前位置
    Vec2 current_pos = (Vec2){event->motion.x, event->motion.y};

    // 平滑处理
    if (g_smoother.filter_type == 2) {
        // 卡尔曼滤波平滑
        Vec2 smoothed = input_smoother_get_smoothed(&g_smoother);

        // 线性插值
        Vec2 smoothed_pos = vec2_add(
            vec2_mul(smoothed, 0.8f),
            vec2_mul(current_pos, 0.2f)
        );

        g_smoother.smoothed_pos = smoothed_pos;
    }

    // 更新预测
    input_predictor_update(&g_predictor, current_pos);

    // 调用游戏输入处理
    handle_input_mouse_motion(current_pos.x, current_pos.y);
}

void handle_mouse_button(SDL_Event* event) {
    if (!event) return;

    // 处理鼠标按下
    if (event->type == SDL_EVENT_MOUSE_BUTTON_DOWN) {
        handle_input_mouse_button(event->button.button, true);
    }
    // 处理鼠标松开
    else if (event->type == SDL_EVENT_MOUSE_BUTTON_UP) {
        handle_input_mouse_button(event->button.button, false);
    }
}

// ==================== 键盘处理 ====================

void handle_key_event(SDL_Event* event) {
    if (!event) return;

    // 处理按键按下
    if (event->type == SDL_EVENT_KEY_DOWN) {
        handle_input_key(event->key.key, true);
    }
    // 处理按键松开
    else if (event->type == SDL_EVENT_KEY_UP) {
        handle_input_key(event->key.key, false);
    }
}

// ==================== 触控处理 ====================

void handle_touch_event(SDL_Event* event) {
    if (!event) return;

    switch (event->type) {
        case SDL_EVENT_FINGER_DOWN:
            handle_input_touch_down(event->tfinger.finger_id, event->tfinger.x, event->tfinger.y);
            break;

        case SDL_EVENT_FINGER_MOTION:
            handle_input_touch_motion(event->tfinger.finger_id, event->tfinger.x, event->tfinger.y);
            break;

        case SDL_EVENT_FINGER_UP:
            handle_input_touch_up(event->tfinger.finger_id);
            break;
    }
}

// ==================== 主输入循环 ====================

void optimized_input_loop() {
    SDL_Event event;

    // 使用事件队列和预测优化
    while (SDL_PollEvent(&event)) {
        // 快速记录事件时间
        g_input_stats.event_time = event.common.timestamp;

        // 记录到事件队列
        event_queue_push(&event);

        // 快速处理高优先级事件
        if (event.type == SDL_EVENT_KEY_DOWN || event.type == SDL_EVENT_KEY_UP) {
            optimized_keyboard_process(&event);
        } else if (event.type == SDL_EVENT_MOUSE_BUTTON_DOWN || event.type == SDL_EVENT_MOUSE_BUTTON_UP) {
            optimized_mouse_process(&event);
        } else if (event.type == SDL_EVENT_FINGER_DOWN || event.type == SDL_EVENT_FINGER_MOTION || event.type == SDL_EVENT_FINGER_UP) {
            optimized_touch_process(&event);
        }

        // 更新处理时间
        g_input_stats.processing_time = SDL_GetTicks() - g_input_stats.event_time;
    }

    // 处理事件队列（按优先级）
    while (g_event_queue.queue_size > 0) {
        SDL_Event* event = event_queue_pop();
        if (event) {
            // 处理事件
            handle_optimized_event(event);
        }
    }

    // 更新帧率控制器
    fps_controller_update(&g_fps_ctrl);
    fps_controller_apply(&g_fps_ctrl);
}

// ==================== 实用函数 ====================

void input_optimizer_reset() {
    memset(&g_input_stats, 0, sizeof(InputLatencyStats));
    memset(&g_predictor, 0, sizeof(InputPredictor));
    memset(&g_smoother, 0, sizeof(InputSmoother));
    memset(&g_event_queue, 0, sizeof(EventQueue));
    memset(&g_sampler, 0, sizeof(InputSampler));
    memset(&g_fps_ctrl, 0, sizeof(FPSController));
}

// ==================== 性能分析 ====================

void input_optimizer_analyze() {
    printf("\n=== 输入延迟分析 ===\n");

    // 计算平均延迟
    float avg_latency = input_optimizer_get_latency(&g_input_stats);
    float avg_processing = g_input_stats.latency_samples > 0 ?
                          (float)g_input_stats.processing_time / g_input_stats.latency_samples : 0;

    printf("平均输入延迟: %.1f ms\n", avg_latency);
    printf("平均处理时间: %.1f ms\n", avg_processing);

    // 预测准确率
    float prediction_accuracy = input_predictor_get_accuracy(&g_input_predictor);
    printf("预测准确率: %.1f%%\n", prediction_accuracy);

    // 性能评级
    printf("性能评级: ");

    if (avg_latency < 1.0f) {
        printf("完美 (最佳)\n");
    } else if (avg_latency < 3.0f) {
        printf("优秀\n");
    } else if (avg_latency < 5.0f) {
        printf("良好\n");
    } else if (avg_latency < 10.0f) {
        printf("一般\n");
    } else {
        printf("差\n");
    }

    printf("===================\n\n");
}

// ==================== 调优建议 ====================

void input_optimizer_suggest() {
    printf("\n=== 输入优化建议 ===\n");

    float avg_latency = input_optimizer_get_latency(&g_input_stats);

    if (avg_latency > 10.0f) {
        printf("1. 减少事件队列大小\n");
        printf("   当前: %d\n", g_event_queue.queue_capacity);
        printf("   建议: 减小到64或128\n");
    }

    if (g_sampler.sample_count > 10000) {
        printf("2. 降低采样率\n");
        printf("   当前: %d Hz\n", g_sampler.samples_per_second);
        printf("   建议: 降低到500 Hz\n");
    }

    if (prediction_accuracy < 80.0f) {
        printf("3. 增加预测缓冲\n");
        printf("   当前: %d 缓冲\n", g_input_predictor.buffer_size);
        printf("   建议: 增加到128或256\n");
    }

    if (g_event_queue.queue_size > 50) {
        printf("4. 使用优先级队列\n");
        printf("   当前: 未使用优先级\n");
        printf("   建议: 启用优先级处理\n");
    }

    printf("===================\n\n");
}

// ==================== 动态优化 ====================

void input_optimizer_dynamic_adjust() {
    float avg_latency = input_optimizer_get_latency(&g_input_stats);

    // 根据延迟动态调整

    if (avg_latency > 10.0f) {
        // 延迟过高：减少事件队列，增加采样率
        if (g_event_queue.queue_capacity > 64) {
            g_event_queue.queue_capacity = 64;
            printf("减少事件队列到64\n");
        }
    }

    if (avg_latency < 1.0f) {
        // 延迟过低：增加采样率，增加缓冲
        if (g_input_predictor.buffer_size < 128) {
            g_input_predictor.buffer_size = 128;
            printf("增加预测缓冲到128\n");
        }
    }

    // 预测准确率调整
    float prediction_accuracy = input_predictor_get_accuracy(&g_input_predictor);

    if (prediction_accuracy < 70.0f) {
        // 预测不准：增加预测权重
        g_predictor.prediction_weight = 0.5f;
        printf("增加预测权重到0.5\n");
    }
}

// ==================== 测试函数 ====================

void input_optimizer_test_latency() {
    printf("开始输入延迟测试...\n");

    // 准备测试
    Vec2 last_pos = (Vec2){0, 0};
    uint32_t test_start = SDL_GetTicks();

    // 模拟大量输入
    for (int i = 0; i < 1000; i++) {
        Vec2 test_pos = (Vec2){
            (float)(rand() % WINDOW_WIDTH),
            (float)(rand() % WINDOW_HEIGHT)
        };

        // 记录输入时间
        g_input_stats.event_time = SDL_GetTicks();

        // 模拟处理
        input_predictor_update(&g_predictor, test_pos);

        // 模拟输出延迟
        g_input_stats.processing_time = SDL_GetTicks() - g_input_stats.event_time;

        // 更新统计
        g_input_stats.total_latency += g_input_stats.processing_time;
        g_input_stats.latency_samples++;
    }

    uint32_t test_end = SDL_GetTicks();
    float test_duration = (test_end - test_start) / 1000.0f;
    float avg_latency = (float)g_input_stats.total_latency / g_input_stats.latency_samples;

    printf("测试完成\n");
    printf("  测试时间: %.2f秒\n", test_duration);
    printf("  测试事件: 1000\n");
    printf("  平均延迟: %.1f ms\n", avg_latency);
}

// ==================== 调试输出 ====================

void input_optimizer_debug() {
    printf("\n=== 输入优化调试信息 ===\n");

    printf("输入预测器状态:\n");
    printf("  缓冲大小: %d\n", g_predictor.buffer_size);
    printf("  预测权重: %.2f\n", g_predictor.prediction_weight);
    printf("  使用次数: %llu\n", g_predictor.prediction_used);

    printf("输入平滑器状态:\n");
    printf("  平滑强度: %.2f\n", g_smoother.smoothing_strength);
    printf("  过滤器类型: %d\n", g_smoother.filter_type);
    printf("  当前位置: (%.1f, %.1f)\n",
           g_smoother.smoothed_pos.x, g_smoother.smoothed_pos.y);

    printf("事件队列状态:\n");
    printf("  队列容量: %d\n", g_event_queue.queue_capacity);
    printf("  队列大小: %d\n", g_event_queue.queue_size);
    printf("  队列头: %d\n", g_event_queue.queue_head);
    printf("  队列尾: %d\n", g_event_queue.queue_tail);

    printf("采样器状态:\n");
    printf("  采样率: %d Hz\n", g_sampler.samples_per_second);
    printf("  缓冲大小: %d\n", g_sampler.buffer_size);
    printf("  采样计数: %d\n", g_sampler.sample_count);

    printf("帧率控制器状态:\n");
    printf("  目标FPS: %.1f\n", fps_controller_get_target_fps(&g_fps_ctrl));
    printf("  优化帧时间: %.2f ms\n", g_fps_ctrl.optimal_frame_time);

    printf("触控优化状态:\n");
    printf("  采样率: %d Hz\n", g_touch_opt.touch_sampling_rate);
    printf("  触控延迟: %u ms\n", g_touch_opt.touch_latency);

    printf("===================\n\n");
}
