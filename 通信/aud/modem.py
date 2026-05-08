import numpy as np
import reedsolo
import io
from PIL import Image
from chaos import ChaosSpreader


class MultiBandChaosModem:
    def __init__(
        self,
        password="12345678",
        duration_sec=10,
        num_subbands=4,
        spread_factor=32,
        symbol_rate=2000,
        rolloff=0.35,
        subband_start=500,
        subband_end=19000
    ):
        if not (isinstance(password, str) and len(password) == 8 and password.isdigit()):
            raise ValueError("Password must be 8-digit string")
        self.sample_rate = 48000
        self.duration_sec = duration_sec
        self.num_subbands = num_subbands
        self.password = password
        self.spread_factor = spread_factor
        self.symbol_rate = symbol_rate
        self.rolloff = rolloff
        self.subband_start = subband_start
        self.subband_end = subband_end

        # 计算每个符号的采样点数，确保为整数
        self.sps = int(self.sample_rate / self.symbol_rate)
        if self.sps < 2:
            raise ValueError("Symbol rate too high for sample rate")
        if abs(self.sps - self.sample_rate / self.symbol_rate) > 1e-6:
            print(f"Warning: symbol_rate {symbol_rate} does not divide sample_rate {self.sample_rate} exactly, sps = {self.sps}")

        self.subband_centers = np.linspace(subband_start, subband_end, num_subbands)
        self.subband_width = self.subband_centers[1] - self.subband_centers[0]

        self.rrc_filter = self._rrc_filter(self.sps, self.rolloff, 64)
        self.rs = reedsolo.RSCodec(16)

        self.pass_segments = [password[:4], password[4:6], password[6:8]]

        self.tx_spreaders = []
        self.rx_spreaders = []
        for i in range(num_subbands):
            self.tx_spreaders.append(ChaosSpreader(password, i, spread_factor))
            self.rx_spreaders.append(ChaosSpreader(password, i, spread_factor))

        # 生成三段密码的扩频波形（使用子带0）
        self.sync_waveforms = []
        for seg in self.pass_segments:
            seg_bits = self._str_to_bits(seg)
            chips = self.tx_spreaders[0].spread(seg_bits)
            symbols = chips.astype(np.complex64)
            # 确保长度是整数
            upsampled_len = len(symbols) * self.sps
            upsampled = np.zeros(upsampled_len, dtype=np.complex64)
            upsampled[:: self.sps] = symbols
            shaped = np.convolve(upsampled, self.rrc_filter, mode="same")
            t = np.arange(len(shaped)) / self.sample_rate
            carrier = np.exp(2j * np.pi * self.subband_centers[0] * t)
            waveform = (shaped * carrier).real
            self.sync_waveforms.append(waveform)

    def _str_to_bits(self, s):
        bits = []
        for ch in s:
            for b in range(8):
                bits.append((ord(ch) >> b) & 1)
        return np.array(bits, dtype=np.uint8)

    def _bits_to_str(self, bits):
        chars = []
        for i in range(0, len(bits), 8):
            if i + 8 > len(bits):
                break
            byte = 0
            for b in range(8):
                if bits[i + b]:
                    byte |= 1 << b
            chars.append(chr(byte))
        return "".join(chars)

    def _rrc_filter(self, sps, beta, num_taps):
        if num_taps % 2 == 0:
            num_taps += 1
        t = np.arange(-(num_taps // 2), num_taps // 2 + 1) / sps
        h = np.zeros_like(t, dtype=float)
        for i, ti in enumerate(t):
            if ti == 0.0:
                h[i] = 1.0 - beta + 4.0 * beta / np.pi
            elif abs(ti) == 1.0 / (4.0 * beta):
                h[i] = (beta / np.sqrt(2)) * (
                    (1 + 2 / np.pi) * np.sin(np.pi / (4 * beta))
                    + (1 - 2 / np.pi) * np.cos(np.pi / (4 * beta))
                )
            else:
                numerator = np.sin(np.pi * ti * (1 - beta)) + 4 * beta * ti * np.cos(
                    np.pi * ti * (1 + beta)
                )
                denominator = np.pi * ti * (1 - (4 * beta * ti) ** 2)
                h[i] = numerator / denominator
        h = h / np.sum(h)
        return h

    def encode_image(self, img_bytes):
        encoded = self.rs.encode(img_bytes)
        bits = []
        for byte in encoded:
            for b in range(8):
                bits.append((byte >> b) & 1)
        bits = np.array(bits, dtype=np.uint8)

        total_bits = len(bits)
        bits_per_subband = total_bits // self.num_subbands
        subband_bits = []
        start = 0
        for i in range(self.num_subbands):
            end = start + bits_per_subband
            if i == self.num_subbands - 1:
                end = total_bits
            subband_bits.append(bits[start:end])
            start = end

        total_samples = int(self.duration_sec * self.sample_rate)
        tx_signal = np.zeros(total_samples, dtype=float)

        for i in range(self.num_subbands):
            chips = self.tx_spreaders[i].spread(subband_bits[i])
            symbols = chips.astype(np.complex64)
            upsampled_len = len(symbols) * self.sps
            upsampled = np.zeros(upsampled_len, dtype=np.complex64)
            upsampled[:: self.sps] = symbols
            shaped = np.convolve(upsampled, self.rrc_filter, mode="same")
            t = np.arange(len(shaped)) / self.sample_rate
            carrier = np.exp(2j * np.pi * self.subband_centers[i] * t)
            subband_signal = (shaped * carrier).real
            max_len = min(len(subband_signal), total_samples)
            tx_signal[:max_len] += subband_signal[:max_len]

        len_sync = len(self.sync_waveforms[0])
        pos1 = int(0.1 * total_samples)
        pos2 = int(0.5 * total_samples)
        pos3 = int(0.9 * total_samples)

        def insert_waveform(signal, waveform, pos):
            end = pos + len(waveform)
            if end <= len(signal):
                signal[pos:end] += waveform
            else:
                signal[pos:] += waveform[: len(signal) - pos]

        insert_waveform(tx_signal, self.sync_waveforms[0], pos1)
        insert_waveform(tx_signal, self.sync_waveforms[1], pos2)
        insert_waveform(tx_signal, self.sync_waveforms[2], pos3)

        max_val = np.max(np.abs(tx_signal))
        if max_val > 0:
            tx_signal = tx_signal / max_val * 0.95

        pcm = (tx_signal * 32767).astype(np.int16)
        return pcm.tobytes(), self.sample_rate

    def decode_audio(self, audio, sample_rate, password):
        if sample_rate != self.sample_rate:
            return None

        try:
            test_spreader = ChaosSpreader(password, 0, self.spread_factor)
        except ValueError:
            return None

        test_waveforms = []
        for seg in [password[:4], password[4:6], password[6:8]]:
            seg_bits = self._str_to_bits(seg)
            chips = test_spreader.spread(seg_bits)
            symbols = chips.astype(np.complex64)
            upsampled_len = len(symbols) * self.sps
            upsampled = np.zeros(upsampled_len, dtype=np.complex64)
            upsampled[:: self.sps] = symbols
            shaped = np.convolve(upsampled, self.rrc_filter, mode="same")
            t = np.arange(len(shaped)) / self.sample_rate
            carrier = np.exp(2j * np.pi * self.subband_centers[0] * t)
            waveform = (shaped * carrier).real
            test_waveforms.append(waveform)

        total_len = len(audio)
        expected_pos = [
            int(0.1 * total_len),
            int(0.5 * total_len),
            int(0.9 * total_len),
        ]
        peaks = []
        for wf in test_waveforms:
            corr = np.correlate(audio, wf, mode="valid")
            peak_idx = np.argmax(np.abs(corr))
            peak_val = np.abs(corr[peak_idx])
            avg_val = np.mean(np.abs(corr))
            if peak_val < 3 * avg_val:
                return None
            peaks.append(peak_idx)
        for p, ep in zip(peaks, expected_pos):
            if abs(p - ep) > 0.1 * total_len:
                return None

        all_bits = []
        for i in range(self.num_subbands):
            fft_audio = np.fft.rfft(audio)
            freqs = np.fft.rfftfreq(len(audio), d=1 / self.sample_rate)
            band_low = self.subband_centers[i] - self.subband_width / 2
            band_high = self.subband_centers[i] + self.subband_width / 2
            mask = (freqs >= band_low) & (freqs <= band_high)
            window = np.hamming(21)
            mask_float = mask.astype(float)
            mask_smooth = np.convolve(mask_float, window, mode="same")
            mask_smooth = np.clip(mask_smooth, 0, 1)
            filtered_fft = fft_audio * mask_smooth
            subband_audio = np.fft.irfft(filtered_fft)

            t = np.arange(len(subband_audio)) / self.sample_rate
            carrier = np.exp(-2j * np.pi * self.subband_centers[i] * t)
            baseband = subband_audio * carrier
            filtered = np.convolve(baseband, self.rrc_filter, mode="same")
            sync_start = peaks[0]
            start_idx = sync_start % self.sps
            sym_vals = filtered[start_idx :: self.sps]

            # 软判决解扩
            recovered_bits = []
            for j in range(0, len(sym_vals), self.spread_factor):
                block = sym_vals[j:j+self.spread_factor]
                if len(block) < self.spread_factor:
                    break
                corr = np.sum(np.real(block) * self.rx_spreaders[i].sequence)
                recovered_bits.append(1 if corr > 0 else 0)
            all_bits.extend(recovered_bits)

        byte_data = bytearray()
        for i in range(0, len(all_bits), 8):
            if i + 8 <= len(all_bits):
                byte = 0
                for b in range(8):
                    if all_bits[i + b]:
                        byte |= 1 << b
                byte_data.append(byte)

        try:
            decoded_data = self.rs.decode(byte_data)[0]
        except reedsolo.ReedSolomonError:
            return None

        try:
            img = Image.open(io.BytesIO(decoded_data))
            img.verify()
            return decoded_data
        except:
            return None
        