"""
AI工具模块 - MCTS + 神经网络决策层
===================================
AlphaZero风格架构：
- MCTS（蒙特卡洛树搜索）：传统搜索引擎
- 神经网络：策略网络 + 价值网络（决策层）

核心组件：
1. MCTS搜索算法（带UCB选择、节点扩展、反向传播）
2. 神经网络评估（策略概率 + 局面价值）
3. 特征编码
4. 自我对弈数据生成
"""

import numpy as np
import onnxruntime as ort
from copy import deepcopy
from typing import Optional, Dict, List, Tuple, Callable, Any, Set
from dataclasses import dataclass, field
from collections import defaultdict
import time
import math
import random

# ============================================================================
# 常量定义
# ============================================================================

# 棋子类型映射
PIECE_TYPE = {
    '车': 0, '马': 1, '相': 2, '仕': 3, '帅': 4,
    '炮': 5, '兵': 6,
}

# 棋子价值（静态评估用）
PIECE_VALUES = {
    '车': 1000, '马': 450, '相': 200, '象': 200,
    '仕': 200, '士': 200, '帅': 50000, '将': 50000,
    '炮': 450, '兵': 100, '卒': 100,
}

# MCTS参数
MCTS_C_PUCT = 1.5          # PUCT探索常数
MCTS_DIRICHLET_ALPHA = 0.3 # Dirichlet噪声参数
MCTS_DIRICHLET_EPS = 0.25  # 噪声权重
MCTS_VIRTUAL_LOSS = 3      # 虚拟损失（并行搜索用）

# 其他常量
INFINITY = 1000000
MOVE_ACTION_SIZE = 8100    # 10*9 * 10*9 = 8100种可能走法


# ============================================================================
# 特征编码函数
# ============================================================================

def board_to_features(board_2d: List[List[str]], current_player: str) -> np.ndarray:
    """
    将棋盘转换为神经网络输入特征
    
    输入: 棋盘二维列表 (10x9)
    输出: 特征平面 (14, 10, 9)
    """
    planes = np.zeros((14, 10, 9), dtype=np.float32)
    
    for row in range(10):
        for col in range(9):
            piece = board_2d[row][col]
            if piece == '  ':
                continue
            
            color = piece[0]
            piece_type = piece[1]
            type_idx = PIECE_TYPE.get(piece_type, 0)
            
            if color == 'R':
                plane_idx = type_idx
            else:
                plane_idx = type_idx + 7
            
            planes[plane_idx, row, col] = 1.0
    
    return planes


def board_to_features_batch(boards: List[List[List[str]]], 
                            players: List[str]) -> np.ndarray:
    """批量特征编码"""
    batch_size = len(boards)
    features = np.zeros((batch_size, 14, 10, 9), dtype=np.float32)
    
    for i, (board, player) in enumerate(zip(boards, players)):
        features[i] = board_to_features(board, player)
    
    return features


def move_to_index(move: Tuple[Tuple[int, int], Tuple[int, int]]) -> int:
    """将走法转换为索引 (0-8099)"""
    (fr, fc), (tr, tc) = move
    return (fr * 9 + fc) * 90 + (tr * 9 + tc)


def index_to_move(index: int) -> Tuple[Tuple[int, int], Tuple[int, int]]:
    """将索引转换为走法"""
    from_idx = index // 90
    to_idx = index % 90
    from_row, from_col = from_idx // 9, from_idx % 9
    to_row, to_col = to_idx // 9, to_idx % 9
    return ((from_row, from_col), (to_row, to_col))


def moves_to_indices(moves: List[Tuple]) -> List[int]:
    """批量转换走法为索引"""
    return [move_to_index(m) for m in moves]


def indices_to_moves(indices: List[int]) -> List[Tuple]:
    """批量转换索引为走法"""
    return [index_to_move(i) for i in indices]


# ============================================================================
# 棋盘操作函数
# ============================================================================

def make_move(board_2d: List[List[str]], 
              from_pos: Tuple[int, int], 
              to_pos: Tuple[int, int]) -> List[List[str]]:
    """执行走法，返回新棋盘"""
    new_board = deepcopy(board_2d)
    piece = new_board[from_pos[0]][from_pos[1]]
    new_board[to_pos[0]][to_pos[1]] = piece
    new_board[from_pos[0]][from_pos[1]] = '  '
    return new_board


def is_capture(board_2d: List[List[str]], move: Tuple) -> bool:
    """判断是否吃子"""
    (_, _), (to_row, to_col) = move
    return board_2d[to_row][to_col] != '  '


def get_captured_piece(board_2d: List[List[str]], move: Tuple) -> Optional[str]:
    """获取被吃棋子"""
    (_, _), (to_row, to_col) = move
    return board_2d[to_row][to_col] if board_2d[to_row][to_col] != '  ' else None


def board_hash(board_2d: List[List[str]], player: str) -> str:
    """计算棋盘哈希值（用于检测重复局面）"""
    return f"{player}|" + "|".join("".join(row) for row in board_2d)


# ============================================================================
# 神经网络评估器
# ============================================================================

class NeuralNetworkEvaluator:
    """
    神经网络评估器
    使用ONNX Runtime进行推理
    """
    
    def __init__(self, model_path: str = "chess_net.onnx"):
        self.session: Optional[ort.InferenceSession] = None
        self._init_model(model_path)
    
    def _init_model(self, model_path: str):
        """初始化ONNX模型"""
        try:
            # 配置ONNX Runtime选项
            sess_options = ort.SessionOptions()
            sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            sess_options.intra_op_num_threads = 2
            sess_options.inter_op_num_threads = 2
            
            self.session = ort.InferenceSession(model_path, sess_options)
            self.input_name = self.session.get_inputs()[0].name
            
            # 检查输出数量判断是单头还是双头网络
            outputs = self.session.get_outputs()
            self.is_dual_head = len(outputs) >= 2
            
            print(f"神经网络加载成功: {model_path}")
            print(f"网络类型: {'双头网络(策略+价值)' if self.is_dual_head else '单头网络(策略)'}")
            
        except Exception as e:
            print(f"神经网络加载失败: {e}")
            self.session = None
    
    def is_available(self) -> bool:
        """检查模型是否可用"""
        return self.session is not None
    
    def evaluate(self, board_2d: List[List[str]], 
                 current_player: str) -> Tuple[np.ndarray, float]:
        """
        评估单个局面
        
        Returns:
            policy: 走法概率分布 (8100,)
            value: 局面价值 [-1, 1]
        """
        if not self.is_available():
            return self._random_policy(), 0.0
        
        features = board_to_features(board_2d, current_player)
        input_tensor = features[np.newaxis, ...].astype(np.float32)
        
        outputs = self.session.run(None, {self.input_name: input_tensor})
        
        policy = outputs[0][0]  # (8100,)
        
        if self.is_dual_head and len(outputs) >= 2:
            value = float(outputs[1][0][0])  # 标量
        else:
            value = 0.0  # 单头网络无法评估价值
        
        # Softmax归一化策略
        policy = self._softmax(policy)
        
        return policy, value
    
    def evaluate_batch(self, boards: List[List[List[str]]], 
                       players: List[str]) -> Tuple[np.ndarray, np.ndarray]:
        """批量评估局面"""
        if not self.is_available():
            batch_size = len(boards)
            return np.random.softmax(np.random.randn(batch_size, 8100), axis=1), np.zeros(batch_size)
        
        features = board_to_features_batch(boards, players)
        outputs = self.session.run(None, {self.input_name: features})
        
        policy = outputs[0]  # (batch, 8100)
        
        if self.is_dual_head and len(outputs) >= 2:
            value = outputs[1].squeeze()  # (batch,)
        else:
            value = np.zeros(len(boards))
        
        # Softmax归一化
        policy = self._softmax_batch(policy)
        
        return policy, value
    
    def get_policy_logits(self, board_2d: List[List[str]], 
                          current_player: str) -> np.ndarray:
        """获取策略logits（未归一化）"""
        if not self.is_available():
            return np.random.randn(8100).astype(np.float32)
        
        features = board_to_features(board_2d, current_player)
        input_tensor = features[np.newaxis, ...].astype(np.float32)
        
        outputs = self.session.run(None, {self.input_name: input_tensor})
        return outputs[0][0]
    
    def get_legal_move_probs(self, board_2d: List[List[str]],
                             current_player: str,
                             legal_moves: List[Tuple],
                             temperature: float = 1.0) -> Dict[Tuple, float]:
        """
        获取合法走法的概率分布
        
        Args:
            board_2d: 棋盘
            current_player: 当前玩家
            legal_moves: 合法走法列表
            temperature: 温度参数（越高越随机）
        
        Returns:
            {move: probability}
        """
        policy, _ = self.evaluate(board_2d, current_player)
        
        # 提取合法走法的概率
        move_probs = {}
        for move in legal_moves:
            idx = move_to_index(move)
            move_probs[move] = policy[idx]
        
        # 温度缩放
        if temperature != 1.0 and temperature > 0:
            for move in move_probs:
                move_probs[move] = move_probs[move] ** (1.0 / temperature)
        
        # 归一化
        total = sum(move_probs.values())
        if total > 0:
            for move in move_probs:
                move_probs[move] /= total
        
        return move_probs
    
    def _softmax(self, x: np.ndarray) -> np.ndarray:
        """Softmax函数"""
        e_x = np.exp(x - np.max(x))
        return e_x / e_x.sum()
    
    def _softmax_batch(self, x: np.ndarray) -> np.ndarray:
        """批量Softmax"""
        e_x = np.exp(x - np.max(x, axis=1, keepdims=True))
        return e_x / e_x.sum(axis=1, keepdims=True)
    
    def _random_policy(self) -> np.ndarray:
        """随机策略（备用）"""
        policy = np.random.rand(8100).astype(np.float32)
        return self._softmax(policy)


# ============================================================================
# MCTS节点
# ============================================================================

@dataclass
class MCTSNode:
    """
    MCTS搜索树节点
    
    存储信息：
    - 访问次数 N
    - 累计价值 W
    - 平均价值 Q = W / N
    - 先验概率 P（来自神经网络）
    - 子节点
    """
    # 节点状态
    board: List[List[str]] = field(repr=False)
    player: str = field(repr=False)
    move: Optional[Tuple] = None  # 到达此节点的走法
    parent: Optional['MCTSNode'] = None
    
    # MCTS统计
    N: int = 0      # 访问次数
    W: float = 0.0  # 累计价值
    P: float = 0.0  # 先验概率
    
    # 子节点
    children: Dict[Tuple, 'MCTSNode'] = field(default_factory=dict)
    
    # 扩展状态
    is_expanded: bool = False
    is_terminal: bool = False
    
    # 虚拟损失（用于并行MCTS）
    virtual_loss: int = 0
    
    @property
    def Q(self) -> float:
        """平均价值"""
        if self.N == 0:
            return 0.0
        return self.W / self.N
    
    def ucb_score(self, c_puct: float, total_visits: int) -> float:
        """
        计算UCB分数（PUCT变种）
        
        UCB = Q + c_puct * P * sqrt(total_visits) / (1 + N)
        """
        if self.N == 0:
            return float('inf')
        
        exploration = c_puct * self.P * math.sqrt(total_visits) / (1 + self.N)
        return self.Q + exploration
    
    def get_board_hash(self) -> str:
        """获取棋盘哈希"""
        return board_hash(self.board, self.player)


# ============================================================================
# MCTS搜索引擎
# ============================================================================

class MCTS:
    """
    蒙特卡洛树搜索
    
    实现完整的MCTS算法：
    1. 选择（Selection）：使用UCB选择最有潜力的节点
    2. 扩展（Expansion）：扩展叶节点
    3. 评估（Evaluation）：使用神经网络评估
    4. 反向传播（Backpropagation）：更新路径上所有节点
    """
    
    def __init__(self, 
                 evaluator: NeuralNetworkEvaluator,
                 c_puct: float = MCTS_C_PUCT,
                 use_dirichlet: bool = True,
                 dirichlet_alpha: float = MCTS_DIRICHLET_ALPHA,
                 dirichlet_eps: float = MCTS_DIRICHLET_EPS):
        """
        初始化MCTS
        
        Args:
            evaluator: 神经网络评估器
            c_puct: PUCT探索常数
            use_dirichlet: 是否使用Dirichlet噪声
            dirichlet_alpha: Dirichlet参数
            dirichlet_eps: 噪声权重
        """
        self.evaluator = evaluator
        self.c_puct = c_puct
        self.use_dirichlet = use_dirichlet
        self.dirichlet_alpha = dirichlet_alpha
        self.dirichlet_eps = dirichlet_eps
        
        # 搜索统计
        self.nodes_searched = 0
        self.root: Optional[MCTSNode] = None
    
    def search(self, 
               board_2d: List[List[str]],
               current_player: str,
               get_legal_moves_func: Callable,
               num_simulations: int = 800,
               temperature: float = 1.0,
               add_noise: bool = True) -> Tuple[Optional[Tuple], Dict[Tuple, float], float]:
        """
        执行MCTS搜索
        
        Args:
            board_2d: 当前棋盘
            current_player: 当前玩家
            get_legal_moves_func: 获取合法走法的函数
            num_simulations: 模拟次数
            temperature: 温度参数（用于选择走法）
            add_noise: 是否添加Dirichlet噪声
        
        Returns:
            best_move: 最佳走法
            move_probs: 走法概率分布
            value: 局面评估值
        """
        # 初始化根节点
        self.root = MCTSNode(board=board_2d, player=current_player)
        
        # 获取合法走法
        legal_moves = get_legal_moves_func(board_2d, current_player)
        
        if not legal_moves:
            return None, {}, 0.0
        
        # 检查是否只有一个合法走法
        if len(legal_moves) == 1:
            return legal_moves[0], {legal_moves[0]: 1.0}, 0.0
        
        # 初始化根节点的先验概率
        policy, value = self.evaluator.evaluate(board_2d, current_player)
        
        # 添加Dirichlet噪声（增加探索）
        if add_noise and self.use_dirichlet:
            noise = np.random.dirichlet([self.dirichlet_alpha] * len(legal_moves))
            for i, move in enumerate(legal_moves):
                idx = move_to_index(move)
                policy[idx] = (1 - self.dirichlet_eps) * policy[idx] + self.dirichlet_eps * noise[i]
        
        # 创建初始子节点
        self._expand_node(self.root, legal_moves, policy, get_legal_moves_func)
        
        # 执行模拟
        for _ in range(num_simulations):
            self._simulate(self.root, get_legal_moves_func)
        
        # 计算走法概率分布
        move_probs = self._get_move_probabilities(self.root, temperature)
        
        # 选择最佳走法
        if temperature == 0:
            # 确定性选择（选择访问次数最多的）
            best_move = max(self.root.children.keys(), 
                          key=lambda m: self.root.children[m].N)
        else:
            # 概率性选择
            moves = list(move_probs.keys())
            probs = list(move_probs.values())
            best_move = random.choices(moves, weights=probs, k=1)[0]
        
        return best_move, move_probs, self.root.Q
    
    def _simulate(self, node: MCTSNode, get_legal_moves_func: Callable):
        """
        执行一次模拟
        
        流程：选择 -> 扩展 -> 评估 -> 反向传播
        """
        # 选择：沿着树向下走，直到叶节点
        path = [node]
        current = node
        
        while current.is_expanded and current.children:
            # 选择UCB最高的子节点
            current = self._select_child(current)
            path.append(current)
        
        # 评估
        if current.is_terminal:
            value = self._get_terminal_value(current)
        else:
            # 扩展并评估
            legal_moves = get_legal_moves_func(current.board, current.player)
            
            if not legal_moves:
                current.is_terminal = True
                value = -1.0 if current.player == self.root.player else 1.0
            else:
                policy, value = self.evaluator.evaluate(current.board, current.player)
                self._expand_node(current, legal_moves, policy, get_legal_moves_func)
        
        # 反向传播
        self._backpropagate(path, value)
    
    def _select_child(self, node: MCTSNode) -> MCTSNode:
        """选择UCB最高的子节点"""
        total_visits = sum(child.N + child.virtual_loss 
                         for child in node.children.values())
        
        best_score = -float('inf')
        best_child = None
        
        for move, child in node.children.items():
            # 计算UCB分数（考虑虚拟损失）
            score = child.ucb_score(self.c_puct, total_visits)
            score -= child.virtual_loss * 0.1  # 虚拟损失惩罚
            
            if score > best_score:
                best_score = score
                best_child = child
        
        return best_child
    
    def _expand_node(self, 
                     node: MCTSNode, 
                     legal_moves: List[Tuple],
                     policy: np.ndarray,
                     get_legal_moves_func: Callable):
        """扩展节点"""
        # 归一化合法走法的概率
        legal_probs = {}
        total = 0.0
        
        for move in legal_moves:
            idx = move_to_index(move)
            prob = policy[idx]
            legal_probs[move] = prob
            total += prob
        
        # 防止除零
        if total == 0:
            total = len(legal_moves)
            for move in legal_moves:
                legal_probs[move] = 1.0 / total
        
        # 创建子节点
        for move in legal_moves:
            # 执行走法
            new_board = make_move(node.board, move[0], move[1])
            next_player = 'B' if node.player == 'R' else 'R'
            
            child = MCTSNode(
                board=new_board,
                player=next_player,
                move=move,
                parent=node,
                P=legal_probs[move] / total
            )
            node.children[move] = child
        
        node.is_expanded = True
        self.nodes_searched += 1
    
    def _backpropagate(self, path: List[MCTSNode], value: float):
        """反向传播价值"""
        for node in reversed(path):
            # 从当前玩家的视角更新
            # 如果节点玩家与根节点玩家相同，value为正
            # 否则value为负（对手的优势）
            if node.player == self.root.player:
                node.W += value
            else:
                node.W -= value
            
            node.N += 1
    
    def _get_terminal_value(self, node: MCTSNode) -> float:
        """获取终局价值"""
        # 简单处理：假设当前玩家输
        return -1.0 if node.player == self.root.player else 1.0
    
    def _get_move_probabilities(self, node: MCTSNode, 
                                temperature: float) -> Dict[Tuple, float]:
        """计算走法概率分布"""
        move_probs = {}
        
        if temperature == 0:
            # 确定性：只有最高访问次数的走法概率为1
            total_visits = sum(child.N for child in node.children.values())
            for move, child in node.children.items():
                move_probs[move] = child.N / total_visits if total_visits > 0 else 0
        else:
            # 按访问次数的比例，带温度
            total = 0.0
            for move, child in node.children.items():
                prob = child.N ** (1.0 / temperature)
                move_probs[move] = prob
                total += prob
            
            # 归一化
            if total > 0:
                for move in move_probs:
                    move_probs[move] /= total
        
        return move_probs


# ============================================================================
# AlphaZero风格AI引擎
# ============================================================================

class AlphaZeroAI:
    """
    AlphaZero风格AI引擎
    
    结合：
    - MCTS搜索（传统搜索算法）
    - 神经网络（深度学习决策层）
    """
    
    def __init__(self, 
                 model_path: str = "chess_net.onnx",
                 num_simulations: int = 800,
                 c_puct: float = MCTS_C_PUCT,
                 temperature: float = 1.0,
                 use_dirichlet: bool = True):
        """
        初始化AI引擎
        
        Args:
            model_path: 神经网络模型路径
            num_simulations: MCTS模拟次数
            c_puct: PUCT探索常数
            temperature: 温度参数
            use_dirichlet: 是否使用Dirichlet噪声
        """
        # 神经网络评估器
        self.evaluator = NeuralNetworkEvaluator(model_path)
        
        # MCTS搜索引擎
        self.mcts = MCTS(
            evaluator=self.evaluator,
            c_puct=c_puct,
            use_dirichlet=use_dirichlet
        )
        
        # 参数
        self.num_simulations = num_simulations
        self.temperature = temperature
        
        # 统计
        self.total_searches = 0
        self.total_time = 0.0
    
    def get_best_move(self,
                      board_2d: List[List[str]],
                      current_player: str,
                      get_legal_moves_func: Callable,
                      num_simulations: Optional[int] = None,
                      temperature: Optional[float] = None) -> Optional[Tuple]:
        """
        获取最佳走法
        
        Args:
            board_2d: 棋盘
            current_player: 当前玩家
            get_legal_moves_func: 获取合法走法的函数
            num_simulations: 模拟次数（可选，覆盖默认值）
            temperature: 温度参数（可选，覆盖默认值）
        
        Returns:
            最佳走法 ((from_row, from_col), (to_row, to_col))
        """
        start_time = time.time()
        
        num_sims = num_simulations or self.num_simulations
        temp = temperature if temperature is not None else self.temperature
        
        # 训练时使用噪声，对弈时不使用
        add_noise = (temp > 0)
        
        best_move, _, _ = self.mcts.search(
            board_2d, current_player, get_legal_moves_func,
            num_simulations=num_sims,
            temperature=temp,
            add_noise=add_noise
        )
        
        # 更新统计
        self.total_searches += 1
        self.total_time += time.time() - start_time
        
        return best_move
    
    def get_move_with_policy(self,
                             board_2d: List[List[str]],
                             current_player: str,
                             get_legal_moves_func: Callable,
                             num_simulations: Optional[int] = None,
                             temperature: Optional[float] = None) -> Tuple[Optional[Tuple], Dict[Tuple, float], float]:
        """
        获取最佳走法及完整策略分布（用于训练）
        
        Returns:
            best_move: 最佳走法
            move_probs: 走法概率分布（MCTS搜索后的）
            value: 局面评估值
        """
        num_sims = num_simulations or self.num_simulations
        temp = temperature if temperature is not None else self.temperature
        
        return self.mcts.search(
            board_2d, current_player, get_legal_moves_func,
            num_simulations=num_sims,
            temperature=temp,
            add_noise=True
        )
    
    def get_policy_target(self,
                          board_2d: List[List[str]],
                          current_player: str,
                          get_legal_moves_func: Callable,
                          num_simulations: int = 800) -> np.ndarray:
        """
        获取策略目标（用于训练）
        
        返回完整的8100维概率分布
        """
        _, move_probs, _ = self.mcts.search(
            board_2d, current_player, get_legal_moves_func,
            num_simulations=num_simulations,
            temperature=1.0,
            add_noise=True
        )
        
        # 构建完整概率分布
        policy = np.zeros(8100, dtype=np.float32)
        for move, prob in move_probs.items():
            idx = move_to_index(move)
            policy[idx] = prob
        
        return policy
    
    def evaluate_position(self,
                          board_2d: List[List[str]],
                          current_player: str) -> Tuple[np.ndarray, float]:
        """直接使用神经网络评估局面"""
        return self.evaluator.evaluate(board_2d, current_player)
    
    def is_model_available(self) -> bool:
        """检查模型是否可用"""
        return self.evaluator.is_available()


# ============================================================================
# 自我对弈数据生成
# ============================================================================

@dataclass
class SelfPlayGame:
    """自我对弈游戏数据"""
    states: List[np.ndarray]          # 棋盘特征
    players: List[str]                # 每步的玩家
    policies: List[np.ndarray]        # MCTS策略分布
    moves: List[Tuple]                # 实际走的步
    result: Optional[float] = None    # 游戏结果 (+1红胜, -1黑胜, 0和棋)


class SelfPlayWorker:
    """
    自我对弈工作者
    
    用于生成训练数据
    """
    
    def __init__(self, 
                 ai: AlphaZeroAI,
                 temperature_initial: float = 1.0,
                 temperature_threshold: int = 30,
                 temperature_final: float = 0.0):
        """
        Args:
            ai: AI引擎
            temperature_initial: 初始温度
            temperature_threshold: 在多少步后降低温度
            temperature_final: 最终温度
        """
        self.ai = ai
        self.temperature_initial = temperature_initial
        self.temperature_threshold = temperature_threshold
        self.temperature_final = temperature_final
    
    def play_game(self,
                  get_legal_moves_func: Callable,
                  make_move_func: Callable,
                  check_game_over_func: Callable,
                  initial_board: List[List[str]]) -> SelfPlayGame:
        """
        执行一局自我对弈
        
        Args:
            get_legal_moves_func: 获取合法走法的函数
            make_move_func: 执行走法的函数
            check_game_over_func: 检查游戏是否结束的函数
            initial_board: 初始棋盘
        
        Returns:
            SelfPlayGame: 游戏数据
        """
        game = SelfPlayGame(states=[], players=[], policies=[], moves=[])
        
        board = deepcopy(initial_board)
        player = 'R'
        move_count = 0
        
        while True:
            # 检查游戏是否结束
            game_over, result = check_game_over_func(board, player)
            if game_over:
                game.result = result
                break
            
            # 确定温度
            if move_count < self.temperature_threshold:
                temperature = self.temperature_initial
            else:
                temperature = self.temperature_final
            
            # 获取策略
            policy = self.ai.get_policy_target(
                board, player, get_legal_moves_func,
                num_simulations=400  # 自我对弈用较少模拟
            )
            
            # 存储状态
            game.states.append(board_to_features(board, player))
            game.players.append(player)
            game.policies.append(policy)
            
            # 选择走法
            legal_moves = get_legal_moves_func(board, player)
            if not legal_moves:
                game.result = -1.0 if player == 'R' else 1.0
                break
            
            # 按策略采样走法
            move_probs = []
            for move in legal_moves:
                idx = move_to_index(move)
                move_probs.append(policy[idx])
            
            # 温度采样
            if temperature > 0:
                move = random.choices(legal_moves, weights=move_probs, k=1)[0]
            else:
                # 选择最高概率的走法
                max_idx = np.argmax(move_probs)
                move = legal_moves[max_idx]
            
            game.moves.append(move)
            
            # 执行走法
            board = make_move_func(board, move)
            player = 'B' if player == 'R' else 'R'
            move_count += 1
        
        return game
    
    @staticmethod
    def game_to_training_data(game: SelfPlayGame) -> List[Dict]:
        """
        将游戏数据转换为训练数据格式
        
        Returns:
            [{'features': np.ndarray, 'policy': np.ndarray, 'value': float}, ...]
        """
        training_data = []
        
        for i, (state, player, policy) in enumerate(zip(
            game.states, game.players, game.policies
        )):
            # 计算价值（从当前玩家视角）
            if game.result is None:
                value = 0.0
            elif player == 'R':
                value = game.result
            else:
                value = -game.result
            
            training_data.append({
                'features': state,
                'policy': policy,
                'value': value
            })
        
        return training_data


# ============================================================================
# 简单接口（向后兼容）
# ============================================================================

def choose_best_move_with_search(session: ort.InferenceSession,
                                  board_2d: List[List[str]],
                                  current_player: str,
                                  get_legal_moves_func: Callable,
                                  search_depth: int = 2) -> Optional[Tuple]:
    """
    使用MCTS搜索选择最佳走法
    
    兼容旧接口
    """
    # 创建临时评估器
    evaluator = NeuralNetworkEvaluator()
    evaluator.session = session
    
    # 创建MCTS
    mcts = MCTS(evaluator=evaluator)
    
    # 执行搜索
    # 模拟次数与搜索深度相关
    num_simulations = 100 * search_depth
    
    best_move, _, _ = mcts.search(
        board_2d, current_player, get_legal_moves_func,
        num_simulations=num_simulations,
        temperature=0.0,  # 确定性选择
        add_noise=False
    )
    
    return best_move


def choose_best_move_by_model_simple(session: ort.InferenceSession,
                                     board_2d: List[List[str]],
                                     current_player: str,
                                     legal_moves: List[Tuple]) -> Optional[Tuple]:
    """
    简单选择：仅使用神经网络策略（不搜索）
    """
    if not legal_moves:
        return None
    
    # 获取策略
    policy, _ = session.run(
        None, 
        {'input': board_to_features(board_2d, current_player)[np.newaxis, ...].astype(np.float32)}
    )
    policy = policy[0]
    
    # 找到最高概率的合法走法
    best_move = None
    best_prob = -float('inf')
    
    for move in legal_moves:
        idx = move_to_index(move)
        if policy[idx] > best_prob:
            best_prob = policy[idx]
            best_move = move
    
    return best_move


def get_model_logits_for_moves(session: ort.InferenceSession,
                               board_2d: List[List[str]],
                               current_player: str,
                               legal_moves: List[Tuple]) -> Dict[Tuple, float]:
    """获取合法走法的logits值"""
    features = board_to_features(board_2d, current_player)
    input_tensor = features[np.newaxis, ...].astype(np.float32)
    
    outputs = session.run(None, {'input': input_tensor})
    logits = outputs[0][0]
    
    move_logits = {}
    for move in legal_moves:
        idx = move_to_index(move)
        move_logits[move] = float(logits[idx])
    
    return move_logits


def evaluate_position(board_2d: List[List[str]],
                      current_player: str,
                      session: ort.InferenceSession,
                      get_legal_moves_func: Callable) -> float:
    """评估局面"""
    evaluator = NeuralNetworkEvaluator()
    evaluator.session = session
    
    policy, value = evaluator.evaluate(board_2d, current_player)
    return value


# ============================================================================
# 创建AI引擎的工厂函数
# ============================================================================

def create_alpha_zero_ai(model_path: str = "chess_net.onnx",
                         num_simulations: int = 800,
                         c_puct: float = MCTS_C_PUCT,
                         temperature: float = 1.0) -> AlphaZeroAI:
    """
    创建AlphaZero风格AI引擎
    
    Args:
        model_path: 模型路径
        num_simulations: MCTS模拟次数
        c_puct: PUCT探索常数
        temperature: 温度参数
    
    Returns:
        AlphaZeroAI实例
    """
    return AlphaZeroAI(
        model_path=model_path,
        num_simulations=num_simulations,
        c_puct=c_puct,
        temperature=temperature
    )


# ============================================================================
# 测试代码
# ============================================================================

if __name__ == "__main__":
    print("MCTS + 神经网络 测试")
    print("=" * 60)
    
    # 测试特征编码
    test_board = [['  ' for _ in range(9)] for _ in range(10)]
    test_board[9] = ['R车', 'R马', 'R相', 'R仕', 'R帅', 'R仕', 'R相', 'R马', 'R车']
    
    features = board_to_features(test_board, 'R')
    print(f"特征形状: {features.shape}")
    print(f"特征非零元素: {np.count_nonzero(features)}")
    
    # 测试走法编码
    test_move = ((9, 0), (7, 0))  # 车向前走
    idx = move_to_index(test_move)
    recovered = index_to_move(idx)
    print(f"走法编码: {test_move} -> {idx} -> {recovered}")
    
    # 测试神经网络评估器（如果模型存在）
    print("\n测试神经网络评估器...")
    evaluator = NeuralNetworkEvaluator("chess_net.onnx")
    
    if evaluator.is_available():
        policy, value = evaluator.evaluate(test_board, 'R')
        print(f"策略形状: {policy.shape}")
        print(f"策略和: {policy.sum():.4f}")
        print(f"价值: {value:.4f}")
    else:
        print("模型不可用，跳过评估测试")
    
    print("\n测试完成!")