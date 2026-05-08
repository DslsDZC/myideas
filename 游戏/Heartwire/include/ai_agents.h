/**
 * 双层决策系统
 * 
 * ===== 本地决策层 (mode="local") =====
 * 纯规则判断，无AI，只有条件逻辑：
 * - 关键词匹配
 * - 数值比较
 * - 查表
 * - 数学运算
 * 
 * ===== 外部决策层 (mode="external") =====
 * 真正调用外部AI API：
 * - 发送HTTP请求到AI服务
 * - 解析AI响应
 * - 可回退到本地决策层
 * 
 * 提议代理 + 验证代理，反复迭代直到可执行
 */

#ifndef AI_AGENTS_H
#define AI_AGENTS_H

#include "engine.h"
#include "config.h"

// ==================== 代理决策结果 ====================
typedef enum {
    DECISION_PENDING,
    DECISION_APPROVED,
    DECISION_REJECTED,
    DECISION_NEEDS_CLARIFICATION,
    DECISION_EXECUTED
} DecisionStatus;

// ==================== 决策类型 ====================
typedef enum {
    DECISION_NONE,
    DECISION_CREATE_NODE,
    DECISION_MODIFY_NODE,
    DECISION_CREATE_CONNECTION,
    DECISION_MODIFY_CONNECTION,
    DECISION_GENERATE_TEXT,
    DECISION_MODIFY_RULE,
    DECISION_CHANGE_ENVIRONMENT,
    DECISION_RESPOND_PLAYER
} DecisionType;

// ==================== 决策提议 ====================
typedef struct {
    int id;
    DecisionType type;
    
    // 提议内容
    struct {
        // 创建节点
        struct {
            Vec2 position;
            int node_type;
            char label[64];
        } create_node;
        
        // 创建连接
        struct {
            int node_a;
            int node_b;
            bool cross_world;
        } create_connection;
        
        // 生成文本
        struct {
            char speaker[64];
            char text[1024];
            int context_entity;
        } generate_text;
        
        // 修改规则
        struct {
            int rule_id;
            char new_text[128];
        } modify_rule;
        
        // 环境变化
        struct {
            int scene_id;
            char change_type[32];
            char change_data[256];
        } environment;
    } content;
    
    // 元数据
    float confidence;
    char reasoning[512];
    char proposer_id[32];  // "local_rules" 或 "external_ai"
    
    // 标记是否为AI生成（用于体验签名）
    bool is_ai_generated;
    
} DecisionProposal;

// ==================== 验证反馈 ====================
typedef struct {
    int proposal_id;
    DecisionStatus status;
    
    // 拒绝原因
    char rejection_reason[512];
    
    // 需要澄清的问题
    char clarification_question[256];
    
    // 修改建议
    char modification_suggestion[512];
    
    // 验证者ID
    char validator_id[32];
    
} ValidationFeedback;

// ==================== 双层代理系统 ====================
typedef struct {
    // 配置
    bool enabled;
    char mode[16];
    float decision_interval;
    int max_iterations;
    float confidence_threshold;
    
    // 提议代理状态
    struct {
        int proposals_made;
        int proposals_approved;
        int proposals_rejected;
        float average_confidence;
    } proposer_stats;
    
    // 验证代理状态
    struct {
        int validations_done;
        int approvals;
        int rejections;
        int clarifications_requested;
    } validator_stats;
    
    // 当前决策流程
    struct {
        DecisionProposal current_proposal;
        ValidationFeedback current_feedback;
        int iteration_count;
        bool in_progress;
    } current_decision;
    
    // 决策历史
    DecisionProposal proposal_history[64];
    int proposal_count;
    
    // 缓存
    struct {
        char cached_responses[16][1024];
        int cache_count;
    } cache;
    
} AIAgentSystem;

extern AIAgentSystem* g_ai_agents;

// ==================== 初始化/清理 ====================
bool ai_agents_init(void);
void ai_agents_cleanup(void);

// ==================== 主接口 ====================

// 请求AI决策（输入世界状态，返回决策）
DecisionProposal* ai_request_decision(const char* context, DecisionType type);

// 处理验证反馈（验证代理检查提议）
ValidationFeedback ai_validate_proposal(DecisionProposal* proposal);

// 迭代决策流程（自动反复直到通过或达到最大迭代）
DecisionProposal* ai_iterate_decision(const char* context, DecisionType type);

// 执行已批准的决策
bool ai_execute_decision(DecisionProposal* proposal);

// ==================== 提议代理 ====================

// 生成初始提议
DecisionProposal* ai_proposer_generate(const char* context, DecisionType type);

// 根据反馈修改提议
DecisionProposal* ai_proposer_refine(DecisionProposal* original, ValidationFeedback* feedback);

// ==================== 验证代理 ====================

// 验证提议
ValidationFeedback ai_validator_check(DecisionProposal* proposal);

// 检查提议是否符合世界规则
bool ai_validator_check_rules(DecisionProposal* proposal);

// 检查提议是否有意义（不是乱语）
bool ai_validator_check_coherence(DecisionProposal* proposal);

// 检查提议是否与玩家行为相关
bool ai_validator_check_relevance(DecisionProposal* proposal, const char* context);

// ==================== 本地决策层（纯规则判断，无AI） ====================

// 使用本地规则生成决策（关键词匹配、数值比较、查表等）
DecisionProposal* ai_local_decide(const char* context, DecisionType type);

// 使用本地规则验证决策（条件判断、边界检查等）
ValidationFeedback ai_local_validate(DecisionProposal* proposal);

// ==================== 外部决策层（真正的AI） ====================

// 调用外部AI API生成决策
DecisionProposal* ai_external_decide(const char* context, DecisionType type);

// 调用外部AI API验证决策
ValidationFeedback ai_external_validate(DecisionProposal* proposal);

// ==================== 体验签名 ====================

// 为AI生成的内容添加体验签名
void ai_apply_signature(char* text, int text_len);
void ai_apply_visual_signature(Vec2* pos);
float ai_get_noise_layer_volume(void);

// ==================== 草纸花反应 ====================

const char* ai_get_grassflower_reaction(int event_type);

#define AI_EVENT_FIRST_WRITE       0
#define AI_EVENT_WRITE_3           1
#define AI_EVENT_WRITE_7           2
#define AI_EVENT_WRITE_15          3

#endif // AI_AGENTS_H
