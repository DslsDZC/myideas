/**
 * 渲染优化系统 - 计算层面优化
 * 保持所有视觉效果，从算法和计算层面优化性能
 */

#ifndef RENDER_OPTIMIZATION_H
#define RENDER_OPTIMIZATION_H

#include "world_3d.h"
#include <stdbool.h>

// ==================== 空间分区数据结构 ====================

// 四叉树 - 用于空间分区
typedef struct QuadTree {
    Vec2 min_bound;
    Vec2 max_bound;
    int capacity;
    Vec2 center;
    float half_size;

    Node** nodes;
    int count;
    int max_count;

    struct QuadTree* children[4];
    bool divided;

} QuadTree;

// 八叉树 - 用于3D空间分区
typedef struct Octree {
    Vec3 min_bound;
    Vec3 max_bound;
    int capacity;

    Node* nodes[256];
    int count;

    struct Octree* children[8];
    bool divided;

} Octree;

// 细节层次 - LOD系统
typedef struct {
    float distance;
    float scale;
    int detail_level;
} LODLevel;

typedef struct {
    LODLevel levels[4];
    int active_level;

} LODSystem;

// ==================== 性能统计 ====================

typedef struct {
    // FPS统计
    float current_fps;
    float avg_fps;
    float min_fps;
    float max_fps;
    float frame_time;
    float cpu_time;

    // 计算统计
    int collision_checks;
    int visibility_checks;
    int path_searches;
    int ray_casts;

    // 内存统计
    size_t memory_used;
    size_t memory_peak;

} RenderStats;

// ==================== 全局配置 ====================

typedef struct {
    // 空间分区
    bool enable_octree;
    bool enable_quadtree;
    bool enable_lod;

    // 算法优化
    bool enable_bruteforce_optimization;
    bool enable_spatial_hashing;
    bool enable_ray_marching_optimization;

    // 并行计算
    bool enable_multithreading;
    int thread_count;

    // 数学优化
    bool enable_vectorization;
    bool enable_fpu_optimization;
    bool enable_floating_point_sse;

    // 缓存优化
    bool enable_caching;
    bool enable_data_alignment;
    bool enable_branch_prediction;

    // 调试
    bool enable_profiling;
    bool show_performance;

} RenderConfig;

typedef struct {
    RenderConfig config;
    RenderStats stats;

    // 空间分区
    Octree* octree;
    QuadTree* quadtree;
    LODSystem* lod;

    // 性能计数器
    uint64_t calc_counter;
    uint64_t mem_counter;

} RenderOptimizer;

// ==================== 默认配置 ====================

static const RenderConfig DEFAULT_CONFIG = {
    .enable_octree = true,
    .enable_quadtree = true,
    .enable_lod = true,

    .enable_bruteforce_optimization = true,
    .enable_spatial_hashing = true,
    .enable_ray_marching_optimization = true,

    .enable_multithreading = false,
    .thread_count = 4,

    .enable_vectorization = true,
    .enable_fpu_optimization = true,
    .enable_floating_point_sse = true,

    .enable_caching = true,
    .enable_data_alignment = true,
    .enable_branch_prediction = true,

    .enable_profiling = false,
    .show_performance = false
};

// ==================== 初始化/清理 ====================

RenderOptimizer* render_optimizer_create(const RenderConfig* config);
void render_optimizer_destroy(RenderOptimizer* opt);

// ==================== 空间分区优化 ====================

Octree* octree_create(Vec3 min_bound, Vec3 max_bound, int capacity);
void octree_insert(Octree* octree, Node* node);
void octree_rebuild(Octree* octree);
Node** octree_query_range(Octree* octree, Vec3 min, Vec3 max, int* result_count);

QuadTree* quadtree_create(Vec2 min_bound, Vec2 max_bound, int capacity);
void quadtree_insert(QuadTree* qt, Node* node);
void quadtree_rebuild(QuadTree* qt);
Node** quadtree_query_range(QuadTree* qt, Vec2 min, Vec2 max, int* result_count);

LODSystem* lod_system_create(float max_distance);
void lod_system_update(LODSystem* lod, float distance);
int lod_system_get_level(LODSystem* lod, float distance);

// ==================== 算法优化 ====================

// 优化的碰撞检测
int optimized_node_sphere_collision(Node** nodes, int count, Vec2 sphere_center, float radius);
int optimized_node_aabb_collision(Node** nodes, int count, Rect aabb);

// 优化的视野剔除
bool optimized_frustum_culling(Vec3* planes, Vec3* points, int point_count);
int optimized_visibility_test(Vec2* points, int count, Rect viewport);

// 优化的光线投射
bool optimized_ray_cast(Vec2 start, Vec2 end, Node** nodes, int count);

// 优化的路径查找
void optimized_path_find(Vec2 start, Vec2 end, Node** nodes, int count);

// ==================== 并行计算优化 ====================

typedef void (*ParallelTaskFunc)(void* data, int start, int end);

void parallel_process(ParallelTaskFunc func, void* data, int total, int chunk_size);

// ==================== 数学优化 ====================

// SIMD向量化优化
void vectorized_line_render(Vec2* points, int count, Color color);

// FPU优化函数
void optimized_vector_operations();

// 浮点精度优化
float optimized_fpu_cos(float angle);
float optimized_fpu_sin(float angle);
float optimized_fpu_sqrt(float value);

// ==================== 缓存优化 ====================

void cache_precompute_constants();

void align_data_structure();

bool enable_branch_prediction_optimization();

// ==================== 性能统计 ====================

void render_optimizer_update(RenderOptimizer* opt, float dt);
void render_optimizer_collect_stats(RenderOptimizer* opt);

float render_optimizer_get_fps(RenderOptimizer* opt);
float render_optimizer_get_cpu_usage(RenderOptimizer* opt);
float render_optimizer_get_frame_time(RenderOptimizer* opt);

// ==================== 调试和监控 ====================

void render_optimizer_print_stats(RenderOptimizer* opt);
void render_optimizer_print_config(RenderOptimizer* opt);
void render_optimizer_print_optimization_report(RenderOptimizer* opt);

#endif // RENDER_OPTIMIZATION_H
