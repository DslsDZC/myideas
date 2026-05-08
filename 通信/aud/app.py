import base64
import io
import numpy as np
import wave
from flask import Flask, render_template, request, jsonify, send_file
from flask_sock import Sock
from PIL import Image

from modem import MultiBandChaosModem

app = Flask(__name__)
sock = Sock(app)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/compress", methods=["POST"])
def compress_image():
    file = request.files["image"]
    img = Image.open(file.stream)
    max_size = 1024
    if max(img.size) > max_size:
        ratio = max_size / max(img.size)
        new_size = (int(img.size[0] * ratio), int(img.size[1] * ratio))
        img = img.resize(new_size, Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    compressed = buf.getvalue()
    return jsonify({"data": base64.b64encode(compressed).decode()})


@app.route("/encode", methods=["POST"])
def encode_audio():
    data = request.json
    compressed_b64 = data["compressed"]
    password = data.get("password", "12345678")
    duration_sec = float(data.get("duration_sec", 10))
    spread_factor = int(data.get("spread_factor", 32))
    num_subbands = int(data.get("num_subbands", 4))
    symbol_rate = float(data.get("symbol_rate", 2000))
    rolloff = float(data.get("rolloff", 0.35))
    subband_start = float(data.get("subband_start", 500))
    subband_end = float(data.get("subband_end", 19000))

    if any(v <= 0 for v in [duration_sec, spread_factor, num_subbands, symbol_rate, rolloff, subband_start, subband_end]) or subband_start >= subband_end:
        return jsonify({"error": "参数必须为正数且子带起始频率小于结束频率"}), 400

    try:
        modem = MultiBandChaosModem(
            password=password,
            duration_sec=duration_sec,
            num_subbands=num_subbands,
            spread_factor=spread_factor,
            symbol_rate=symbol_rate,
            rolloff=rolloff,
            subband_start=subband_start,
            subband_end=subband_end
        )
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    compressed_bytes = base64.b64decode(compressed_b64)
    audio_bytes, sample_rate = modem.encode_image(compressed_bytes)

    wav_io = io.BytesIO()
    with wave.open(wav_io, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(audio_bytes)
    wav_io.seek(0)
    return send_file(
        wav_io,
        mimetype="audio/wav",
        as_attachment=True,
        download_name="image_transfer.wav",
    )


@app.route("/decode", methods=["POST"])
def decode_audio():
    file = request.files["audio"]
    password = request.form.get("password", "12345678")
    duration_sec = float(request.form.get("duration_sec", 10))
    spread_factor = int(request.form.get("spread_factor", 32))
    num_subbands = int(request.form.get("num_subbands", 4))
    symbol_rate = float(request.form.get("symbol_rate", 2000))
    rolloff = float(request.form.get("rolloff", 0.35))
    subband_start = float(request.form.get("subband_start", 500))
    subband_end = float(request.form.get("subband_end", 19000))

    if any(v <= 0 for v in [duration_sec, spread_factor, num_subbands, symbol_rate, rolloff, subband_start, subband_end]) or subband_start >= subband_end:
        return jsonify({"error": "参数必须为正数且子带起始频率小于结束频率"}), 400

    wav_bytes = file.read()
    try:
        with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
            if wf.getnchannels() != 1:
                return jsonify({"error": "Only mono WAV supported"}), 400
            sample_rate = wf.getframerate()
            nframes = wf.getnframes()
            audio_int16 = np.frombuffer(wf.readframes(nframes), dtype=np.int16)
    except Exception:
        return jsonify({"error": "Invalid WAV file"}), 400

    if sample_rate != 48000:
        ratio = 48000 / sample_rate
        new_length = int(len(audio_int16) * ratio)
        audio_float = audio_int16.astype(np.float32) / 32768.0
        indices = np.linspace(0, len(audio_float) - 1, new_length)
        audio_float_resampled = np.interp(
            indices, np.arange(len(audio_float)), audio_float
        )
        audio_float = audio_float_resampled
    else:
        audio_float = audio_int16.astype(np.float32) / 32768.0

    try:
        modem = MultiBandChaosModem(
            password=password,
            duration_sec=duration_sec,
            num_subbands=num_subbands,
            spread_factor=spread_factor,
            symbol_rate=symbol_rate,
            rolloff=rolloff,
            subband_start=subband_start,
            subband_end=subband_end
        )
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    img_bytes = modem.decode_audio(audio_float, 48000, password)
    if img_bytes is None:
        return jsonify({"error": "Decoding failed"}), 400
    return jsonify({"image": base64.b64encode(img_bytes).decode()})


@sock.route("/tx_stream")
def tx_stream(ws):
    data = ws.receive()
    import json
    try:
        info = json.loads(data)
        compressed_b64 = info["compressed"]
        password = info.get("password", "12345678")
        duration_sec = float(info.get("duration_sec", 10))
        spread_factor = int(info.get("spread_factor", 32))
        num_subbands = int(info.get("num_subbands", 4))
        symbol_rate = float(info.get("symbol_rate", 2000))
        rolloff = float(info.get("rolloff", 0.35))
        subband_start = float(info.get("subband_start", 500))
        subband_end = float(info.get("subband_end", 19000))
    except Exception:
        ws.close()
        return

    if any(v <= 0 for v in [duration_sec, spread_factor, num_subbands, symbol_rate, rolloff, subband_start, subband_end]) or subband_start >= subband_end:
        ws.send("invalid parameters")
        ws.close()
        return

    try:
        modem = MultiBandChaosModem(
            password=password,
            duration_sec=duration_sec,
            num_subbands=num_subbands,
            spread_factor=spread_factor,
            symbol_rate=symbol_rate,
            rolloff=rolloff,
            subband_start=subband_start,
            subband_end=subband_end
        )
    except ValueError as e:
        ws.send(str(e))
        ws.close()
        return

    compressed_bytes = base64.b64decode(compressed_b64)
    audio_bytes, sample_rate = modem.encode_image(compressed_bytes)
    chunk_size = 4096
    for i in range(0, len(audio_bytes), chunk_size):
        ws.send(audio_bytes[i:i+chunk_size])
    ws.close()


@sock.route("/rx_stream")
def rx_stream(ws):
    data = ws.receive()
    import json
    try:
        params = json.loads(data)
        password = params.get("password", "12345678")
        duration_sec = float(params.get("duration_sec", 10))
        spread_factor = int(params.get("spread_factor", 32))
        num_subbands = int(params.get("num_subbands", 4))
        symbol_rate = float(params.get("symbol_rate", 2000))
        rolloff = float(params.get("rolloff", 0.35))
        subband_start = float(params.get("subband_start", 500))
        subband_end = float(params.get("subband_end", 19000))
    except Exception:
        ws.send("error")
        ws.close()
        return

    if any(v <= 0 for v in [duration_sec, spread_factor, num_subbands, symbol_rate, rolloff, subband_start, subband_end]) or subband_start >= subband_end:
        ws.send("error")
        ws.close()
        return

    audio_chunks = []
    while True:
        try:
            chunk = ws.receive()
            if chunk == "END":
                break
            if isinstance(chunk, bytes):
                audio_chunks.append(chunk)
        except Exception:
            break

    if not audio_chunks:
        ws.send("error")
        ws.close()
        return

    full_audio = b"".join(audio_chunks)
    if len(full_audio) % 2 != 0:
        full_audio = full_audio[:-1]
    if len(full_audio) == 0:
        ws.send("error")
        ws.close()
        return

    audio_int16 = np.frombuffer(full_audio, dtype=np.int16)
    audio_float = audio_int16.astype(np.float32) / 32768.0

    try:
        modem = MultiBandChaosModem(
            password=password,
            duration_sec=duration_sec,
            num_subbands=num_subbands,
            spread_factor=spread_factor,
            symbol_rate=symbol_rate,
            rolloff=rolloff,
            subband_start=subband_start,
            subband_end=subband_end
        )
    except ValueError as e:
        ws.send("error")
        ws.close()
        return

    img_bytes = modem.decode_audio(audio_float, 48000, password)
    if img_bytes is None:
        ws.send("error")
    else:
        ws.send(base64.b64encode(img_bytes).decode())
    ws.close()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
    