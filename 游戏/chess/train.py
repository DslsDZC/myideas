"""
AlphaZero风格自我博弈训练脚本
==============================
训练流程：
1. 自我博弈生成数据（MCTS + 神经网络）
2. 数据存储到经验回放缓冲区
3. 从缓冲区采样训练神经网络
4. 评估新模型，保留最优版本
5. 导出ONNX模型用于推理

使用方法：
    python train.py --num_workers 4 --buffer_size 100000 --batch_size 512
"""

import os
import sys
import time
import random
import argparse
import pickle
import json
from datetime import datetime
from collections import deque
from typing import List, Dict, Tuple, Optional, Callable
from copy import deepcopy

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader
from torch.utils.tensorboard import SummaryWriter

# 导入自定义模块
from model import ChessNetZero, ChessNetZeroLite, create_model, AlphaZeroLoss
from ai_utils import (
    board_to_features, move_to_index, index_to_move,
    make_move, PIECE_TYPE, PIECE_VALUES,
    AlphaZeroAI, SelfPlayWorker, SelfPlayGame
)


# ============================================================================
# 中国象棋游戏环境（简化版，用于训练）
# ============================================================================

class ChessEnv:
    """中国象棋游戏环境"""
    
    def __init__(self):
        self.board = None
        self.current_player = None
        self.move_count = 0
        self.history = []
        self.reset()
    
    def reset(self):
        """重置棋盘"""
        self.board = self._init_board()
        self.current_player = 'R'
        self.move_count = 0
        self.history = []
        return self.board, self.current_player
    
    def _init_board(self):
        """初始化棋盘"""
        board = [['  ' for _ in range(9)] for _ in range(10)]
        
        # 黑方（上方）
        board[0] = ['B车', 'B马', 'B象', 'B士', 'B将', 'B士', 'B象', 'B马', 'B车']
        board[2][1] = 'B炮'
        board[2][7] = 'B炮'
        for i in [0, 2, 4, 6, 8]:
            board[3][i] = 'B卒'
        
        # 红方（下方）
        board[9] = ['R车', 'R马', 'R相', 'R仕', 'R帅', 'R仕', 'R相', 'R马', 'R车']
        board[7][1] = 'R炮'
        board[7][7] = 'R炮'
        for i in [0, 2, 4, 6, 8]:
            board[6][i] = 'R兵'
        
        return board
    
    def get_legal_moves(self, board: List[List[str]] = None, 
                        player: str = None) -> List[Tuple]:
        """获取所有合法走法"""
        if board is None:
            board = self.board
        if player is None:
            player = self.current_player
        
        legal_moves = []
        for from_row in range(10):
            for from_col in range(9):
                piece = board[from_row][from_col]
                if piece != '  ' and piece[0] == player:
                    for to_row in range(10):
                        for to_col in range(9):
                            move = ((from_row, from_col), (to_row, to_col))
                            if self._is_valid_move(move, board, player):
                                legal_moves.append(move)
        
        return legal_moves
    
    def _is_valid_move(self, move: Tuple, board: List[List[str]], 
                       player: str) -> bool:
        """检查走法是否合法"""
        (from_row, from_col), (to_row, to_col) = move
        
        # 边界检查
        if not (0 <= from_row < 10 and 0 <= from_col < 9 and
                0 <= to_row < 10 and 0 <= to_col < 9):
            return False
        
        # 不能不动
        if from_row == to_row and from_col == to_col:
            return False
        
        from_piece = board[from_row][from_col]
        to_piece = board[to_row][to_col]
        
        # 必须有棋子
        if from_piece == '  ':
            return False
        
        # 必须是己方棋子
        if from_piece[0] != player:
            return False
        
        # 不能吃己方棋子
        if to_piece != '  ' and to_piece[0] == player:
            return False
        
        # 检查棋子走法
        piece_type = from_piece[1]
        valid = self._check_piece_move(piece_type, move, board, player)
        
        if not valid:
            return False
        
        # 检查是否被将军
        new_board = self._make_move_copy(board, move)
        if self._is_in_check(new_board, player):
            return False
        
        return True
    
    def _check_piece_move(self, piece_type: str, move: Tuple,
                          board: List[List[str]], player: str) -> bool:
        """检查特定棋子的走法"""
        (from_row, from_col), (to_row, to_col) = move
        row_diff = to_row - from_row
        col_diff = abs(to_col - from_col)
        is_red = (player == 'R')
        
        if piece_type == '车':
            return self._check_rook_move(move, board)
        
        elif piece_type == '马':
            return self._check_knight_move(move, board)
        
        elif piece_type in ['相', '象']:
            return self._check_bishop_move(move, board, is_red)
        
        elif piece_type in ['仕', '士']:
            return self._check_advisor_move(move, board, is_red)
        
        elif piece_type in ['帅', '将']:
            # 检查是否是将帅对面
            to_piece = board[to_row][to_col]
            if to_piece in ['R帅', 'B将']:
                return self._check_king_face_move(move, board)
            return self._check_king_move(move, board, is_red)
        
        elif piece_type == '炮':
            return self._check_cannon_move(move, board)
        
        elif piece_type in ['兵', '卒']:
            return self._check_pawn_move(move, board, is_red)
        
        return False
    
    def _check_rook_move(self, move: Tuple, board: List[List[str]]) -> bool:
        """检查车"""
        (from_row, from_col), (to_row, to_col) = move
        
        if from_row != to_row and from_col != to_col:
            return False
        
        if from_row == to_row:
            start, end = min(from_col, to_col), max(from_col, to_col)
            for col in range(start + 1, end):
                if board[from_row][col] != '  ':
                    return False
        else:
            start, end = min(from_row, to_row), max(from_row, to_row)
            for row in range(start + 1, end):
                if board[row][from_col] != '  ':
                    return False
        
        return True
    
    def _check_knight_move(self, move: Tuple, board: List[List[str]]) -> bool:
        """检查马"""
        (from_row, from_col), (to_row, to_col) = move
        row_diff = abs(to_row - from_row)
        col_diff = abs(to_col - from_col)
        
        if not ((row_diff == 2 and col_diff == 1) or (row_diff == 1 and col_diff == 2)):
            return False
        
        # 检查蹩马腿
        if row_diff == 2:
            middle_row = (from_row + to_row) // 2
            if board[middle_row][from_col] != '  ':
                return False
        else:
            middle_col = (from_col + to_col) // 2
            if board[from_row][middle_col] != '  ':
                return False
        
        return True
    
    def _check_bishop_move(self, move: Tuple, board: List[List[str]], 
                           is_red: bool) -> bool:
        """检查相/象"""
        (from_row, from_col), (to_row, to_col) = move
        row_diff = abs(to_row - from_row)
        col_diff = abs(to_col - from_col)
        
        if row_diff != 2 or col_diff != 2:
            return False
        
        # 不能过河
        if is_red and to_row > 4:
            return False
        if not is_red and to_row < 5:
            return False
        
        # 检查塞象眼
        middle_row = (from_row + to_row) // 2
        middle_col = (from_col + to_col) // 2
        if board[middle_row][middle_col] != '  ':
            return False
        
        return True
    
    def _check_advisor_move(self, move: Tuple, board: List[List[str]], 
                            is_red: bool) -> bool:
        """检查仕/士"""
        (from_row, from_col), (to_row, to_col) = move
        row_diff = abs(to_row - from_row)
        col_diff = abs(to_col - from_col)
        
        if row_diff != 1 or col_diff != 1:
            return False
        
        # 必须在九宫内
        if is_red:
            if not (7 <= to_row <= 9 and 3 <= to_col <= 5):
                return False
        else:
            if not (0 <= to_row <= 2 and 3 <= to_col <= 5):
                return False
        
        return True
    
    def _check_king_move(self, move: Tuple, board: List[List[str]], 
                         is_red: bool) -> bool:
        """检查帅/将"""
        (from_row, from_col), (to_row, to_col) = move
        row_diff = abs(to_row - from_row)
        col_diff = abs(to_col - from_col)
        
        if not ((row_diff == 1 and col_diff == 0) or (row_diff == 0 and col_diff == 1)):
            return False
        
        # 必须在九宫内
        if is_red:
            if not (7 <= to_row <= 9 and 3 <= to_col <= 5):
                return False
        else:
            if not (0 <= to_row <= 2 and 3 <= to_col <= 5):
                return False
        
        return True
    
    def _check_king_face_move(self, move: Tuple, board: List[List[str]]) -> bool:
        """检查将帅对面（飞将）"""
        (from_row, from_col), (to_row, to_col) = move
        
        if from_col != to_col:
            return False
        
        start, end = min(from_row, to_row), max(from_row, to_row)
        for row in range(start + 1, end):
            if board[row][from_col] != '  ':
                return False
        
        return True
    
    def _check_cannon_move(self, move: Tuple, board: List[List[str]]) -> bool:
        """检查炮"""
        (from_row, from_col), (to_row, to_col) = move
        to_piece = board[to_row][to_col]
        
        if from_row != to_row and from_col != to_col:
            return False
        
        # 计算中间棋子数
        piece_count = 0
        if from_row == to_row:
            start, end = min(from_col, to_col), max(from_col, to_col)
            for col in range(start + 1, end):
                if board[from_row][col] != '  ':
                    piece_count += 1
        else:
            start, end = min(from_row, to_row), max(from_row, to_row)
            for row in range(start + 1, end):
                if board[row][from_col] != '  ':
                    piece_count += 1
        
        # 吃子需要隔一个棋子，不吃不能隔
        if to_piece != '  ':
            return piece_count == 1
        else:
            return piece_count == 0
    
    def _check_pawn_move(self, move: Tuple, board: List[List[str]], 
                         is_red: bool) -> bool:
        """检查兵/卒"""
        (from_row, from_col), (to_row, to_col) = move
        row_diff = to_row - from_row
        col_diff = abs(to_col - from_col)
        
        if is_red:
            # 红兵只能向前（向上）
            if row_diff > 0:
                return False
            
            # 过河前只能直走
            if from_row > 4:
                return row_diff == -1 and col_diff == 0
            
            # 过河后可以横走
            if row_diff == -1 and col_diff == 0:
                return True
            if row_diff == 0 and col_diff == 1:
                return True
            return False
        else:
            # 黑卒只能向前（向下）
            if row_diff < 0:
                return False
            
            # 过河前只能直走
            if from_row < 5:
                return row_diff == 1 and col_diff == 0
            
            # 过河后可以横走
            if row_diff == 1 and col_diff == 0:
                return True
            if row_diff == 0 and col_diff == 1:
                return True
            return False
    
    def _make_move_copy(self, board: List[List[str]], move: Tuple) -> List[List[str]]:
        """复制棋盘并执行走法"""
        new_board = [row[:] for row in board]
        (from_row, from_col), (to_row, to_col) = move
        new_board[to_row][to_col] = new_board[from_row][from_col]
        new_board[from_row][from_col] = '  '
        return new_board
    
    def _is_in_check(self, board: List[List[str]], player: str) -> bool:
        """检查是否被将军"""
        # 找到己方将/帅位置
        king_symbol = 'R帅' if player == 'R' else 'B将'
        king_pos = None
        for row in range(10):
            for col in range(9):
                if board[row][col] == king_symbol:
                    king_pos = (row, col)
                    break
            if king_pos:
                break
        
        if not king_pos:
            return True  # 将/帅被吃
        
        # 检查是否被对方攻击
        opponent = 'B' if player == 'R' else 'R'
        for from_row in range(10):
            for from_col in range(9):
                piece = board[from_row][from_col]
                if piece != '  ' and piece[0] == opponent:
                    move = ((from_row, from_col), king_pos)
                    if self._is_valid_move(move, board, opponent):
                        return True
        
        return False
    
    def check_game_over(self, board: List[List[str]] = None,
                        player: str = None) -> Tuple[bool, Optional[float]]:
        """检查游戏是否结束"""
        if board is None:
            board = self.board
        if player is None:
            player = self.current_player
        
        # 检查将/帅是否存在
        red_king = False
        black_king = False
        for row in range(10):
            for col in range(9):
                if board[row][col] == 'R帅':
                    red_king = True
                elif board[row][col] == 'B将':
                    black_king = True
        
        if not red_king:
            return True, -1.0  # 黑方胜
        if not black_king:
            return True, 1.0   # 红方胜
        
        # 检查是否有合法走法
        legal_moves = self.get_legal_moves(board, player)
        if not legal_moves:
            # 被困毙
            if player == 'R':
                return True, -1.0  # 黑方胜
            else:
                return True, 1.0   # 红方胜
        
        # 检查重复局面
        # TODO: 实现更完善的重复检测
        
        return False, None
    
    def step(self, move: Tuple):
        """执行走法"""
        (from_row, from_col), (to_row, to_col) = move
        
        # 记录历史
        self.history.append({
            'board': [row[:] for row in self.board],
            'player': self.current_player,
            'move': move
        })
        
        # 执行走法
        self.board[to_row][to_col] = self.board[from_row][from_col]
        self.board[from_row][from_col] = '  '
        
        # 切换玩家
        self.current_player = 'B' if self.current_player == 'R' else 'R'
        self.move_count += 1
        
        return self.board, self.current_player


# ============================================================================
# 经验回放缓冲区
# ============================================================================

class ReplayBuffer:
    """
    经验回放缓冲区
    存储自我对弈产生的训练数据
    """
    
    def __init__(self, capacity: int = 100000):
        self.capacity = capacity
        self.buffer = deque(maxlen=capacity)
        self.priorities = deque(maxlen=capacity)
    
    def push(self, state: np.ndarray, policy: np.ndarray, value: float):
        """添加一条数据"""
        self.buffer.append({
            'state': state,
            'policy': policy,
            'value': value
        })
        # 优先级初始为1
        self.priorities.append(1.0)
    
    def push_game(self, game_data: List[Dict]):
        """添加一局游戏的数据"""
        for data in game_data:
            self.push(data['features'], data['policy'], data['value'])
    
    def sample(self, batch_size: int, prioritized: bool = True) -> List[Dict]:
        """采样一批数据"""
        if prioritized and len(self.priorities) > 0:
            # 优先级采样
            priorities = np.array(self.priorities)
            probs = priorities / priorities.sum()
            indices = np.random.choice(len(self.buffer), batch_size, p=probs, replace=False)
            return [self.buffer[i] for i in indices]
        else:
            # 均匀采样
            return random.sample(list(self.buffer), min(batch_size, len(self.buffer)))
    
    def update_priorities(self, indices: List[int], losses: List[float]):
        """更新优先级"""
        for idx, loss in zip(indices, losses):
            if idx < len(self.priorities):
                self.priorities[idx] = loss + 0.1
    
    def __len__(self):
        return len(self.buffer)
    
    def save(self, path: str):
        """保存缓冲区"""
        with open(path, 'wb') as f:
            pickle.dump({
                'buffer': list(self.buffer),
                'priorities': list(self.priorities)
            }, f)
    
    def load(self, path: str):
        """加载缓冲区"""
        if os.path.exists(path):
            with open(path, 'rb') as f:
                data = pickle.load(f)
                self.buffer = deque(data['buffer'], maxlen=self.capacity)
                self.priorities = deque(data.get('priorities', [1.0] * len(data['buffer'])),
                                        maxlen=self.capacity)


# ============================================================================
# 训练数据集
# ============================================================================

class ChessDataset(Dataset):
    """PyTorch数据集"""
    
    def __init__(self, data: List[Dict]):
        self.data = data
    
    def __len__(self):
        return len(self.data)
    
    def __getitem__(self, idx):
        item = self.data[idx]
        return (
            torch.tensor(item['state'], dtype=torch.float32),
            torch.tensor(item['policy'], dtype=torch.float32),
            torch.tensor(item['value'], dtype=torch.float32)
        )


# ============================================================================
# 训练器
# ============================================================================

class AlphaZeroTrainer:
    """
    AlphaZero训练器
    
    训练循环：
    1. 自我博弈生成数据
    2. 存入经验回放缓冲区
    3. 从缓冲区采样训练
    4. 定期评估和保存
    """
    
    def __init__(self,
                 model: nn.Module,
                 device: str = 'cpu',
                 lr: float = 0.001,
                 weight_decay: float = 1e-4,
                 batch_size: int = 512,
                 buffer_size: int = 100000,
                 num_simulations: int = 400,
                 checkpoint_dir: str = 'checkpoints'):
        
        self.model = model.to(device)
        self.device = device
        self.batch_size = batch_size
        self.num_simulations = num_simulations
        self.checkpoint_dir = checkpoint_dir
        
        # 创建目录
        os.makedirs(checkpoint_dir, exist_ok=True)
        
        # 优化器
        self.optimizer = optim.Adam(
            model.parameters(),
            lr=lr,
            weight_decay=weight_decay
        )
        
        # 学习率调度器
        self.scheduler = optim.lr_scheduler.StepLR(
            self.optimizer, step_size=100, gamma=0.1
        )
        
        # 经验回放
        self.buffer = ReplayBuffer(capacity=buffer_size)
        
        # 损失函数
        self.loss_fn = AlphaZeroLoss(l2_coef=weight_decay)
        
        # TensorBoard
        self.writer = SummaryWriter(os.path.join(checkpoint_dir, 'logs'))
        
        # 统计
        self.global_step = 0
        self.games_played = 0
    
    def self_play(self, num_games: int = 1):
        """自我博弈生成数据"""
        print(f"开始自我博弈，生成 {num_games} 局...")
        
        # 创建环境
        env = ChessEnv()
        
        # 创建临时AI（使用当前模型）
        # 由于我们在训练，模型会更新，所以需要用ONNX导出
        # 这里简化处理，使用简单的策略
        for game_idx in range(num_games):
            env.reset()
            game_data = {
                'states': [],
                'players': [],
                'policies': [],
                'moves': [],
                'result': None
            }
            
            move_count = 0
            temperature = 1.0 if move_count < 30 else 0.0
            
            while True:
                # 获取合法走法
                legal_moves = env.get_legal_moves()
                
                if not legal_moves:
                    game_data['result'] = -1.0 if env.current_player == 'R' else 1.0
                    break
                
                # 使用神经网络评估
                state = board_to_features(env.board, env.current_player)
                state_tensor = torch.tensor(state, dtype=torch.float32).unsqueeze(0).to(self.device)
                
                with torch.no_grad():
                    policy_logits, value = self.model(state_tensor)
                    policy = F.softmax(policy_logits, dim=1).cpu().numpy()[0]
                    value = value.item()
                
                # 存储数据
                game_data['states'].append(state)
                game_data['players'].append(env.current_player)
                
                # 创建合法走法的概率分布
                legal_policy = np.zeros(8100, dtype=np.float32)
                total = 0.0
                for move in legal_moves:
                    idx = move_to_index(move)
                    prob = policy[idx]
                    legal_policy[idx] = prob
                    total += prob
                
                if total > 0:
                    legal_policy /= total
                else:
                    # 均匀分布
                    for move in legal_moves:
                        idx = move_to_index(move)
                        legal_policy[idx] = 1.0 / len(legal_moves)
                
                game_data['policies'].append(legal_policy)
                
                # 选择走法
                if temperature > 0:
                    # 随机采样
                    move_probs = [legal_policy[move_to_index(m)] for m in legal_moves]
                    move = random.choices(legal_moves, weights=move_probs, k=1)[0]
                else:
                    # 选择最优
                    best_prob = -1
                    best_move = legal_moves[0]
                    for move in legal_moves:
                        prob = legal_policy[move_to_index(move)]
                        if prob > best_prob:
                            best_prob = prob
                            best_move = move
                    move = best_move
                
                game_data['moves'].append(move)
                
                # 执行走法
                env.step(move)
                move_count += 1
                
                # 检查游戏结束
                game_over, result = env.check_game_over()
                if game_over:
                    game_data['result'] = result
                    break
                
                # 限制步数
                if move_count >= 200:
                    game_data['result'] = 0.0
                    break
            
            # 将游戏数据存入缓冲区
            for i, (state, player, policy) in enumerate(zip(
                game_data['states'], game_data['players'], game_data['policies']
            )):
                # 计算价值
                if game_data['result'] is None:
                    value = 0.0
                elif player == 'R':
                    value = game_data['result']
                else:
                    value = -game_data['result']
                
                self.buffer.push(state, policy, value)
            
            self.games_played += 1
            
            if (game_idx + 1) % 10 == 0:
                print(f"  已完成 {game_idx + 1}/{num_games} 局")
        
        print(f"自我博弈完成，缓冲区大小: {len(self.buffer)}")
    
    def train_step(self, data: List[Dict]) -> Dict:
        """单步训练"""
        states = torch.stack([torch.tensor(d['state']) for d in data]).to(self.device)
        policies = torch.stack([torch.tensor(d['policy']) for d in data]).to(self.device)
        values = torch.tensor([d['value'] for d in data], dtype=torch.float32).to(self.device)
        
        self.optimizer.zero_grad()
        
        # 前向传播
        policy_pred, value_pred = self.model(states)
        
        # 计算损失
        # 策略损失：交叉熵
        policy_loss = F.cross_entropy(policy_pred, policies)
        
        # 价值损失：MSE
        value_loss = F.mse_loss(value_pred.squeeze(), values)
        
        # 总损失
        total_loss = policy_loss + value_loss
        
        # 反向传播
        total_loss.backward()
        
        # 梯度裁剪
        torch.nn.utils.clip_grad_norm_(self.model.parameters(), max_norm=1.0)
        
        self.optimizer.step()
        
        return {
            'total_loss': total_loss.item(),
            'policy_loss': policy_loss.item(),
            'value_loss': value_loss.item()
        }
    
    def train(self, num_iterations: int = 1000, 
              games_per_iteration: int = 10,
              steps_per_iteration: int = 100):
        """训练循环"""
        print(f"开始训练，共 {num_iterations} 轮迭代")
        
        for iteration in range(num_iterations):
            # 自我博弈
            self.self_play(num_games=games_per_iteration)
            
            # 训练
            total_loss = 0.0
            total_policy_loss = 0.0
            total_value_loss = 0.0
            
            for _ in range(steps_per_iteration):
                if len(self.buffer) < self.batch_size:
                    continue
                
                data = self.buffer.sample(self.batch_size)
                losses = self.train_step(data)
                
                total_loss += losses['total_loss']
                total_policy_loss += losses['policy_loss']
                total_value_loss += losses['value_loss']
                
                self.global_step += 1
            
            # 更新学习率
            self.scheduler.step()
            
            # 计算平均损失
            avg_loss = total_loss / steps_per_iteration if steps_per_iteration > 0 else 0
            avg_policy_loss = total_policy_loss / steps_per_iteration if steps_per_iteration > 0 else 0
            avg_value_loss = total_value_loss / steps_per_iteration if steps_per_iteration > 0 else 0
            
            # 记录到TensorBoard
            self.writer.add_scalar('Loss/total', avg_loss, iteration)
            self.writer.add_scalar('Loss/policy', avg_policy_loss, iteration)
            self.writer.add_scalar('Loss/value', avg_value_loss, iteration)
            self.writer.add_scalar('Buffer/size', len(self.buffer), iteration)
            self.writer.add_scalar('Games/played', self.games_played, iteration)
            
            # 打印进度
            if (iteration + 1) % 10 == 0:
                print(f"迭代 {iteration + 1}/{num_iterations}")
                print(f"  总损失: {avg_loss:.4f}")
                print(f"  策略损失: {avg_policy_loss:.4f}")
                print(f"  价值损失: {avg_value_loss:.4f}")
                print(f"  缓冲区大小: {len(self.buffer)}")
                print(f"  已对弈局数: {self.games_played}")
            
            # 保存检查点
            if (iteration + 1) % 50 == 0:
                self.save_checkpoint(iteration + 1)
    
    def save_checkpoint(self, iteration: int):
        """保存检查点"""
        checkpoint = {
            'iteration': iteration,
            'global_step': self.global_step,
            'games_played': self.games_played,
            'model_state_dict': self.model.state_dict(),
            'optimizer_state_dict': self.optimizer.state_dict(),
            'scheduler_state_dict': self.scheduler.state_dict(),
        }
        
        path = os.path.join(self.checkpoint_dir, f'checkpoint_{iteration}.pt')
        torch.save(checkpoint, path)
        print(f"检查点已保存: {path}")
        
        # 导出ONNX
        self.export_onnx(os.path.join(self.checkpoint_dir, 'chess_net.onnx'))
    
    def load_checkpoint(self, path: str):
        """加载检查点"""
        checkpoint = torch.load(path, map_location=self.device)
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.optimizer.load_state_dict(checkpoint['optimizer_state_dict'])
        self.scheduler.load_state_dict(checkpoint['scheduler_state_dict'])
        self.global_step = checkpoint['global_step']
        self.games_played = checkpoint['games_played']
        print(f"检查点已加载: {path}")
    
    def export_onnx(self, path: str):
        """导出ONNX模型"""
        self.model.eval()
        dummy_input = torch.randn(1, 14, 10, 9).to(self.device)
        
        torch.onnx.export(
            self.model,
            dummy_input,
            path,
            input_names=['input'],
            output_names=['policy', 'value'],
            dynamic_axes={
                'input': {0: 'batch_size'},
                'policy': {0: 'batch_size'},
                'value': {0: 'batch_size'}
            }
        )
        print(f"ONNX模型已导出: {path}")


# ============================================================================
# 主函数
# ============================================================================

def main():
    parser = argparse.ArgumentParser(description='AlphaZero象棋训练')
    parser.add_argument('--model', type=str, default='zero', 
                       help='模型类型: zero, zero_lite')
    parser.add_argument('--num_iterations', type=int, default=1000,
                       help='训练迭代次数')
    parser.add_argument('--games_per_iteration', type=int, default=10,
                       help='每次迭代的自我对弈局数')
    parser.add_argument('--steps_per_iteration', type=int, default=100,
                       help='每次迭代的训练步数')
    parser.add_argument('--batch_size', type=int, default=512,
                       help='批次大小')
    parser.add_argument('--buffer_size', type=int, default=100000,
                       help='经验回放缓冲区大小')
    parser.add_argument('--lr', type=float, default=0.001,
                       help='学习率')
    parser.add_argument('--device', type=str, default='cpu',
                       help='设备: cpu, cuda')
    parser.add_argument('--checkpoint_dir', type=str, default='checkpoints',
                       help='检查点目录')
    parser.add_argument('--resume', type=str, default=None,
                       help='恢复训练的检查点路径')
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("AlphaZero象棋训练")
    print("=" * 60)
    print(f"模型类型: {args.model}")
    print(f"设备: {args.device}")
    print(f"迭代次数: {args.num_iterations}")
    print(f"每次迭代对弈: {args.games_per_iteration} 局")
    print(f"每次迭代训练: {args.steps_per_iteration} 步")
    print(f"批次大小: {args.batch_size}")
    print(f"缓冲区大小: {args.buffer_size}")
    print(f"学习率: {args.lr}")
    print("=" * 60)
    
    # 创建模型
    if args.model == 'zero_lite':
        model = create_model('zero_lite', num_blocks=5, hidden_channels=64)
    else:
        model = create_model('zero', num_blocks=10, hidden_channels=128)
    
    # 打印模型信息
    total_params = sum(p.numel() for p in model.parameters())
    print(f"模型参数量: {total_params / 1e6:.2f}M")
    
    # 创建训练器
    trainer = AlphaZeroTrainer(
        model=model,
        device=args.device,
        lr=args.lr,
        batch_size=args.batch_size,
        buffer_size=args.buffer_size,
        checkpoint_dir=args.checkpoint_dir
    )
    
    # 恢复训练
    if args.resume:
        trainer.load_checkpoint(args.resume)
    
    # 开始训练
    try:
        trainer.train(
            num_iterations=args.num_iterations,
            games_per_iteration=args.games_per_iteration,
            steps_per_iteration=args.steps_per_iteration
        )
    except KeyboardInterrupt:
        print("\n训练被中断，保存当前状态...")
        trainer.save_checkpoint(trainer.global_step)
    
    print("训练完成!")


if __name__ == "__main__":
    main()
