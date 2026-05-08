import sys
import os
import pickle
import time
import json
from datetime import datetime
from copy import deepcopy
import re

class ChineseChess:
    def __init__(self, blind_mode=False, ai_mode=None):
        self.board = self.initialize_board()
        self.current_player = 'R'
        self.game_over = False
        self.selected_piece = None
        self.piece_symbols = {
            'R': {'车': '♜', '马': '♞', '相': '♝', '仕': '♛', '帅': '♚', '炮': '♟', '兵': '♙'},
            'B': {'车': '♖', '马': '♘', '象': '♗', '士': '♕', '将': '♔', '炮': '♙', '卒': '♟'}
        }
        
        self.history = []
        self.undo_count = {'R': 0, 'B': 0}
        self.max_undo = 3

        self.in_check = False
        self.checking_pieces = []
        
        self.winner = None
        self.draw = False
        self.repetition_count = {}
        self.move_count = 0
        
        self.game_record = []
        self.start_time = time.time()
        
        self.player_time = {'R': 900, 'B': 900}
        self.last_move_time = time.time()
        
        self.last_move = None
        
        self.blind_mode = blind_mode
        
        self.col_letters = 'abcdefghi'
        self.row_numbers = '0123456789'
        
        self.piece_notation = {
            'R': {'车': 'R', '马': 'N', '相': 'B', '仕': 'A', '帅': 'K', '炮': 'C', '兵': 'P'},
            'B': {'车': 'r', '马': 'n', '象': 'b', '士': 'a', '将': 'k', '炮': 'c', '卒': 'p'}
        }
        
        # AI模式: 'R'表示红方AI, 'B'表示黑方AI, None表示双人模式
        self.ai_mode = ai_mode
        self.ai_engine = None
        if self.ai_mode:
            self.init_ai()
    
    def init_ai(self, model_path="chess_net.onnx"):
        """初始化AI引擎 (MCTS + 神经网络)"""
        try:
            from ai_utils import AlphaZeroAI
            self.ai_engine = AlphaZeroAI(
                model_path=model_path,
                num_simulations=400,  # MCTS模拟次数
                temperature=0.0       # 确定性选择
            )
            print(f"AI引擎初始化成功 (模式: {'红方AI' if self.ai_mode == 'R' else '黑方AI'})")
        except Exception as e:
            print(f"AI引擎初始化失败: {e}")
            self.ai_mode = None
            self.ai_engine = None
    
    def get_legal_moves_for_ai(self, board_2d=None, player=None):
        """获取所有合法走法（供AI搜索使用）"""
        if board_2d is None:
            board_2d = self.board
        if player is None:
            player = self.current_player
        
        legal_moves = []
        for from_row in range(10):
            for from_col in range(9):
                piece = board_2d[from_row][from_col]
                if piece != '  ' and piece[0] == player:
                    for to_row in range(10):
                        for to_col in range(9):
                            if self.is_valid_move((from_row, from_col), (to_row, to_col), board_2d):
                                legal_moves.append(((from_row, from_col), (to_row, to_col)))
        return legal_moves
    
    def get_ai_move(self):
        """获取AI的最佳走法 (使用MCTS + 神经网络)"""
        if self.ai_engine is None:
            return None
        
        try:
            best_move = self.ai_engine.get_best_move(
                self.board,
                self.current_player,
                self.get_legal_moves_for_ai,
                num_simulations=400,
                temperature=0.0
            )
            return best_move
        except Exception as e:
            print(f"AI计算出错: {e}")
            return None
    def initialize_board(self):
        
        board = [['  ' for _ in range(9)] for _ in range(10)]
        
        black_pieces = ['车', '马', '象', '士', '将', '士', '象', '马', '车']
        board[0] = [f'B{piece}' for piece in black_pieces]
        board[2][1] = 'B炮'
        board[2][7] = 'B炮'
        for i in [0, 2, 4, 6, 8]:
            board[3][i] = f'B卒'
        
        red_pieces = ['车', '马', '相', '仕', '帅', '仕', '相', '马', '车']
        board[9] = [f'R{piece}' for piece in red_pieces]
        board[7][1] = 'R炮'
        board[7][7] = 'R炮'
        for i in [0, 2, 4, 6, 8]:
            board[6][i] = f'R兵'
            
        return board
    
    def clear_screen(self):
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def display_board(self):
        
        if self.blind_mode:
            self.display_blind_mode()
            return
            
        current_time = time.time()
        if self.last_move_time:
            elapsed = current_time - self.last_move_time
            if self.current_player == 'R':
                self.player_time['R'] = max(0, self.player_time['R'] - elapsed)
            else:
                self.player_time['B'] = max(0, self.player_time['B'] - elapsed)
            self.last_move_time = current_time
        
        self.clear_screen()
        print("                中国象棋")
        
        status_line = f"当前玩家: {'红方 ♜♞♝♛♚♟♙' if self.current_player == 'R' else '黑方 ♖♘♗♕♔♙♟'}"
        if self.in_check:
            status_line += " 【将军！】"
        print(status_line)
        
        red_time = self.format_time(self.player_time['R'])
        black_time = self.format_time(self.player_time['B'])
        print(f"剩余时间: 红方 {red_time} | 黑方 {black_time}")
        
        print(f"悔棋次数: 红方 {self.max_undo - self.undo_count['R']} 次, 黑方 {self.max_undo - self.undo_count['B']} 次")
        print(f"步数: {self.move_count // 2 + 1} 步")
        

        if self.last_move:
            from_pos, to_pos, piece = self.last_move
            from_coord = self.format_coordinate(*from_pos)
            to_coord = self.format_coordinate(*to_pos)
            piece_name = piece[1:]
            player = "红方" if piece[0] == 'R' else "黑方"
            notation = self.format_move_standard(from_pos, to_pos, piece)
            print(f"上一步: {player}{piece_name} {from_coord} → {to_coord} ({notation})")
        
        print()
        

        print("   ", end="")
        for col in range(9):
            print(f"  {self.col_letters[col]} ", end="")
        print()
        
        print("   ┌" + "───┬" * 8 + "───┐")
        
        for row in range(10):

            print(f"{row}  │", end="")
            for col in range(9):
                piece = self.board[row][col]
                display_char = "   "
                
                if piece != '  ':
                    color = piece[0]
                    piece_type = piece[1:]
                    symbol = self.piece_symbols[color][piece_type]
                    

                    is_checking = (piece in ['R帅', 'B将'] and 
                                  ((color == 'R' and self.in_check and self.current_player == 'R') or 
                                   (color == 'B' and self.in_check and self.current_player == 'B')))
                    
                    is_checker = (row, col) in self.checking_pieces
                    is_last_move = self.last_move and (
                        (row, col) == self.last_move[0] or 
                        (row, col) == self.last_move[1]
                    )
                    
                    if is_checking:
                        if color == 'R':
                            display_char = f" \033[5;41;91m{symbol}\033[0m "
                        else:
                            display_char = f" \033[5;41;94m{symbol}\033[0m "
                    elif is_checker:
                        if color == 'R':
                            display_char = f" \033[43;91m{symbol}\033[0m "
                        else:
                            display_char = f" \033[43;94m{symbol}\033[0m "
                    elif is_last_move:
                        if color == 'R':
                            display_char = f" \033[42;91m{symbol}\033[0m "
                        else:
                            display_char = f" \033[42;94m{symbol}\033[0m "
                    else:
                        if color == 'R':
                            display_char = f" \033[91m{symbol}\033[0m "
                        else:
                            display_char = f" \033[94m{symbol}\033[0m "
                
                elif self.last_move and (row, col) == self.last_move[1]:
                    display_char = " \033[42m   \033[0m "
                
                elif self.selected_piece and (row, col) == self.selected_piece:
                    display_char = " \033[42m   \033[0m "
                
                print(f"{display_char}│", end="")
            
            print()
            
            if row < 9:
                if row == 4:
                    print("   ├" + "───┼" * 4 + "───┼" + "───┼" * 3 + "───┤")
                else:
                    print("   ├" + "───┼" * 8 + "───┤")
        
        print("   └" + "───┴" * 8 + "───┘")
        

        print("    ", end="")
        for col in range(9):
            print(f"  {self.col_letters[col]} ", end="")
        print()
        
        print()
        self.display_instructions()
    
    def display_blind_mode(self):
        

        current_time = time.time()
        if self.last_move_time:
            elapsed = current_time - self.last_move_time

            if self.current_player == 'R':
                self.player_time['R'] = max(0, self.player_time['R'] - elapsed)
            else:
                self.player_time['B'] = max(0, self.player_time['B'] - elapsed)
            self.last_move_time = current_time
        
        self.clear_screen()
        print("               盲棋模式 - 中国象棋")
        

        print(f"当前玩家: {'红方' if self.current_player == 'R' else '黑方'}")
        

        red_time = self.format_time(self.player_time['R'])
        black_time = self.format_time(self.player_time['B'])
        print(f"剩余时间: 红方 {red_time} | 黑方 {black_time}")
        

        if self.in_check:
            print(f"【{'红方' if self.current_player == 'R' else '黑方'}被将军！】")
        

        red_pieces = self.count_pieces('R')
        black_pieces = self.count_pieces('B')
        print(f"棋子统计: 红方 {red_pieces}子 | 黑方 {black_pieces}子")
        

        print("\n最近走法:")
        if self.game_record:

            recent_moves = self.game_record[-5:]
            for move in recent_moves:
                move_num = move['move_number']
                from_coord = self.format_coordinate(*move['from'])
                to_coord = self.format_coordinate(*move['to'])
                piece_name = move['piece'][1:]
                player = "红" if move['player'] == 'R' else "黑"
                capture = " (吃)" if move['capture'] else ""
                
                notation = self.format_move_standard(
                    move['from'], move['to'], 
                    move['piece'], move['capture']
                )
                
                print(f"  {move_num:2d}. {player}{piece_name}: {from_coord}→{to_coord}{capture} ({notation})")
        else:
            print("  暂无走法记录")
        
        print()
        self.display_instructions()
    
    def convert_coordinate(self, coord):
        
        if not coord:
            return None
        
        coord = coord.lower().strip()
        

        if len(coord) == 2:
            col_char = coord[0]
            row_char = coord[1]
            
            if col_char in self.col_letters and row_char in self.row_numbers:
                col = self.col_letters.index(col_char)
                row = int(row_char)
                return (row, col)

        elif len(coord) == 3:
            col_char = coord[0]
            row_str = coord[1:]
            
            if col_char in self.col_letters and row_str.isdigit():
                col = self.col_letters.index(col_char)
                row = int(row_str)
                if 0 <= row <= 9:
                    return (row, col)
        

        try:
            if ',' in coord:
                row_str, col_str = coord.split(',')
                row = int(row_str.strip())
                col = int(col_str.strip())
                if 0 <= row <= 9 and 0 <= col <= 8:
                    return (row, col)
            elif ' ' in coord:
                parts = coord.split()
                if len(parts) >= 2:
                    row = int(parts[0].strip())
                    col = int(parts[1].strip())
                    if 0 <= row <= 9 and 0 <= col <= 8:
                        return (row, col)
        except:
            pass
        
        return None
    
    def format_coordinate(self, row, col):
        
        if 0 <= col < len(self.col_letters) and 0 <= row <= 9:
            return f"{self.col_letters[col]}{row}"
        return f"{row},{col}"
    
    def format_move_standard(self, from_pos, to_pos, piece, captured_piece=None):
        
        from_row, from_col = from_pos
        to_row, to_col = to_pos
        piece_type = piece[1:]
        player = piece[0]
        

        piece_symbol = self.piece_notation[player][piece_type]
        

        from_coord = self.format_coordinate(from_row, from_col)
        to_coord = self.format_coordinate(to_row, to_col)
        

        if captured_piece:
            notation = f"{piece_symbol}{from_coord}x{to_coord}"
        else:
            notation = f"{piece_symbol}{from_coord}{to_coord}"
        
        return notation
    
    def format_time(self, seconds):
        
        if seconds <= 0:
            return "00:00"
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{minutes:02d}:{secs:02d}"
    
    def count_pieces(self, player):
        
        count = 0
        for row in range(10):
            for col in range(9):
                piece = self.board[row][col]
                if piece != '  ' and piece[0] == player:
                    count += 1
        return count
    
    def display_instructions(self):
        
        print("操作说明:")
        print("  移动棋子: 输入坐标 (如: a2 a3 或 a2-a3)")
        print("  坐标格式: a0到i9 (列a-i, 行0-9)")
        if self.selected_piece:
            print(f"  已选择: {self.format_coordinate(*self.selected_piece)}")
            print("  c: 取消选择")
        print("  q: 退出游戏")
        print("  r: 重新开始")
        print("  u: 悔棋 (最多3次)")
        print("  s: 保存游戏")
        print("  l: 加载游戏")
        print("  p: 显示完整棋谱")
        print("  v: 切换视图模式" + (" (当前: 盲棋)" if self.blind_mode else " (当前: 正常)"))
        print("  h: 显示帮助")
        print()
    
    def is_valid_move(self, from_pos, to_pos, board=None):
        """
        检查走法是否合法
        
        Args:
            from_pos: 起点坐标 (row, col)
            to_pos: 终点坐标 (row, col)
            board: 可选的自定义棋盘（用于AI搜索），None时使用self.board
        """
        # 使用传入的棋盘或默认棋盘
        if board is None:
            board = self.board
            current_player = self.current_player
        else:
            # 对于自定义棋盘，需要从棋盘推断当前玩家
            current_player = self.current_player
        
        from_row, from_col = from_pos
        to_row, to_col = to_pos
        
        # 边界检查
        if not (0 <= from_row < 10 and 0 <= from_col < 9 and
                0 <= to_row < 10 and 0 <= to_col < 9):
            return False
        
        # 不能原地不动
        if from_row == to_row and from_col == to_col:
            return False
        
        from_piece = board[from_row][from_col]
        to_piece = board[to_row][to_col]
        
        # 起点必须有棋子
        if from_piece == '  ':
            return False
        
        # 必须是当前玩家的棋子
        if from_piece[0] != current_player:
            return False
        
        # 不能吃己方棋子
        if to_piece != '  ' and to_piece[0] == current_player:
            return False
        
        # 根据棋子类型检查走法
        piece_type = from_piece[1:]
        
        valid_move = False
        if piece_type in ['车', '车']:
            valid_move = self._validate_rook_with_board(from_pos, to_pos, board)
        elif piece_type in ['马', '马']:
            valid_move = self._validate_knight_with_board(from_pos, to_pos, board)
        elif piece_type in ['相', '象']:
            valid_move = self._validate_bishop_with_board(from_pos, to_pos, board)
        elif piece_type in ['仕', '士']:
            valid_move = self._validate_advisor_with_board(from_pos, to_pos, board)
        elif piece_type in ['帅', '将']:
            valid_move = self._validate_king_with_board(from_pos, to_pos, board)
        elif piece_type in ['炮', '炮']:
            valid_move = self._validate_cannon_with_board(from_pos, to_pos, board)
        elif piece_type in ['兵', '卒']:
            valid_move = self._validate_pawn_with_board(from_pos, to_pos, board)
        
        if not valid_move:
            return False
        
        # 检查将帅对面（飞将）
        if piece_type in ['帅', '将']:
            if to_piece in ['R帅', 'B将']:
                if from_col == to_col:
                    start_row = min(from_row, to_row) + 1
                    end_row = max(from_row, to_row)
                    for row in range(start_row, end_row):
                        if board[row][from_col] != '  ':
                            return False
                    return True
        
        # 模拟走法，检查是否被将军
        temp_board = [row[:] for row in board]
        temp_board[to_row][to_col] = temp_board[from_row][from_col]
        temp_board[from_row][from_col] = '  '
        
        # 检查将帅是否对面
        if self._kings_face_each_other(temp_board):
            return False
        
        # 检查是否被将军
        if self.is_in_check(temp_board, current_player):
            return False
        
        # 如果当前是被将军状态，检查走法是否解除将军（仅对self.board有效）
        if board is None and self.in_check:
            if not self.will_resolve_check(from_pos, to_pos):
                return False
        
        return True
    
    def _validate_rook_with_board(self, from_pos, to_pos, board):
        """车的走法验证（支持自定义棋盘）"""
        from_row, from_col = from_pos
        to_row, to_col = to_pos
        
        if from_row != to_row and from_col != to_col:
            return False
        
        if from_row == to_row:
            start_col, end_col = min(from_col, to_col), max(from_col, to_col)
            for col in range(start_col + 1, end_col):
                if board[from_row][col] != '  ':
                    return False
        else:
            start_row, end_row = min(from_row, to_row), max(from_row, to_row)
            for row in range(start_row + 1, end_row):
                if board[row][from_col] != '  ':
                    return False
        
        return True
    
    def _validate_knight_with_board(self, from_pos, to_pos, board):
        """马的走法验证（支持自定义棋盘）"""
        from_row, from_col = from_pos
        to_row, to_col = to_pos
        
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
    
    def _validate_bishop_with_board(self, from_pos, to_pos, board):
        """相/象的走法验证（支持自定义棋盘）"""
        from_row, from_col = from_pos
        to_row, to_col = to_pos
        
        piece = board[from_row][from_col]
        is_red = piece[0] == 'R'
        
        row_diff = abs(to_row - from_row)
        col_diff = abs(to_col - from_col)
        
        if row_diff != 2 or col_diff != 2:
            return False
        
        # 检查塞象眼
        middle_row = (from_row + to_row) // 2
        middle_col = (from_col + to_col) // 2
        if board[middle_row][middle_col] != '  ':
            return False
        
        # 不能过河
        if is_red and to_row > 4:
            return False
        if not is_red and to_row < 5:
            return False
        
        return True
    
    def _validate_advisor_with_board(self, from_pos, to_pos, board):
        """仕/士的走法验证（支持自定义棋盘）"""
        from_row, from_col = from_pos
        to_row, to_col = to_pos
        
        piece = board[from_row][from_col]
        is_red = piece[0] == 'R'
        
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
    
    def _validate_king_with_board(self, from_pos, to_pos, board):
        """帅/将的走法验证（支持自定义棋盘）"""
        from_row, from_col = from_pos
        to_row, to_col = to_pos
        
        piece = board[from_row][from_col]
        is_red = piece[0] == 'R'
        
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
    
    def _validate_cannon_with_board(self, from_pos, to_pos, board):
        """炮的走法验证（支持自定义棋盘）"""
        from_row, from_col = from_pos
        to_row, to_col = to_pos
        
        to_piece = board[to_row][to_col]
        is_capturing = to_piece != '  '
        
        if from_row != to_row and from_col != to_col:
            return False
        
        # 计算中间棋子数
        piece_count = 0
        if from_row == to_row:
            start_col, end_col = min(from_col, to_col), max(from_col, to_col)
            for col in range(start_col + 1, end_col):
                if board[from_row][col] != '  ':
                    piece_count += 1
        else:
            start_row, end_row = min(from_row, to_row), max(from_row, to_row)
            for row in range(start_row + 1, end_row):
                if board[row][from_col] != '  ':
                    piece_count += 1
        
        # 吃子需要隔一个棋子，不吃不能隔
        if is_capturing:
            return piece_count == 1
        else:
            return piece_count == 0
    
    def _validate_pawn_with_board(self, from_pos, to_pos, board):
        """兵/卒的走法验证（支持自定义棋盘）"""
        from_row, from_col = from_pos
        to_row, to_col = to_pos
        
        piece = board[from_row][from_col]
        is_red = piece[0] == 'R'
        
        row_diff = to_row - from_row
        col_diff = abs(to_col - from_col)
        
        if abs(row_diff) > 1 or col_diff > 1:
            return False
        
        if is_red:
            # 红兵只能向前（向上）
            if row_diff > 0:
                return False
            
            # 过河前只能直走
            is_over_river = from_row <= 4
            if not is_over_river:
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
            is_over_river = from_row >= 5
            if not is_over_river:
                return row_diff == 1 and col_diff == 0
            
            # 过河后可以横走
            if row_diff == 1 and col_diff == 0:
                return True
            if row_diff == 0 and col_diff == 1:
                return True
            return False
    
    def _validate_rook(self, from_pos, to_pos):
        
        from_row, from_col = from_pos
        to_row, to_col = to_pos
        

        if from_row != to_row and from_col != to_col:
            return False
        

        if from_row == to_row:
            start_col, end_col = min(from_col, to_col), max(from_col, to_col)
            for col in range(start_col + 1, end_col):
                if self.board[from_row][col] != '  ':
                    return False
        else:
            start_row, end_row = min(from_row, to_row), max(from_row, to_row)
            for row in range(start_row + 1, end_row):
                if self.board[row][from_col] != '  ':
                    return False
        
        return True
    
    def _validate_knight(self, from_pos, to_pos):
        
        from_row, from_col = from_pos
        to_row, to_col = to_pos
        

        row_diff = abs(to_row - from_row)
        col_diff = abs(to_col - from_col)
        
        if not ((row_diff == 2 and col_diff == 1) or (row_diff == 1 and col_diff == 2)):
            return False
        

        if row_diff == 2:
            middle_row = (from_row + to_row) // 2
            if self.board[middle_row][from_col] != '  ':
                return False
        else:
            middle_col = (from_col + to_col) // 2
            if self.board[from_row][middle_col] != '  ':
                return False
        
        return True
    
    def _validate_bishop(self, from_pos, to_pos):
        
        from_row, from_col = from_pos
        to_row, to_col = to_pos
        

        piece = self.board[from_row][from_col]
        is_red = piece[0] == 'R'
        

        row_diff = abs(to_row - from_row)
        col_diff = abs(to_col - from_col)
        
        if row_diff != 2 or col_diff != 2:
            return False
        

        middle_row = (from_row + to_row) // 2
        middle_col = (from_col + to_col) // 2
        if self.board[middle_row][middle_col] != '  ':
            return False
        

        if is_red and to_row > 4:
            return False
        

        if not is_red and to_row < 5:
            return False
        
        return True
    
    def _validate_advisor(self, from_pos, to_pos):
        
        from_row, from_col = from_pos
        to_row, to_col = to_pos
        

        piece = self.board[from_row][from_col]
        is_red = piece[0] == 'R'
        

        row_diff = abs(to_row - from_row)
        col_diff = abs(to_col - from_col)
        
        if row_diff != 1 or col_diff != 1:
            return False
        

        if is_red:

            if not (7 <= to_row <= 9 and 3 <= to_col <= 5):
                return False
        else:

            if not (0 <= to_row <= 2 and 3 <= to_col <= 5):
                return False
        
        return True
    
    def _validate_king(self, from_pos, to_pos):
        
        from_row, from_col = from_pos
        to_row, to_col = to_pos
        

        piece = self.board[from_row][from_col]
        is_red = piece[0] == 'R'
        

        row_diff = abs(to_row - from_row)
        col_diff = abs(to_col - from_col)
        
        if not ((row_diff == 1 and col_diff == 0) or (row_diff == 0 and col_diff == 1)):
            return False
        

        if is_red:

            if not (7 <= to_row <= 9 and 3 <= to_col <= 5):
                return False
        else:

            if not (0 <= to_row <= 2 and 3 <= to_col <= 5):
                return False
        
        return True
    
    def _validate_cannon(self, from_pos, to_pos):
        
        from_row, from_col = from_pos
        to_row, to_col = to_pos
        
        to_piece = self.board[to_row][to_col]
        is_capturing = to_piece != '  '
        

        if from_row != to_row and from_col != to_col:
            return False
        

        piece_count = 0
        
        if from_row == to_row:
            start_col, end_col = min(from_col, to_col), max(from_col, to_col)
            for col in range(start_col + 1, end_col):
                if self.board[from_row][col] != '  ':
                    piece_count += 1
        else:
            start_row, end_row = min(from_row, to_row), max(from_row, to_row)
            for row in range(start_row + 1, end_row):
                if self.board[row][from_col] != '  ':
                    piece_count += 1
        

        if is_capturing:
            return piece_count == 1
        

        return piece_count == 0
    
    def _validate_pawn(self, from_pos, to_pos):
        
        from_row, from_col = from_pos
        to_row, to_col = to_pos
        

        piece = self.board[from_row][from_col]
        is_red = piece[0] == 'R'
        

        row_diff = to_row - from_row
        col_diff = abs(to_col - from_col)
        

        if abs(row_diff) > 1 or col_diff > 1:
            return False
        

        if is_red:

            if row_diff > 0:
                return False
            


            is_over_river = from_row <= 4
            
            if not is_over_river:

                if row_diff != -1 or col_diff != 0:
                    return False
                return True
            else:

                if row_diff == -1 and col_diff == 0:
                    return True
                elif row_diff == 0 and col_diff == 1:
                    return True
                else:
                    return False
        else:


            if row_diff < 0:
                return False
            


            is_over_river = from_row >= 5
            
            if not is_over_river:

                if row_diff != 1 or col_diff != 0:
                    return False
                return True
            else:

                if row_diff == 1 and col_diff == 0:
                    return True
                elif row_diff == 0 and col_diff == 1:
                    return True
                else:
                    return False
    
    def _kings_face_each_other(self, board):
        
        red_king_pos = None
        black_king_pos = None
        
        for row in range(10):
            for col in range(9):
                piece = board[row][col]
                if piece == 'R帅':
                    red_king_pos = (row, col)
                elif piece == 'B将':
                    black_king_pos = (row, col)
        
        if red_king_pos is None or black_king_pos is None:
            return False
        
        red_row, red_col = red_king_pos
        black_row, black_col = black_king_pos
        

        if red_col != black_col:
            return False
        

        start_row = min(red_row, black_row) + 1
        end_row = max(red_row, black_row)
        
        for row in range(start_row, end_row):
            if board[row][red_col] != '  ':
                return False
        
        return True
    
    def is_in_check(self, board=None, player=None):
        
        if board is None:
            board = self.board
        if player is None:
            player = self.current_player
        

        king_pos = None
        king_symbol = 'R帅' if player == 'R' else 'B将'
        
        for row in range(10):
            for col in range(9):
                if board[row][col] == king_symbol:
                    king_pos = (row, col)
                    break
            if king_pos:
                break
        
        if not king_pos:
            return False
        

        opponent = 'B' if player == 'R' else 'R'
        checking_pieces = []
        
        for row in range(10):
            for col in range(9):
                piece = board[row][col]
                if piece != '  ' and piece[0] == opponent:
                    if self.can_attack((row, col), king_pos, board):
                        checking_pieces.append((row, col))
        
        self.checking_pieces = checking_pieces
        return len(checking_pieces) > 0
    
    def can_attack(self, from_pos, to_pos, board):
        
        from_row, from_col = from_pos
        to_row, to_col = to_pos
        piece = board[from_row][from_col]
        
        if piece == '  ':
            return False
        
        piece_type = piece[1:]
        

        if piece_type in ['车', '车']:
            return self._can_attack_rook(from_pos, to_pos, board)
        elif piece_type in ['马', '马']:
            return self._can_attack_knight(from_pos, to_pos, board)
        elif piece_type in ['相', '象']:
            return self._can_attack_bishop(from_pos, to_pos, board)
        elif piece_type in ['仕', '士']:
            return self._can_attack_advisor(from_pos, to_pos, board)
        elif piece_type in ['帅', '将']:
            return self._can_attack_king(from_pos, to_pos, board)
        elif piece_type in ['炮', '炮']:
            return self._can_attack_cannon(from_pos, to_pos, board)
        elif piece_type in ['兵', '卒']:
            return self._can_attack_pawn(from_pos, to_pos, board)
        
        return False
    
    def _can_attack_rook(self, from_pos, to_pos, board):
        
        return self._validate_rook_general(from_pos, to_pos, board)
    
    def _can_attack_knight(self, from_pos, to_pos, board):
        
        return self._validate_knight_general(from_pos, to_pos, board)
    
    def _can_attack_bishop(self, from_pos, to_pos, board):
        
        return self._validate_bishop_general(from_pos, to_pos, board)
    
    def _can_attack_advisor(self, from_pos, to_pos, board):
        
        return self._validate_advisor_general(from_pos, to_pos, board)
    
    def _can_attack_king(self, from_pos, to_pos, board):
        
        return self._validate_king_general(from_pos, to_pos, board)
    
    def _can_attack_cannon(self, from_pos, to_pos, board):
        
        from_row, from_col = from_pos
        to_row, to_col = to_pos
        

        if from_row != to_row and from_col != to_col:
            return False
        

        piece_count = 0
        
        if from_row == to_row:
            start_col, end_col = min(from_col, to_col), max(from_col, to_col)
            for col in range(start_col + 1, end_col):
                if board[from_row][col] != '  ':
                    piece_count += 1
        else:
            start_row, end_row = min(from_row, to_row), max(from_row, to_row)
            for row in range(start_row + 1, end_row):
                if board[row][from_col] != '  ':
                    piece_count += 1
        

        target_piece = board[to_row][to_col]
        if target_piece != '  ':
            return piece_count == 1
        
        return False
    
    def _can_attack_pawn(self, from_pos, to_pos, board):
        
        from_row, from_col = from_pos
        to_row, to_col = to_pos
        
        piece = board[from_row][from_col]
        if piece == '  ':
            return False
            
        is_red = piece[0] == 'R'
        

        row_diff = to_row - from_row
        col_diff = abs(to_col - from_col)
        

        if abs(row_diff) > 1 or col_diff > 1:
            return False
        

        if is_red:

            if row_diff > 0:
                return False
            

            is_over_river = from_row <= 4
            
            if not is_over_river:

                return row_diff == -1 and col_diff == 0
            else:

                return (row_diff == -1 and col_diff == 0) or (row_diff == 0 and col_diff == 1)
        else:


            if row_diff < 0:
                return False
            

            is_over_river = from_row >= 5
            
            if not is_over_river:

                return row_diff == 1 and col_diff == 0
            else:

                return (row_diff == 1 and col_diff == 0) or (row_diff == 0 and col_diff == 1)
              

    def _validate_rook_general(self, from_pos, to_pos, board):
        from_row, from_col = from_pos
        to_row, to_col = to_pos
        
        if from_row != to_row and from_col != to_col:
            return False
        
        if from_row == to_row:
            start_col, end_col = min(from_col, to_col), max(from_col, to_col)
            for col in range(start_col + 1, end_col):
                if board[from_row][col] != '  ':
                    return False
        else:
            start_row, end_row = min(from_row, to_row), max(from_row, to_row)
            for row in range(start_row + 1, end_row):
                if board[row][from_col] != '  ':
                    return False
        
        return True
    
    def _validate_knight_general(self, from_pos, to_pos, board):
        from_row, from_col = from_pos
        to_row, to_col = to_pos
        
        row_diff = abs(to_row - from_row)
        col_diff = abs(to_col - from_col)
        
        if not ((row_diff == 2 and col_diff == 1) or (row_diff == 1 and col_diff == 2)):
            return False
        
        if row_diff == 2:
            middle_row = (from_row + to_row) // 2
            if board[middle_row][from_col] != '  ':
                return False
        else:
            middle_col = (from_col + to_col) // 2
            if board[from_row][middle_col] != '  ':
                return False
        
        return True
    
    def _validate_bishop_general(self, from_pos, to_pos, board):
        from_row, from_col = from_pos
        to_row, to_col = to_pos
        
        piece = board[from_row][from_col]
        is_red = piece[0] == 'R'
        
        row_diff = abs(to_row - from_row)
        col_diff = abs(to_col - from_col)
        
        if row_diff != 2 or col_diff != 2:
            return False
        
        middle_row = (from_row + to_row) // 2
        middle_col = (from_col + to_col) // 2
        if board[middle_row][middle_col] != '  ':
            return False
        
        if is_red and to_row > 4:
            return False
        
        if not is_red and to_row < 5:
            return False
        
        return True
    
    def _validate_advisor_general(self, from_pos, to_pos, board):
        from_row, from_col = from_pos
        to_row, to_col = to_pos
        
        piece = board[from_row][from_col]
        is_red = piece[0] == 'R'
        
        row_diff = abs(to_row - from_row)
        col_diff = abs(to_col - from_col)
        
        if row_diff != 1 or col_diff != 1:
            return False
        
        if is_red:
            if not (7 <= to_row <= 9 and 3 <= to_col <= 5):
                return False
        else:
            if not (0 <= to_row <= 2 and 3 <= to_col <= 5):
                return False
        
        return True
    
    def _validate_king_general(self, from_pos, to_pos, board):
        from_row, from_col = from_pos
        to_row, to_col = to_pos
        
        piece = board[from_row][from_col]
        is_red = piece[0] == 'R'
        
        row_diff = abs(to_row - from_row)
        col_diff = abs(to_col - from_col)
        
        if not ((row_diff == 1 and col_diff == 0) or (row_diff == 0 and col_diff == 1)):
            return False
        
        if is_red:
            if not (7 <= to_row <= 9 and 3 <= to_col <= 5):
                return False
        else:
            if not (0 <= to_row <= 2 and 3 <= to_col <= 5):
                return False
        
        return True
    
    def _validate_pawn_general(self, from_pos, to_pos, board):
        from_row, from_col = from_pos
        to_row, to_col = to_pos
        
        piece = board[from_row][from_col]
        is_red = piece[0] == 'R'
        
        row_diff = to_row - from_row
        col_diff = abs(to_col - from_col)
        
        if is_red:

            if row_diff > 0:
                return False

            if row_diff == -1 and col_diff == 0:
                return True
            if row_diff == 0 and col_diff == 1:

                if from_row <= 4:
                    return True
        else:

            if row_diff < 0:
                return False

            if row_diff == 1 and col_diff == 0:
                return True
            if row_diff == 0 and col_diff == 1:

                if from_row >= 5:
                    return True
        
        return False
    
    def will_resolve_check(self, from_pos, to_pos):
        

        temp_board = [row[:] for row in self.board]
        from_row, from_col = from_pos
        to_row, to_col = to_pos
        
        temp_board[to_row][to_col] = temp_board[from_row][from_col]
        temp_board[from_row][from_col] = '  '
        

        return not self.is_in_check(temp_board, self.current_player)
    
    def has_legal_moves(self, player):
        
        for from_row in range(10):
            for from_col in range(9):
                piece = self.board[from_row][from_col]
                if piece != '  ' and piece[0] == player:
                    for to_row in range(10):
                        for to_col in range(9):
                            if self.is_valid_move((from_row, from_col), (to_row, to_col)):
                                return True
        return False
    
    def check_game_over(self):
        

        red_king_exists = False
        black_king_exists = False
        
        for row in range(10):
            for col in range(9):
                piece = self.board[row][col]
                if piece == 'R帅':
                    red_king_exists = True
                elif piece == 'B将':
                    black_king_exists = True
        
        if not red_king_exists:
            self.game_over = True
            self.winner = 'B'
            return True
        
        if not black_king_exists:
            self.game_over = True
            self.winner = 'R'
            return True
        

        if self.in_check:
            if not self.has_legal_moves(self.current_player):
                self.game_over = True
                self.winner = 'B' if self.current_player == 'R' else 'R'
                return True
        

        if not self.in_check:
            if not self.has_legal_moves(self.current_player):
                self.game_over = True
                self.draw = True
                return True
        

        board_state = str(self.board)
        if board_state in self.repetition_count:
            self.repetition_count[board_state] += 1
            if self.repetition_count[board_state] >= 3:
                self.game_over = True
                self.draw = True
                return True
        else:
            self.repetition_count[board_state] = 1
        

        if self.player_time['R'] <= 0:
            self.game_over = True
            self.winner = 'B'
            return True
        
        if self.player_time['B'] <= 0:
            self.game_over = True
            self.winner = 'R'
            return True
        
        return False
    
    def move_piece(self, from_pos, to_pos):
        
        if not self.is_valid_move(from_pos, to_pos):
            return False
        
        from_row, from_col = from_pos
        to_row, to_col = to_pos
        from_piece = self.board[from_row][from_col]
        to_piece = self.board[to_row][to_col]
        

        board_copy = [row[:] for row in self.board]
        history_item = {
            'board': board_copy,
            'current_player': self.current_player,
            'game_over': self.game_over,
            'undo_count': self.undo_count.copy(),
            'in_check': self.in_check,
            'checking_pieces': self.checking_pieces.copy(),
            'last_move': self.last_move,
            'move_count': self.move_count,
            'player_time': self.player_time.copy()
        }
        self.history.append(history_item)
        

        move_record = {
            'from': from_pos,
            'to': to_pos,
            'piece': from_piece,
            'capture': to_piece if to_piece != '  ' else None,
            'player': self.current_player,
            'move_number': self.move_count // 2 + 1,
            'timestamp': time.time() - self.start_time,
            'notation': self.format_move_standard(from_pos, to_pos, from_piece, 
                                                 to_piece if to_piece != '  ' else None)
        }
        self.game_record.append(move_record)
        

        if to_piece in ['R帅', 'B将']:
            self.game_over = True
            self.winner = 'R' if from_piece[0] == 'R' else 'B'
        

        self.board[to_row][to_col] = from_piece
        self.board[from_row][from_col] = '  '
        

        self.last_move = (from_pos, to_pos, from_piece)
        

        self.move_count += 1
        

        self.current_player = 'B' if self.current_player == 'R' else 'R'
        

        self.in_check = self.is_in_check()
        

        self.selected_piece = None
        

        self.last_move_time = time.time()
        

        if not self.game_over:
            self.check_game_over()
        
        return True
    
    def undo_move(self):
        
        if not self.history:
            print("没有可以悔棋的记录！")
            return False
        
        player = 'B' if self.current_player == 'R' else 'R'
        if self.undo_count[player] >= self.max_undo:
            print(f"{'红方' if player == 'R' else '黑方'}悔棋次数已达上限！")
            return False
        
        last_state = self.history.pop()
        

        self.board = last_state['board']
        self.current_player = last_state['current_player']
        self.game_over = last_state['game_over']
        self.undo_count = last_state['undo_count']
        self.in_check = last_state['in_check']
        self.checking_pieces = last_state['checking_pieces']
        self.last_move = last_state['last_move']
        self.move_count = last_state['move_count']
        self.player_time = last_state['player_time']
        

        if self.game_record:
            self.game_record.pop()
        

        self.undo_count[player] += 1
        

        self.selected_piece = None
        
        print(f"{'红方' if player == 'R' else '黑方'}悔棋成功！")
        return True
    
    def save_game(self, filename=None):
        
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"chess_game_{timestamp}.pkl"
        
        game_state = {
            'board': self.board,
            'current_player': self.current_player,
            'game_over': self.game_over,
            'undo_count': self.undo_count,
            'in_check': self.in_check,
            'checking_pieces': self.checking_pieces,
            'game_record': self.game_record,
            'player_time': self.player_time,
            'last_move': self.last_move,
            'move_count': self.move_count,
            'start_time': self.start_time,
            'last_move_time': self.last_move_time,
            'repetition_count': self.repetition_count,
            'history': self.history[-10:] if len(self.history) > 10 else self.history,
            'blind_mode': self.blind_mode
        }
        
        try:
            with open(filename, 'wb') as f:
                pickle.dump(game_state, f)
            print(f"游戏已保存到 {filename}")
            return True
        except Exception as e:
            print(f"保存游戏失败: {e}")
            return False
    
    def load_game(self, filename=None):
        
        if filename is None:

            files = [f for f in os.listdir('.') if f.startswith('chess_game_') and f.endswith('.pkl')]
            if not files:
                print("没有找到保存的游戏文件")
                return False
            filename = max(files, key=os.path.getctime)
        
        try:
            with open(filename, 'rb') as f:
                game_state = pickle.load(f)
            
            self.board = game_state['board']
            self.current_player = game_state['current_player']
            self.game_over = game_state['game_over']
            self.undo_count = game_state['undo_count']
            self.in_check = game_state['in_check']
            self.checking_pieces = game_state['checking_pieces']
            self.game_record = game_state['game_record']
            self.player_time = game_state['player_time']
            self.last_move = game_state['last_move']
            self.move_count = game_state['move_count']
            self.start_time = game_state['start_time']
            self.last_move_time = game_state.get('last_move_time', time.time())
            self.repetition_count = game_state.get('repetition_count', {})
            self.history = game_state.get('history', [])
            self.blind_mode = game_state.get('blind_mode', False)
            

            time_diff = time.time() - self.last_move_time
            if self.current_player == 'R':
                self.player_time['R'] = max(0, self.player_time['R'] - time_diff)
            else:
                self.player_time['B'] = max(0, self.player_time['B'] - time_diff)
            self.last_move_time = time.time()
            
            print(f"已从 {filename} 加载游戏")
            return True
        except Exception as e:
            print(f"加载游戏失败: {e}")
            return False
    
    def show_game_record(self):
        
        self.clear_screen()
        print("                          完整棋谱")
        
        if not self.game_record:
            print("暂无棋谱记录")
            print("\n按回车键返回...")
            input()
            return
        
        print(f"总步数: {len(self.game_record)}")
        print(f"游戏时长: {self.format_time(time.time() - self.start_time)}")
        print()
        

        for i in range(0, len(self.game_record), 2):

            red_move = self.game_record[i]
            move_num = red_move['move_number']
            
            from_coord = self.format_coordinate(*red_move['from'])
            to_coord = self.format_coordinate(*red_move['to'])
            piece_name = red_move['piece'][1:]
            capture = "吃" if red_move['capture'] else ""
            
            red_str = f"{move_num:3d}. 红方{piece_name:2s} {from_coord:3s}→{to_coord:3s} {capture:2s} ({red_move['notation']})"
            

            if i + 1 < len(self.game_record):
                black_move = self.game_record[i + 1]
                from_coord = self.format_coordinate(*black_move['from'])
                to_coord = self.format_coordinate(*black_move['to'])
                piece_name = black_move['piece'][1:]
                capture = "吃" if black_move['capture'] else ""
                
                black_str = f"黑方{piece_name:2s} {from_coord:3s}→{to_coord:3s} {capture:2s} ({black_move['notation']})"
                print(f"{red_str}  |  {black_str}")
            else:
                print(f"{red_str}")
                
        print("按回车键返回...")
        input()
    
    def parse_input(self, input_str):
        
        input_str = input_str.strip().lower()
        

        if input_str == 'q':
            return 'quit'
        elif input_str == 'r':
            return 'restart'
        elif input_str == 'u':
            return 'undo'
        elif input_str == 's':
            return 'save'
        elif input_str == 'l':
            return 'load'
        elif input_str == 'p':
            return 'record'
        elif input_str == 'v':
            return 'toggle_view'
        elif input_str == 'h':
            return 'help'
        elif input_str == 'c':
            return 'cancel'
        


        parts = input_str.replace('-', ' ').split()
        
        if len(parts) == 2:
            from_coord = self.convert_coordinate(parts[0])
            to_coord = self.convert_coordinate(parts[1])
            
            if from_coord and to_coord:
                return ('move', from_coord, to_coord)
        

        elif len(parts) == 1:
            coord = self.convert_coordinate(parts[0])
            if coord:
                return ('select', coord)
        
        return 'invalid'
    
    def show_help(self):
        
        self.clear_screen()
        print("                           帮助信息")
        
        print("\n一、基本操作:")
        print("  1. 移动棋子: 输入起点和终点坐标，如 'a2 a3' 或 'a2-a3'")
        print("  2. 选择棋子: 只输入一个坐标，如 'a2'")
        print("  3. 取消选择: 输入 'c'")
        print("  4. 悔棋: 输入 'u' (每方最多3次)")
        
        print("\n二、坐标系统:")
        print("  列: a b c d e f g h i (从左到右)")
        print("  行: 0 1 2 3 4 5 6 7 8 9 (从黑方到红方)")
        print("  示例: a0=黑方左车, i9=红方右车")
        
        print("\n三、特殊命令:")
        print("  q - 退出游戏      r - 重新开始")
        print("  s - 保存游戏      l - 加载游戏")
        print("  p - 显示棋谱      v - 切换视图模式")
        print("  h - 显示帮助")
        
        print("\n四、记谱说明:")
        print("  标准记谱格式: 棋子符号+起点+终点")
        print("  棋子符号: R(车) N(马) B(相/象) A(仕/士) K(帅/将) C(炮) P(兵/卒)")
        print("  红方大写，黑方小写，吃子用x表示")
        print("  示例: Ra2a3 (红车a2到a3), nc3xe4 (黑马c3吃e4)")
        
        print("\n五、游戏规则:")
        print("  - 将帅不能直接对面")
        print("  - 被将军时必须应将")
        print("  - 困毙判负")
        print("  - 60回合无吃子判和")
        print("  - 重复局面3次判和")
        
        print("按回车键返回游戏...")
        input()
    
    def get_input(self):
        
        try:
            if self.selected_piece is None:

                prompt = f"{'红方' if self.current_player == 'R' else '黑方'}走棋: "
                print(prompt, end="")
                input_str = input().strip().lower()
                

                if input_str in ['q', 'quit']:
                    return 'quit'
                elif input_str in ['r', 'restart']:
                    return 'restart'
                elif input_str in ['u', 'undo']:
                    return 'undo'
                elif input_str in ['s', 'save']:
                    return 'save'
                elif input_str in ['l', 'load']:
                    return 'load'
                elif input_str in ['p', 'record']:
                    return 'record'
                elif input_str in ['v', 'toggle']:
                    return 'toggle_view'
                elif input_str in ['h', 'help']:
                    return 'help'
                elif input_str in ['c', 'cancel']:
                    print("没有选中棋子，无需取消")
                    return 'invalid'
                

                parts = input_str.replace('-', ' ').split()
                
                if len(parts) == 2:

                    from_coord = self.convert_coordinate(parts[0])
                    to_coord = self.convert_coordinate(parts[1])
                    
                    if from_coord and to_coord:

                        row, col = from_coord
                        piece = self.board[row][col]
                        if piece != '  ' and piece[0] == self.current_player:
                            return ('move', from_coord, to_coord)
                        else:
                            print("请选择己方棋子！")
                            return 'invalid'
                    else:
                        print("无效的坐标格式！")
                        return 'invalid'
                        
                elif len(parts) == 1:
                    coord = self.convert_coordinate(parts[0])
                    if coord:
                        row, col = coord
                        piece = self.board[row][col]
                        if piece != '  ' and piece[0] == self.current_player:
                            self.selected_piece = (row, col)
                            return 'selected'
                        else:
                            print("请选择己方棋子！")
                            return 'invalid'
                    else:
                        print("无效的坐标格式！")
                        return 'invalid'
                else:
                    print("输入格式错误！请使用 'a2 a3' 或 'a2' 格式")
                    return 'invalid'
                    
            else:
                selected_coord = self.format_coordinate(*self.selected_piece)
                prompt = f"已选择 {selected_coord}, 输入目标坐标 (或c取消): "
                print(prompt, end="")
                input_str = input().strip().lower()
                
                if input_str in ['c', 'cancel']:
                    self.selected_piece = None
                    print("已取消选择")
                    return 'cancel'
                elif input_str in ['q', 'quit']:
                    self.selected_piece = None
                    return 'quit'
                elif input_str in ['r', 'restart']:
                    self.selected_piece = None
                    return 'restart'
                elif input_str in ['u', 'undo']:
                    self.selected_piece = None
                    return 'undo'
                elif input_str in ['s', 'save']:
                    self.selected_piece = None
                    return 'save'
                elif input_str in ['l', 'load']:
                    self.selected_piece = None
                    return 'load'
                elif input_str in ['p', 'record']:
                    self.selected_piece = None
                    return 'record'
                elif input_str in ['v', 'toggle']:
                    self.selected_piece = None
                    return 'toggle_view'
                elif input_str in ['h', 'help']:
                    self.selected_piece = None
                    return 'help'
                
                to_coord = self.convert_coordinate(input_str)
                if to_coord:
                    return ('move', self.selected_piece, to_coord)
                else:
                    parts = input_str.replace('-', ' ').split()
                    if len(parts) == 2:
                        self.selected_piece = None
                        print("检测到两个坐标，请重新开始选择")
                        return 'invalid'
                    else:
                        print("无效的坐标格式！")
                        return 'invalid'
                
        except (ValueError, IndexError, EOFError):
            return 'invalid'
    
    def play(self):
        print("终端中国象棋")
        
        while not self.game_over:
            self.display_board()
            
            if self.player_time[self.current_player] <= 0:
                self.game_over = True
                self.winner = 'B' if self.current_player == 'R' else 'R'
                break
            
            # 如果是AI回合，自动决策
            if self.ai_mode == self.current_player:
                move = self.get_ai_move()
                if move:
                    from_pos, to_pos = move
                    if self.move_piece(from_pos, to_pos):
                        continue
                    else:
                        print("AI走法无效！")
                        break
                else:
                    print("AI无合法走法，游戏结束")
                    self.game_over = True
                    break
            else:
                action = self.get_input()
                
                if action == 'quit':
                    if input("确定要退出吗？(y/n): ").lower() == 'y':
                        print("游戏结束！")
                        break
                    continue
                    
                elif action == 'restart':
                    if input("确定要重新开始吗？(y/n): ").lower() == 'y':
                        self.__init__(blind_mode=self.blind_mode, ai_mode=self.ai_mode)
                    continue
                    
                elif action == 'undo':
                    self.undo_move()
                    input("按回车继续...")
                    continue
                    
                elif action == 'save':
                    filename = input("输入保存文件名（直接回车使用默认）: ").strip()
                    if filename:
                        self.save_game(filename)
                    else:
                        self.save_game()
                    input("按回车继续...")
                    continue
                    
                elif action == 'load':
                    filename = input("输入要加载的文件名（直接回车加载最新）: ").strip()
                    if filename:
                        self.load_game(filename)
                    else:
                        self.load_game()
                    input("按回车继续...")
                    continue
                    
                elif action == 'record':
                    self.show_game_record()
                    continue
                    
                elif action == 'toggle_view':
                    self.blind_mode = not self.blind_mode
                    print(f"切换为{'盲棋' if self.blind_mode else '正常'}模式")
                    input("按回车继续...")
                    continue
                    
                elif action == 'help':
                    self.show_help()
                    continue
                    
                elif action == 'cancel':
                    input("按回车继续...")
                    continue
                    
                elif action == 'invalid':
                    input("按回车继续...")
                    continue
                    
                elif action == 'selected':
                    continue
                    
                elif isinstance(action, tuple) and action[0] == 'move':
                    from_pos, to_pos = action[1], action[2]
                    
                    if not self.move_piece(from_pos, to_pos):
                        print("非法移动！")
                        input("按回车继续...")
    
    def display_game_result(self):
        self.display_board()
        
        if self.draw:
            print("             游戏结束 - 和棋！")
            print("\n和棋原因:")
            if self.player_time['R'] <= 0 or self.player_time['B'] <= 0:
                print("  - 时间耗尽")
            else:
                print("  - 困毙或重复局面")
                
        elif self.winner == 'R':
            print("             游戏结束 - 红方胜利！")
            print("\n胜利原因:")
            if not any(piece == 'B将' for row in self.board for piece in row):
                print("  - 黑将被吃")
            elif self.player_time['B'] <= 0:
                print("  - 黑方时间耗尽")
            else:
                print("  - 将死")
                
        else:
            print("             游戏结束 - 黑方胜利！")
            print("\n胜利原因:")
            if not any(piece == 'R帅' for row in self.board for piece in row):
                print("  - 红帅被吃")
            elif self.player_time['R'] <= 0:
                print("  - 红方时间耗尽")
            else:
                print("  - 将死")
        
        print(f"\n游戏统计:")
        print(f"  总步数: {self.move_count}")
        print(f"  游戏时长: {self.format_time(time.time() - self.start_time)}")
        print(f"  红方用时: {self.format_time(900 - self.player_time['R'])}")
        print(f"  黑方用时: {self.format_time(900 - self.player_time['B'])}")
        
        if input("\n是否显示完整棋谱？(y/n): ").lower() == 'y':
            self.show_game_record()
        
        print("感谢游戏！")


def main():
    print("中国象棋")
    print("\n选择游戏模式:")
    print("1. 正常模式 (双人对战)")
    print("2. 盲棋模式 (双人对战)")
    print("3. AI对战 (红方AI)")
    print("4. AI对战 (黑方AI)")
    print("5. 加载最近保存的游戏")
    print("6. 退出")
    
    choice = input("\n请选择 (1-6): ").strip()
    
    if choice == '1':
        game = ChineseChess(blind_mode=False)
        game.play()
    elif choice == '2':
        game = ChineseChess(blind_mode=True)
        game.play()
    elif choice == '3':
        game = ChineseChess(blind_mode=False, ai_mode='R')
        game.play()
    elif choice == '4':
        game = ChineseChess(blind_mode=False, ai_mode='B')
        game.play()
    elif choice == '5':
        game = ChineseChess()
        if game.load_game():
            game.play()
        else:
            print("加载失败，开始新游戏")
            game = ChineseChess(blind_mode=False)
            game.play()
    elif choice == '6':
        print("再见！")
    else:
        print("无效选择，开始正常模式")
        game = ChineseChess(blind_mode=False)
        game.play()


if __name__ == "__main__":
    main()
    