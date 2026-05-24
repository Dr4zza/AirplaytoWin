import soundcard as sc
import numpy as np
import sys
import queue
import threading
import subprocess
from flask import Flask, Response

app = Flask(__name__)

active_clients = []

ffmpeg_process = None

def start_background_encoder():
    global ffmpeg_process
    
    ffmpeg_cmd = [
        'ffmpeg',
        '-y',
        '-f', 'f32le',
        '-ar', '48000',
        '-ac', '2',
        '-i', 'pipe:0',
        '-f', 'mp3',
        '-b:a', '128k',
        '-write_xing', '0',
        '-af', 'aresample=async=1',
        '-flush_packets', '1',
        'pipe:1'
    ]

    ffmpeg_process = subprocess.Popen(
        ffmpeg_cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL
    )

    def broadcast_mp3():
        while True:
            mp3_bytes = ffmpeg_process.stdout.read(4096)
            if not mp3_bytes:
                break
            
            for client_queue in active_clients:
                if client_queue.full():
                    try:
                        client_queue.get_nowait()
                    except queue.Empty:
                        pass
                client_queue.put(mp3_bytes)

    threading.Thread(target=broadcast_mp3, daemon=True).start()

def process_live_audio(chunk_size=8192, sample_rate=48000):
    speaker = sc.default_speaker()
    print(f"Listening to: {speaker.name}")

    try:
        loopback = sc.get_microphone(id=speaker.id, include_loopback=True)
    except IndexError:
        print("Error: Could not find a loopback device.")
        return

    print("Starting live audio capture... (Press Ctrl+C to stop)")

    try:
        with loopback.recorder(samplerate=sample_rate, channels=2) as mic:
            while True:
                data = mic.record(numframes=chunk_size)
                raw_bytes = data.flatten().astype(np.float32).tobytes()
                
                if ffmpeg_process:
                    try:
                        ffmpeg_process.stdin.write(raw_bytes)
                    except (BrokenPipeError, OSError):
                        pass
                
    except KeyboardInterrupt:
        print("\n\nStream stopped by user.")
        if ffmpeg_process:
            ffmpeg_process.kill()
        sys.exit(0)
    return url

def stream_to_client():
    my_queue = queue.Queue(maxsize=100)
    active_clients.append(my_queue)
    
    try:
        while True:
            yield my_queue.get()
    finally:
        if my_queue in active_clients:
            active_clients.remove(my_queue)


@app.route('/stream.mp3')
def stream_mp3():
    return Response(
        stream_to_client(), 
        mimetype="audio/mpeg",
        headers={
            "Content-Disposition": "inline; filename=stream.mp3",
            "Cache-Control": "no-cache, no-store, must-revalidate"
        }
    )

if __name__ == "__main__":
    start_background_encoder()
    capture_thread = threading.Thread(target=process_live_audio, daemon=True)
    capture_thread.start()

    print("\nWeb server starting. Go to http://127.0.0.1:5000/stream.mp3 in your browser.")
    app.run(host='0.0.0.0', port=5000, threaded=True)
