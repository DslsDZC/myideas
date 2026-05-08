import numpy as np

class ChaosSpreader:
    def __init__(self, password, subband_index=0, spread_factor=64):
        """
        password: 8位数字字符串
        subband_index: 子带编号（0~15），用于派生不同子带的扩频码
        spread_factor: 扩频倍数
        """
        self.spread_factor = spread_factor
        self.seed = self._password_to_seed(password, subband_index)
        self.sequence = self._generate_chaos()

    def _password_to_seed(self, password, subband_index):
        """将8位密码+子带索引转为0-1之间的初始值"""
        if not (isinstance(password, str) and len(password) == 8 and password.isdigit()):
            raise ValueError("Password must be 8-digit string")
        # 将密码和子带索引混合成数值，再归一化
        val = int(password) + subband_index * 100000000
        # 取小数部分作为种子
        seed = (val % 100000000) / 1e8
        return seed

    def _generate_chaos(self):
        """Logistic映射生成扩频码序列，长度为 spread_factor"""
        x = self.seed
        r = 3.9999
        seq = []
        for _ in range(self.spread_factor):
            x = r * x * (1 - x)
            seq.append(1 if x > 0.5 else -1)
        return np.array(seq, dtype=np.int8)

    def spread(self, bits):
        """将比特序列（0/1）扩频为码片序列（-1/+1）"""
        chips = []
        for b in bits:
            chip = self.sequence if b == 1 else -self.sequence
            chips.extend(chip)
        return np.array(chips, dtype=np.int8)

    def despread(self, chips):
        """将码片序列解扩为软比特（硬判决）"""
        bits = []
        for i in range(0, len(chips), self.spread_factor):
            block = chips[i:i+self.spread_factor]
            if len(block) < self.spread_factor:
                break
            corr = np.sum(block * self.sequence)
            bits.append(1 if corr > 0 else 0)
        return np.array(bits, dtype=np.uint8)