/**
 * 双层决策系统实现
 * 
 * 本地决策层：纯规则判断，无AI，只有条件逻辑
 * 外部决策层：真正调用外部AI API
 * 
 * 提议代理 + 验证代理，反复迭代直到可执行
 */

#include "ai_agents.h"
#include "config.h"
#include "world_3d.h"
#include "spatial_layers.h"
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <math.h>

// 全局实例
AIAgentSystem* g_ai_agents = NULL;

// 草纸花对AI写入的反应
static const char* GRASSFLOWER_REACTIONS[] = {
    "刚才……有什么变了。不是我们。是这个地方。",
    "外面的声音。它在碰这里。我能感觉到。像风吹过弹窗。",
    "你打开了什么。",
    "它在。一直。在听。"
};

// ==================== 初始化/清理 ====================
bool ai_agents_init(void) {
    g_ai_agents = (AIAgentSystem*)calloc(1, sizeof(AIAgentSystem));
    if (!g_ai_agents) return false;
    
    // 从配置加载
    g_ai_agents->enabled = g_config->ai.enabled;
    strncpy(g_ai_agents->mode, g_config->ai.mode, 15);
    g_ai_agents->decision_interval = g_config->ai.local_decision.decision_interval;
    g_ai_agents->max_iterations = g_config->ai.local_decision.max_iterations;
    g_ai_agents->confidence_threshold = g_config->ai.local_decision.confidence_threshold;
    
    g_ai_agents->proposer_stats.proposals_made = 0;
    g_ai_agents->proposer_stats.proposals_approved = 0;
    g_ai_agents->proposer_stats.proposals_rejected = 0;
    g_ai_agents->proposer_stats.average_confidence = 0;
    
    g_ai_agents->validator_stats.validations_done = 0;
    g_ai_agents->validator_stats.approvals = 0;
    g_ai_agents->validator_stats.rejections = 0;
    g_ai_agents->validator_stats.clarifications_requested = 0;
    
    g_ai_agents->current_decision.iteration_count = 0;
    g_ai_agents->current_decision.in_progress = false;
    g_ai_agents->proposal_count = 0;
    g_ai_agents->cache.cache_count = 0;
    
    return true;
}

void ai_agents_cleanup(void) {
    if (g_ai_agents) {
        free(g_ai_agents);
        g_ai_agents = NULL;
    }
}

// ==================== 主接口 ====================

DecisionProposal* ai_request_decision(const char* context, DecisionType type) {
    if (!g_ai_agents || !g_ai_agents->enabled) return NULL;
    
    DecisionProposal* proposal = NULL;
    
    if (strcmp(g_ai_agents->mode, "external") == 0) {
        // 外部决策层 = 真正的AI
        proposal = ai_external_decide(context, type);
        if (!proposal && g_config->ai.external_decision.fallback_to_local) {
            // AI失败时回退到本地规则
            proposal = ai_local_decide(context, type);
        }
    } else {
        // 本地决策层 = 纯规则判断，无AI
        proposal = ai_local_decide(context, type);
    }
    
    return proposal;
}

ValidationFeedback ai_validate_proposal(DecisionProposal* proposal) {
    if (!g_ai_agents || !proposal) {
        ValidationFeedback empty = {0};
        empty.status = DECISION_REJECTED;
        return empty;
    }
    
    ValidationFeedback feedback;
    
    if (strcmp(g_ai_agents->mode, "external") == 0) {
        feedback = ai_external_validate(proposal);
    } else {
        feedback = ai_local_validate(proposal);
    }
    
    return feedback;
}

DecisionProposal* ai_iterate_decision(const char* context, DecisionType type) {
    if (!g_ai_agents || !g_ai_agents->enabled) return NULL;
    
    int iteration = 0;
    DecisionProposal* proposal = NULL;
    ValidationFeedback feedback;
    
    memset(&feedback, 0, sizeof(feedback));
    
    g_ai_agents->current_decision.in_progress = true;
    
    while (iteration < g_ai_agents->max_iterations) {
        // 提议代理生成或修改提议
        if (iteration == 0) {
            proposal = ai_request_decision(context, type);
        } else {
            proposal = ai_proposer_refine(proposal, &feedback);
        }
        
        if (!proposal) break;
        
        g_ai_agents->current_decision.current_proposal = *proposal;
        
        // 验证代理检查
        feedback = ai_validate_proposal(proposal);
        g_ai_agents->current_decision.current_feedback = feedback;
        
        if (feedback.status == DECISION_APPROVED) {
            // 执行
            ai_execute_decision(proposal);
            g_ai_agents->current_decision.in_progress = false;
            return proposal;
        }
        
        if (feedback.status == DECISION_REJECTED) {
            iteration++;
            continue;
        }
        
        if (feedback.status == DECISION_NEEDS_CLARIFICATION) {
            iteration++;
            continue;
        }
        
        break;
    }
    
    g_ai_agents->current_decision.in_progress = false;
    
    // 达到最大迭代，如果信心度够高也执行
    if (proposal && proposal->confidence >= g_ai_agents->confidence_threshold * 0.7f) {
        ai_execute_decision(proposal);
    }
    
    return proposal;
}

bool ai_execute_decision(DecisionProposal* proposal) {
    if (!proposal) return false;
    
    switch (proposal->type) {
        case DECISION_CREATE_NODE:
            if (g_world) {
                Vec3 pos3d = {
                    proposal->content.create_node.position.x,
                    proposal->content.create_node.position.y,
                    0.0f
                };
                Node3D* node = world3d_add_node(g_world, 
                    pos3d,
                    proposal->content.create_node.node_type);
                if (node) {
                    strncpy(node->label, proposal->content.create_node.label, 31);
                }
                return node != NULL;
            }
            break;
            
        case DECISION_CREATE_CONNECTION:
            if (g_world) {
                Connection3D* conn = world3d_connect_nodes(g_world,
                    proposal->content.create_connection.node_a,
                    proposal->content.create_connection.node_b);
                if (conn) {
                    conn->cross_window = proposal->content.create_connection.cross_world;
                }
                return conn != NULL;
            }
            break;
            
        case DECISION_GENERATE_TEXT:
            // 如果是AI生成的，应用体验签名
            if (proposal->is_ai_generated) {
                ai_apply_signature(proposal->content.generate_text.text,
                    sizeof(proposal->content.generate_text.text));
            }
            
            // 显示对话
            engine_show_dialog(
                proposal->content.generate_text.speaker,
                proposal->content.generate_text.text);
            return true;
            
        case DECISION_MODIFY_RULE:
            // TODO: 实现规则修改
            return true;
            
        case DECISION_CHANGE_ENVIRONMENT:
            // TODO: 实现环境变化
            return true;
            
        default:
            break;
    }
    
    return false;
}

// ==================== 提议代理 ====================

DecisionProposal* ai_proposer_generate(const char* context, DecisionType type) {
    return ai_request_decision(context, type);
}

DecisionProposal* ai_proposer_refine(DecisionProposal* original, ValidationFeedback* feedback) {
    if (!original || !feedback) return NULL;
    
    // 创建修改后的提议
    DecisionProposal* refined = (DecisionProposal*)malloc(sizeof(DecisionProposal));
    if (!refined) return NULL;
    
    memcpy(refined, original, sizeof(DecisionProposal));
    
    // 根据反馈调整
    if (feedback->status == DECISION_REJECTED) {
        // 降低信心度，表示不确定性
        refined->confidence *= 0.8f;
        
        // 记录原因
        strncpy(refined->reasoning, feedback->rejection_reason, 511);
    }
    
    if (feedback->status == DECISION_NEEDS_CLARIFICATION) {
        // 需要更多上下文，增加探测性
        refined->confidence *= 0.9f;
    }
    
    // 保存历史
    if (g_ai_agents->proposal_count < 64) {
        g_ai_agents->proposal_history[g_ai_agents->proposal_count++] = *refined;
    }
    
    g_ai_agents->proposer_stats.proposals_made++;
    
    return refined;
}

// ==================== 验证代理 ====================

ValidationFeedback ai_validator_check(DecisionProposal* proposal) {
    return ai_local_validate(proposal);
}

bool ai_validator_check_rules(DecisionProposal* proposal) {
    if (!proposal) return false;
    
    // 纯规则检查，无AI
    switch (proposal->type) {
        case DECISION_CREATE_NODE:
            // 规则1: 位置必须在世界范围内
            if (proposal->content.create_node.position.x < -500 ||
                proposal->content.create_node.position.x > 500 ||
                proposal->content.create_node.position.y < -500 ||
                proposal->content.create_node.position.y > 500) {
                return false;
            }
            // 规则2: 节点类型必须有效
            if (proposal->content.create_node.node_type < 0 ||
                proposal->content.create_node.node_type > NODE_HEART) {
                return false;
            }
            break;
            
        case DECISION_CREATE_CONNECTION:
            // 规则1: 节点ID必须有效
            if (proposal->content.create_connection.node_a < 0 ||
                proposal->content.create_connection.node_b < 0) {
                return false;
            }
            // 规则2: 不能连接自己
            if (proposal->content.create_connection.node_a ==
                proposal->content.create_connection.node_b) {
                return false;
            }
            break;
            
        case DECISION_GENERATE_TEXT:
            // 规则1: 文本长度必须合理
            if (strlen(proposal->content.generate_text.text) < 2 ||
                strlen(proposal->content.generate_text.text) > 1000) {
                return false;
            }
            // 规则2: 说话者必须有名字
            if (strlen(proposal->content.generate_text.speaker) == 0) {
                return false;
            }
            break;
            
        default:
            break;
    }
    
    return true;
}

bool ai_validator_check_coherence(DecisionProposal* proposal) {
    if (!proposal) return false;
    
    // 纯逻辑检查，无AI
    switch (proposal->type) {
        case DECISION_GENERATE_TEXT:
            // 检查文本是否包含基本句号或问号（简化判断）
            {
                char* text = proposal->content.generate_text.text;
                int len = strlen(text);
                if (len > 0) {
                    char last = text[len - 1];
                    if (last != '.' && last != '?' && last != '!' && last != '~') {
                        // 没有结束标点，降低连贯性但不拒绝
                        proposal->confidence *= 0.9f;
                    }
                }
            }
            break;
            
        default:
            break;
    }
    
    return true;
}

bool ai_validator_check_relevance(DecisionProposal* proposal, const char* context) {
    if (!proposal || !context) return false;
    
    // 纯规则相关性检查，无AI
    // 检查决策类型是否与上下文相关
    
    switch (proposal->type) {
        case DECISION_CREATE_NODE:
            // 如果上下文包含"需要"或"创建"，则相关
            if (strstr(context, "需要") || strstr(context, "创建") ||
                strstr(context, "add") || strstr(context, "create")) {
                return true;
            }
            break;
            
        case DECISION_GENERATE_TEXT:
            // 如果上下文包含"说话"或"对话"，则相关
            if (strstr(context, "说话") || strstr(context, "对话") ||
                strstr(context, "speak") || strstr(context, "dialog")) {
                return true;
            }
            break;
            
        default:
            // 默认相关
            return true;
    }
    
    // 默认情况下接受
    return true;
}

// ==================== 本地决策层（纯规则判断，无AI） ====================

DecisionProposal* ai_local_decide(const char* context, DecisionType type) {
    // 本地决策 = 纯规则判断，不涉及任何AI
    // 只有条件逻辑、查表、简单数学运算
    
    DecisionProposal* proposal = (DecisionProposal*)calloc(1, sizeof(DecisionProposal));
    if (!proposal) return NULL;
    
    proposal->id = g_ai_agents->proposal_count;
    proposal->type = type;
    proposal->is_ai_generated = false;  // 本地决策不是AI
    strncpy(proposal->proposer_id, "local_rules", 31);
    
    // 纯规则决策逻辑
    switch (type) {
        case DECISION_CREATE_NODE:
            // 规则1: 检查当前节点数量
            if (g_world && g_world->node_count >= MAX_NODES) {
                proposal->confidence = 0;
                strcpy(proposal->reasoning, "节点数量已达上限");
                break;
            }
            
            // 规则2: 根据玩家行为计算位置
            {
                float base_x = 0, base_y = 0;
                
                // 如果有玩家位置信息，在玩家附近生成
                if (g_engine) {
                    base_x = g_engine->mouse_world_pos.x;
                    base_y = g_engine->mouse_world_pos.y;
                }
                
                // 规则3: 添加基于时间的偏移（纯数学）
                float time_offset = (float)SDL_GetTicks() * 0.001f;
                float offset_x = sinf(time_offset) * 50;
                float offset_y = cosf(time_offset * 0.7f) * 50;
                
                // 规则4: 边界检查
                float final_x = base_x + offset_x;
                float final_y = base_y + offset_y;
                final_x = fmaxf(-480, fminf(480, final_x));
                final_y = fmaxf(-280, fminf(280, final_y));
                
                proposal->content.create_node.position = (Vec2){final_x, final_y};
            }
            
            // 规则5: 节点类型根据上下文决定
            {
                int node_type = NODE_DEFAULT;
                
                // 纯字符串匹配规则
                if (strstr(context, "心") || strstr(context, "heart")) {
                    node_type = NODE_HEART;
                } else if (strstr(context, "连接") || strstr(context, "connect")) {
                    node_type = NODE_DEFAULT;
                } else if (strstr(context, "记忆") || strstr(context, "memory")) {
                    node_type = NODE_MEMORY;
                }
                // 默认规则：根据当前时间选择类型
                else {
                    int hour = (SDL_GetTicks() / 3600000) % 24;
                    if (hour >= 6 && hour < 12) {
                        node_type = NODE_DEFAULT;
                    } else if (hour >= 12 && hour < 18) {
                        node_type = NODE_DEFAULT;
                    } else if (hour >= 18 && hour < 22) {
                        node_type = NODE_MEMORY;
                    } else {
                        node_type = NODE_HEART;
                    }
                }
                
                proposal->content.create_node.node_type = node_type;
            }
            
            // 规则6: 标签根据类型决定（查表）
            {
                const char* type_labels[] = {
                    "节点",      // NODE_DEFAULT
                    "连接点",    // NODE_DEFAULT
                    "记忆",      // NODE_MEMORY
                    "心"         // NODE_HEART
                };
                int label_idx = proposal->content.create_node.node_type;
                if (label_idx >= 0 && label_idx < 4) {
                    strcpy(proposal->content.create_node.label, type_labels[label_idx]);
                } else {
                    strcpy(proposal->content.create_node.label, "节点");
                }
            }
            
            // 规则7: 信心度计算（纯公式）
            {
                float base_confidence = 0.7f;
                
                // 根据玩家活动程度调整
                int recent_connections = g_engine ? g_engine->connection_count : 0;
                if (recent_connections > 5) {
                    base_confidence += 0.1f;
                }
                if (recent_connections > 10) {
                    base_confidence += 0.1f;
                }
                
                // 限制范围
                proposal->confidence = fminf(1.0f, base_confidence);
            }
            
            strcpy(proposal->reasoning, "基于规则判断：玩家行为 + 时间 + 上下文匹配");
            break;
            
        case DECISION_GENERATE_TEXT:
            // 规则1: 检查是否有缓存的响应
            if (g_ai_agents->cache.cache_count > 0) {
                // 规则2: 根据上下文选择最匹配的缓存
                int best_idx = 0;
                int best_score = -1;
                
                for (int i = 0; i < g_ai_agents->cache.cache_count; i++) {
                    int score = 0;
                    const char* cached = g_ai_agents->cache.cached_responses[i];
                    
                    // 简单的关键词匹配规则
                    if (strstr(context, "沉默") && strstr(cached, "沉默")) score += 3;
                    if (strstr(context, "连接") && strstr(cached, "连接")) score += 3;
                    if (strstr(context, "心") && strstr(cached, "心")) score += 2;
                    
                    if (score > best_score) {
                        best_score = score;
                        best_idx = i;
                    }
                }
                
                strcpy(proposal->content.generate_text.text,
                    g_ai_agents->cache.cached_responses[best_idx]);
            } else {
                // 规则3: 从预设响应表中选择
                // 根据上下文关键词选择
                const char* response_table[] = {
                    "……",
                    "你还在这里。",
                    "我感觉到你了。",
                    "这个世界……在变化。",
                    "你听到了吗？",
                    "外面的声音，很远。",
                    "……我等了很久。"
                };
                int table_size = sizeof(response_table) / sizeof(response_table[0]);
                
                // 规则4: 根据时间选择（确保确定性）
                int idx = (SDL_GetTicks() / 1000) % table_size;
                
                // 规则5: 如果上下文有特定关键词，覆盖选择
                if (strstr(context, "沉默")) {
                    idx = 0;  // "……"
                } else if (strstr(context, "等待") || strstr(context, "等")) {
                    idx = 6;  // "……我等了很久。"
                } else if (strstr(context, "连接")) {
                    idx = 2;  // "我感觉到你了。"
                }
                
                strcpy(proposal->content.generate_text.text, response_table[idx]);
            }
            
            // 规则6: 说话者根据场景决定
            {
                const char* speaker = "草纸花";  // 默认
                
                // 规则：根据上下文决定说话者
                if (strstr(context, "图特") || strstr(context, "Tooter")) {
                    speaker = "图特";
                } else if (strstr(context, "系统") || strstr(context, "system")) {
                    speaker = "系统";
                }
                
                strcpy(proposal->content.generate_text.speaker, speaker);
            }
            
            proposal->confidence = 0.85f;
            strcpy(proposal->reasoning, "基于规则判断：上下文关键词匹配 + 预设响应表");
            break;
            
        case DECISION_CREATE_CONNECTION:
            // 规则1: 检查是否有足够的节点
            if (!g_world || g_world->node_count < 2) {
                proposal->confidence = 0;
                strcpy(proposal->reasoning, "节点数量不足以创建连接");
                break;
            }
            
            // 规则2: 找到最近的两个未连接节点
            {
                int node_a = -1, node_b = -1;
                float min_dist = 1000000;
                
                for (int i = 0; i < g_world->node_count; i++) {
                    for (int j = i + 1; j < g_world->node_count; j++) {
                        // 检查是否已连接
                        bool already_connected = false;
                        for (int k = 0; k < g_world->connection_count; k++) {
                            Connection3D* c = &g_world->connections[k];
                            if ((c->node_a == i && c->node_b == j) ||
                                (c->node_a == j && c->node_b == i)) {
                                already_connected = true;
                                break;
                            }
                        }
                        
                        if (already_connected) continue;
                        
                        // 计算距离
                        Node3D* na = g_world->nodes[i];
                        Node3D* nb = g_world->nodes[j];
                        if (!na || !nb) continue;
                        
                        float dx = na->position.x - nb->position.x;
                        float dy = na->position.y - nb->position.y;
                        float dist = sqrtf(dx * dx + dy * dy);
                        
                        // 规则3: 距离阈值检查
                        if (dist < 200 && dist < min_dist) {
                            min_dist = dist;
                            node_a = i;
                            node_b = j;
                        }
                    }
                }
                
                if (node_a >= 0 && node_b >= 0) {
                    proposal->content.create_connection.node_a = node_a;
                    proposal->content.create_connection.node_b = node_b;
                    proposal->confidence = 0.75f;
                    strcpy(proposal->reasoning, "基于规则判断：找到最近的两个未连接节点");
                } else {
                    proposal->confidence = 0.3f;
                    strcpy(proposal->reasoning, "没有找到合适的节点对");
                }
            }
            break;
            
        default:
            // 默认规则
            proposal->confidence = 0.5f;
            strcpy(proposal->reasoning, "默认规则：类型未知，使用保守置信度");
            break;
    }
    
    g_ai_agents->proposer_stats.proposals_made++;
    g_ai_agents->proposer_stats.average_confidence = 
        (g_ai_agents->proposer_stats.average_confidence * 
         (g_ai_agents->proposer_stats.proposals_made - 1) + proposal->confidence) /
        g_ai_agents->proposer_stats.proposals_made;
    
    return proposal;
}

ValidationFeedback ai_local_validate(DecisionProposal* proposal) {
    // 本地验证 = 纯规则检查，无AI
    
    ValidationFeedback feedback = {0};
    
    if (!proposal) {
        feedback.status = DECISION_REJECTED;
        strcpy(feedback.rejection_reason, "空提议");
        return feedback;
    }
    
    feedback.proposal_id = proposal->id;
    
    // 规则检查（纯条件判断）
    if (!ai_validator_check_rules(proposal)) {
        feedback.status = DECISION_REJECTED;
        strcpy(feedback.rejection_reason, "违反世界规则");
        g_ai_agents->validator_stats.rejections++;
        return feedback;
    }
    
    // 连贯性检查（纯逻辑判断）
    if (!ai_validator_check_coherence(proposal)) {
        feedback.status = DECISION_REJECTED;
        strcpy(feedback.rejection_reason, "提议不连贯");
        g_ai_agents->validator_stats.rejections++;
        return feedback;
    }
    
    // 信心度检查（纯数值比较）
    if (proposal->confidence < g_ai_agents->confidence_threshold) {
        feedback.status = DECISION_NEEDS_CLARIFICATION;
        strcpy(feedback.clarification_question, "信心度不足，需要更多上下文");
        g_ai_agents->validator_stats.clarifications_requested++;
        return feedback;
    }
    
    // 所有规则通过
    feedback.status = DECISION_APPROVED;
    g_ai_agents->validator_stats.approvals++;
    g_ai_agents->validator_stats.validations_done++;
    
    strncpy(feedback.validator_id, "local_rules_validator", 31);
    
    return feedback;
}

// ==================== 外部决策层（真正的AI） ====================

DecisionProposal* ai_external_decide(const char* context, DecisionType type) {
    // 外部决策 = 调用真正的AI API
    // TODO: 实现HTTP请求到AI服务
    
    SDL_Log("[AI] 请求外部AI决策: type=%d, context=%s", type, context);
    
    // 创建提议结构
    DecisionProposal* proposal = (DecisionProposal*)calloc(1, sizeof(DecisionProposal));
    if (!proposal) return NULL;
    
    proposal->id = g_ai_agents->proposal_count;
    proposal->type = type;
    proposal->is_ai_generated = true;  // 标记为AI生成
    strncpy(proposal->proposer_id, "external_ai", 31);
    
    // 构建请求
    // char request_body[2048];
    // snprintf(request_body, sizeof(request_body),
    //     "{\"context\": \"%s\", \"type\": %d}", context, type);
    
    // TODO: 发送HTTP POST请求到配置的API端点
    // const char* api_url = g_config->ai.external_decision.api_endpoint;
    // const char* api_key = g_config->ai.external_decision.api_key;
    
    // curl或其他HTTP客户端发送请求
    // 解析响应并填充proposal
    
    // 临时：模拟AI响应（实际应删除这段，改为真正的API调用）
    SDL_Log("[AI] 外部AI暂未配置，返回NULL以触发回退");
    
    free(proposal);
    return NULL;  // 返回NULL会触发回退到本地决策
}

ValidationFeedback ai_external_validate(DecisionProposal* proposal) {
    // 外部验证 = 调用真正的AI API进行验证
    // TODO: 实现HTTP请求到AI服务
    
    SDL_Log("[AI] 请求外部AI验证: proposal_id=%d", proposal ? proposal->id : -1);
    
    // TODO: 发送提议到AI服务进行验证
    // AI可以判断提议是否合理、是否符合上下文等
    
    // 临时：回退到本地规则验证
    return ai_local_validate(proposal);
}

// ==================== 体验签名 ====================

void ai_apply_signature(char* text, int text_len) {
    if (!text || !g_config) return;
    
    // 只有AI生成的内容才需要体验签名
    // 本地规则生成的不需要
    
    // 随机添加微小的文字偏移（体验签名）
    if (random_float(0, 1) < g_config->ai.experience_signatures.text_offset_probability) {
        // 添加特殊字符或空格变体
        int pos = random_int(0, text_len - 1);
        if (text[pos] == ' ') {
            text[pos] = ' '; // 保持空格，但可以换成其他
        }
    }
}

void ai_apply_visual_signature(Vec2* pos) {
    if (!pos || !g_config) return;
    
    // 添加像素抖动（AI体验签名）
    float tremor = g_config->ai.experience_signatures.pixel_tremor_max;
    pos->x += random_float(-tremor, tremor);
    pos->y += random_float(-tremor, tremor);
}

float ai_get_noise_layer_volume(void) {
    if (!g_config) return 0;
    return g_config->ai.experience_signatures.noise_layer_volume;
}

// ==================== 草纸花反应 ====================

const char* ai_get_grassflower_reaction(int event_type) {
    if (event_type < 0 || event_type > AI_EVENT_WRITE_15) return "";
    return GRASSFLOWER_REACTIONS[event_type];
}
