"""
神经网络模型定义 - AlphaZero风格架构
=====================================
双头网络结构：
- 策略网络 (Policy Network): 预测最佳走法概率分布
- 价值网络 (Value Network): 评估当前局面价值

支持多种骨干网络：
- 基础CNN
- 残差网络 (ResNet)
- 注意力机制 (CBAM)
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Tuple, Optional, Dict, List
import math


# ============================================================================
# 基础模块
# ============================================================================

class ConvBlock(nn.Module):
    """卷积块：Conv + BatchNorm + ReLU"""
    
    def __init__(self, in_channels: int, out_channels: int,
                 kernel_size: int = 3, padding: int = 1):
        super().__init__()
        self.conv = nn.Conv2d(in_channels, out_channels, kernel_size, 
                              padding=padding, bias=False)
        self.bn = nn.BatchNorm2d(out_channels)
        self.relu = nn.ReLU(inplace=True)
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.relu(self.bn(self.conv(x)))


class ResidualBlock(nn.Module):
    """残差块"""
    
    def __init__(self, channels: int):
        super().__init__()
        self.conv1 = nn.Conv2d(channels, channels, kernel_size=3, 
                               padding=1, bias=False)
        self.bn1 = nn.BatchNorm2d(channels)
        self.conv2 = nn.Conv2d(channels, channels, kernel_size=3, 
                               padding=1, bias=False)
        self.bn2 = nn.BatchNorm2d(channels)
        self.relu = nn.ReLU(inplace=True)
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        residual = x
        out = self.relu(self.bn1(self.conv1(x)))
        out = self.bn2(self.conv2(out))
        out += residual
        return self.relu(out)


class SEBlock(nn.Module):
    """Squeeze-and-Excitation 块"""
    
    def __init__(self, channels: int, reduction: int = 16):
        super().__init__()
        self.fc = nn.Sequential(
            nn.AdaptiveAvgPool2d(1),
            nn.Flatten(),
            nn.Linear(channels, channels // reduction, bias=False),
            nn.ReLU(inplace=True),
            nn.Linear(channels // reduction, channels, bias=False),
            nn.Sigmoid()
        )
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        batch, channels, _, _ = x.size()
        y = self.fc(x).view(batch, channels, 1, 1)
        return x * y


class CBAM(nn.Module):
    """Convolutional Block Attention Module"""
    
    def __init__(self, channels: int, reduction: int = 16):
        super().__init__()
        # Channel attention
        self.channel_attention = nn.Sequential(
            nn.AdaptiveAvgPool2d(1),
            nn.Flatten(),
            nn.Linear(channels, channels // reduction, bias=False),
            nn.ReLU(inplace=True),
            nn.Linear(channels // reduction, channels, bias=False),
            nn.Sigmoid()
        )
        # Spatial attention
        self.spatial_attention = nn.Sequential(
            nn.Conv2d(2, 1, kernel_size=7, padding=3, bias=False),
            nn.Sigmoid()
        )
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        batch, channels, _, _ = x.size()
        # Channel attention
        ca = self.channel_attention(x).view(batch, channels, 1, 1)
        x = x * ca
        # Spatial attention
        avg_out = torch.mean(x, dim=1, keepdim=True)
        max_out, _ = torch.max(x, dim=1, keepdim=True)
        sa = self.spatial_attention(torch.cat([avg_out, max_out], dim=1))
        x = x * sa
        return x


class ResidualBlockSE(nn.Module):
    """带SE注意力的残差块"""
    
    def __init__(self, channels: int, use_se: bool = True):
        super().__init__()
        self.conv1 = nn.Conv2d(channels, channels, kernel_size=3, 
                               padding=1, bias=False)
        self.bn1 = nn.BatchNorm2d(channels)
        self.conv2 = nn.Conv2d(channels, channels, kernel_size=3, 
                               padding=1, bias=False)
        self.bn2 = nn.BatchNorm2d(channels)
        self.se = SEBlock(channels) if use_se else nn.Identity()
        self.relu = nn.ReLU(inplace=True)
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        residual = x
        out = self.relu(self.bn1(self.conv1(x)))
        out = self.bn2(self.conv2(out))
        out = self.se(out)
        out += residual
        return self.relu(out)


class ResidualBlockCBAM(nn.Module):
    """带CBAM注意力的残差块"""
    
    def __init__(self, channels: int):
        super().__init__()
        self.conv1 = nn.Conv2d(channels, channels, kernel_size=3, 
                               padding=1, bias=False)
        self.bn1 = nn.BatchNorm2d(channels)
        self.conv2 = nn.Conv2d(channels, channels, kernel_size=3, 
                               padding=1, bias=False)
        self.bn2 = nn.BatchNorm2d(channels)
        self.cbam = CBAM(channels)
        self.relu = nn.ReLU(inplace=True)
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        residual = x
        out = self.relu(self.bn1(self.conv1(x)))
        out = self.bn2(self.conv2(out))
        out = self.cbam(out)
        out += residual
        return self.relu(out)


# ============================================================================
# AlphaZero风格双头网络
# ============================================================================

class ChessNetZero(nn.Module):
    """
    AlphaZero风格象棋神经网络
    
    结构：
    1. 输入层：14通道特征平面
    2. 骨干网络：残差块堆叠
    3. 策略头：预测走法概率分布 (8100维)
    4. 价值头：预测局面价值 (1维, [-1, 1])
    
    输入: (batch, 14, 10, 9)
          - 通道 0-6: 红方棋子
          - 通道 7-13: 黑方棋子
    
    输出: (policy, value)
          - policy: (batch, 8100) 走法概率分布
          - value: (batch, 1) 局面价值
    """
    
    def __init__(self, 
                 num_blocks: int = 10,
                 hidden_channels: int = 128,
                 policy_channels: int = 32,
                 value_channels: int = 32,
                 value_hidden: int = 256):
        """
        Args:
            num_blocks: 残差块数量
            hidden_channels: 隐藏层通道数
            policy_channels: 策略头通道数
            value_channels: 价值头通道数
            value_hidden: 价值头隐藏层大小
        """
        super().__init__()
        
        # 输入卷积层
        self.conv_in = nn.Sequential(
            nn.Conv2d(14, hidden_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(hidden_channels),
            nn.ReLU(inplace=True)
        )
        
        # 残差块骨干网络
        self.res_blocks = nn.ModuleList([
            ResidualBlock(hidden_channels) for _ in range(num_blocks)
        ])
        
        # 策略头
        self.policy_conv = nn.Sequential(
            nn.Conv2d(hidden_channels, policy_channels, kernel_size=1, bias=False),
            nn.BatchNorm2d(policy_channels),
            nn.ReLU(inplace=True)
        )
        self.policy_bn = nn.BatchNorm1d(policy_channels * 10 * 9)
        self.policy_fc = nn.Linear(policy_channels * 10 * 9, 8100)
        
        # 价值头
        self.value_conv = nn.Sequential(
            nn.Conv2d(hidden_channels, value_channels, kernel_size=1, bias=False),
            nn.BatchNorm2d(value_channels),
            nn.ReLU(inplace=True)
        )
        self.value_fc1 = nn.Linear(value_channels * 10 * 9, value_hidden)
        self.value_fc2 = nn.Linear(value_hidden, 1)
        
        # 初始化
        self._init_weights()
    
    def _init_weights(self):
        for m in self.modules():
            if isinstance(m, nn.Conv2d):
                nn.init.kaiming_normal_(m.weight, mode='fan_out', nonlinearity='relu')
            elif isinstance(m, nn.BatchNorm2d) or isinstance(m, nn.BatchNorm1d):
                nn.init.constant_(m.weight, 1)
                nn.init.constant_(m.bias, 0)
            elif isinstance(m, nn.Linear):
                nn.init.normal_(m.weight, 0, 0.01)
                nn.init.constant_(m.bias, 0)
    
    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        """
        前向传播
        
        Args:
            x: 输入特征 (batch, 14, 10, 9)
        
        Returns:
            policy: 走法概率logits (batch, 8100)
            value: 局面价值 (batch, 1)
        """
        # 骨干网络
        x = self.conv_in(x)
        for res_block in self.res_blocks:
            x = res_block(x)
        
        # 策略头
        policy = self.policy_conv(x)
        policy = policy.view(policy.size(0), -1)
        policy = F.relu(self.policy_bn(policy))
        policy = self.policy_fc(policy)
        
        # 价值头
        value = self.value_conv(x)
        value = value.view(value.size(0), -1)
        value = F.relu(self.value_fc1(value))
        value = torch.tanh(self.value_fc2(value))
        
        return policy, value
    
    def get_policy(self, x: torch.Tensor) -> torch.Tensor:
        """只获取策略输出"""
        policy, _ = self.forward(x)
        return policy
    
    def get_value(self, x: torch.Tensor) -> torch.Tensor:
        """只获取价值输出"""
        _, value = self.forward(x)
        return value
    
    def get_feature(self, x: torch.Tensor) -> torch.Tensor:
        """获取骨干网络特征"""
        x = self.conv_in(x)
        for res_block in self.res_blocks:
            x = res_block(x)
        return x


class ChessNetZeroSE(nn.Module):
    """
    带SE注意力的AlphaZero风格网络
    """
    
    def __init__(self, 
                 num_blocks: int = 10,
                 hidden_channels: int = 128):
        super().__init__()
        
        # 输入层
        self.conv_in = nn.Sequential(
            nn.Conv2d(14, hidden_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(hidden_channels),
            nn.ReLU(inplace=True)
        )
        
        # SE-ResNet骨干
        self.res_blocks = nn.ModuleList([
            ResidualBlockSE(hidden_channels) for _ in range(num_blocks)
        ])
        
        # 策略头
        self.policy_head = nn.Sequential(
            nn.Conv2d(hidden_channels, 32, kernel_size=1, bias=False),
            nn.BatchNorm2d(32),
            nn.ReLU(inplace=True),
            nn.Flatten(),
            nn.Linear(32 * 10 * 9, 8100)
        )
        
        # 价值头
        self.value_head = nn.Sequential(
            nn.Conv2d(hidden_channels, 32, kernel_size=1, bias=False),
            nn.BatchNorm2d(32),
            nn.ReLU(inplace=True),
            nn.Flatten(),
            nn.Linear(32 * 10 * 9, 256),
            nn.ReLU(inplace=True),
            nn.Linear(256, 1),
            nn.Tanh()
        )
    
    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        x = self.conv_in(x)
        for res_block in self.res_blocks:
            x = res_block(x)
        
        policy = self.policy_head(x)
        value = self.value_head(x)
        
        return policy, value


class ChessNetZeroCBAM(nn.Module):
    """
    带CBAM注意力的AlphaZero风格网络
    """
    
    def __init__(self, 
                 num_blocks: int = 8,
                 hidden_channels: int = 128):
        super().__init__()
        
        # 输入层
        self.conv_in = nn.Sequential(
            nn.Conv2d(14, hidden_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(hidden_channels),
            nn.ReLU(inplace=True)
        )
        
        # CBAM-ResNet骨干
        self.res_blocks = nn.ModuleList([
            ResidualBlockCBAM(hidden_channels) for _ in range(num_blocks)
        ])
        
        # 策略头
        self.policy_head = nn.Sequential(
            nn.Conv2d(hidden_channels, 32, kernel_size=1, bias=False),
            nn.BatchNorm2d(32),
            nn.ReLU(inplace=True),
            nn.Flatten(),
            nn.Linear(32 * 10 * 9, 8100)
        )
        
        # 价值头
        self.value_head = nn.Sequential(
            nn.Conv2d(hidden_channels, 32, kernel_size=1, bias=False),
            nn.BatchNorm2d(32),
            nn.ReLU(inplace=True),
            nn.Flatten(),
            nn.Linear(32 * 10 * 9, 256),
            nn.ReLU(inplace=True),
            nn.Linear(256, 1),
            nn.Tanh()
        )
    
    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        x = self.conv_in(x)
        for res_block in self.res_blocks:
            x = res_block(x)
        
        policy = self.policy_head(x)
        value = self.value_head(x)
        
        return policy, value


class ChessNetZeroLite(nn.Module):
    """
    轻量级AlphaZero风格网络
    适合移动设备或资源受限环境
    """
    
    def __init__(self, 
                 num_blocks: int = 5,
                 hidden_channels: int = 64):
        super().__init__()
        
        # 输入层
        self.conv_in = nn.Sequential(
            nn.Conv2d(14, hidden_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(hidden_channels),
            nn.ReLU(inplace=True)
        )
        
        # 轻量残差块
        self.res_blocks = nn.ModuleList([
            ResidualBlock(hidden_channels) for _ in range(num_blocks)
        ])
        
        # 策略头
        self.policy_head = nn.Sequential(
            nn.Conv2d(hidden_channels, 16, kernel_size=1, bias=False),
            nn.BatchNorm2d(16),
            nn.ReLU(inplace=True),
            nn.Flatten(),
            nn.Linear(16 * 10 * 9, 8100)
        )
        
        # 价值头
        self.value_head = nn.Sequential(
            nn.Conv2d(hidden_channels, 16, kernel_size=1, bias=False),
            nn.BatchNorm2d(16),
            nn.ReLU(inplace=True),
            nn.Flatten(),
            nn.Linear(16 * 10 * 9, 128),
            nn.ReLU(inplace=True),
            nn.Linear(128, 1),
            nn.Tanh()
        )
    
    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        x = self.conv_in(x)
        for res_block in self.res_blocks:
            x = res_block(x)
        
        policy = self.policy_head(x)
        value = self.value_head(x)
        
        return policy, value


# ============================================================================
# 模型工厂函数
# ============================================================================

def create_model(model_type: str = 'zero', **kwargs) -> nn.Module:
    """
    创建模型
    
    Args:
        model_type: 模型类型
            - 'zero': 标准AlphaZero网络
            - 'zero_se': 带SE注意力的AlphaZero网络
            - 'zero_cbam': 带CBAM注意力的AlphaZero网络
            - 'zero_lite': 轻量级AlphaZero网络
    
    Returns:
        模型实例
    """
    models = {
        'zero': ChessNetZero,
        'zero_se': ChessNetZeroSE,
        'zero_cbam': ChessNetZeroCBAM,
        'zero_lite': ChessNetZeroLite,
    }
    
    if model_type not in models:
        raise ValueError(f"Unknown model type: {model_type}. "
                        f"Available: {list(models.keys())}")
    
    return models[model_type](**kwargs)


def get_model_info(model: nn.Module) -> Dict:
    """获取模型信息"""
    total_params = sum(p.numel() for p in model.parameters())
    trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    
    return {
        'total_params': total_params,
        'trainable_params': trainable_params,
        'total_params_m': total_params / 1e6,
        'trainable_params_m': trainable_params / 1e6,
    }


# ============================================================================
# 损失函数
# ============================================================================

class AlphaZeroLoss(nn.Module):
    """
    AlphaZero损失函数
    
    Loss = (value_loss) + (policy_loss) + (l2_reg)
    
    - value_loss: MSE损失（预测值vs实际结果）
    - policy_loss: 交叉熵损失（MCTS策略vs网络策略）
    - l2_reg: L2正则化
    """
    
    def __init__(self, l2_coef: float = 1e-4):
        super().__init__()
        self.l2_coef = l2_coef
    
    def forward(self, 
                policy_pred: torch.Tensor,
                value_pred: torch.Tensor,
                policy_target: torch.Tensor,
                value_target: torch.Tensor,
                model_params: Optional[torch.Tensor] = None) -> Tuple[torch.Tensor, Dict]:
        """
        计算损失
        
        Args:
            policy_pred: 网络策略输出 (batch, 8100)
            value_pred: 网络价值输出 (batch, 1)
            policy_target: MCTS策略目标 (batch, 8100)
            value_target: 游戏结果 (batch, 1) 范围[-1, 1]
            model_params: 模型参数（用于L2正则化）
        
        Returns:
            total_loss: 总损失
            loss_dict: 各部分损失的字典
        """
        # 价值损失 (MSE)
        value_loss = F.mse_loss(value_pred.squeeze(), value_target.squeeze())
        
        # 策略损失 (交叉熵)
        policy_loss = F.cross_entropy(policy_pred, policy_target)
        
        # 总损失
        total_loss = value_loss + policy_loss
        
        # L2正则化
        l2_loss = torch.tensor(0.0, device=policy_pred.device)
        if model_params is not None and self.l2_coef > 0:
            l2_loss = sum(p.pow(2).sum() for p in model_params)
            total_loss = total_loss + self.l2_coef * l2_loss
        
        loss_dict = {
            'total': total_loss.item(),
            'value': value_loss.item(),
            'policy': policy_loss.item(),
            'l2': l2_loss.item() if isinstance(l2_loss, torch.Tensor) else l2_loss,
        }
        
        return total_loss, loss_dict


# ============================================================================
# 测试代码
# ============================================================================

if __name__ == "__main__":
    print("AlphaZero风格神经网络测试")
    print("=" * 60)
    
    # 测试所有模型
    model_types = ['zero', 'zero_se', 'zero_cbam', 'zero_lite']
    
    for model_type in model_types:
        print(f"\n测试模型: {model_type}")
        model = create_model(model_type)
        info = get_model_info(model)
        
        # 测试前向传播
        dummy_input = torch.randn(4, 14, 10, 9)
        policy, value = model(dummy_input)
        
        print(f"  输入形状: {dummy_input.shape}")
        print(f"  策略输出形状: {policy.shape}")
        print(f"  价值输出形状: {value.shape}")
        print(f"  参数量: {info['total_params_m']:.2f}M")
    
    # 测试损失函数
    print("\n测试损失函数:")
    loss_fn = AlphaZeroLoss()
    policy_pred = torch.randn(4, 8100)
    value_pred = torch.randn(4, 1)
    policy_target = torch.randn(4, 8100).softmax(dim=1)
    value_target = torch.randn(4, 1)
    
    total_loss, loss_dict = loss_fn(policy_pred, value_pred, policy_target, value_target)
    print(f"  损失详情: {loss_dict}")
    
    print("\n所有测试完成!")