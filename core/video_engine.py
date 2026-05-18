import subprocess
import json
import os
from PySide6.QtCore import QObject, Signal, QRunnable, QThreadPool
import tempfile

class VideoEngine:
    @staticmethod
    def get_metadata(file_path):
        """Video metadata (duration, size, resolution, etc.)"""
        try:
            cmd = [
                'ffprobe', '-v', 'quiet', '-print_format', 'json', 
                '-show_format', '-show_streams', file_path
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW)
            data = json.loads(result.stdout)
            
            format_data = data.get('format', {})
            duration = float(format_data.get('duration', 0))
            size = int(format_data.get('size', 0))
            creation_time = os.path.getctime(file_path)
            
            video_stream = next((s for s in data.get('streams', []) if s['codec_type'] == 'video'), {})
            width = video_stream.get('width', 0)
            height = video_stream.get('height', 0)
            
            return {
                'duration': duration,
                'size': size,
                'width': width,
                'height': height,
                'creation_time': creation_time
            }
        except Exception as e:
            print(f"Metadata error: {e}")
            return None

    @staticmethod
    def extract_thumbnail(video_path, time_sec, output_path, width=320):
        """Hızlı bir şekilde tek bir kare çıkartır."""
        cmd = [
            'ffmpeg', '-y', '-ss', str(time_sec),
            '-i', video_path,
            '-vframes', '1',
            '-vf', f'scale={width}:-1',
            '-q:v', '5', # Orta kalite yeterli
            output_path
        ]
        subprocess.run(cmd, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        return output_path if os.path.exists(output_path) else None

    @staticmethod
    def lossless_cut(input_path, output_path, start_time, end_time):
        duration = end_time - start_time
        if duration <= 0: return None
        cmd = [
            'ffmpeg', '-y', '-ss', str(start_time),
            '-i', input_path, '-t', str(duration),
            '-c', 'copy', '-avoid_negative_ts', 'make_non_negative',
            output_path
        ]
        return subprocess.run(cmd, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)

    @staticmethod
    def smart_export(input_path, output_path, start_time, end_time, target_size_mb, target_resolution=None):
        duration = end_time - start_time
        if duration <= 0: return None
        
        target_bits = target_size_mb * 1024 * 1024 * 8 * 0.95
        target_bitrate = int(target_bits / duration)
        video_bitrate = max(150000, target_bitrate - 128000)

        cmd = [
            'ffmpeg', '-y', '-ss', str(start_time),
            '-i', input_path, '-t', str(duration),
            '-b:v', f"{video_bitrate}", '-maxrate', f"{int(video_bitrate * 1.2)}",
            '-bufsize', f"{video_bitrate}",
            '-c:v', 'libx264', '-preset', 'medium',
            '-c:a', 'aac', '-b:a', '128k', '-pix_fmt', 'yuv420p',
        ]
        if target_resolution:
            cmd.extend(['-vf', f'scale=-2:{target_resolution}'])
        cmd.append(output_path)
        return subprocess.run(cmd, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)


# --- Asenkron İşlemler İçin ---

class ThumbnailSignals(QObject):
    finished = Signal(str, str, float) # video_path, thumb_path, time_sec

class ThumbnailTask(QRunnable):
    def __init__(self, video_path, time_sec, cache_dir, width=160):
        super().__init__()
        self.video_path = video_path
        self.time_sec = time_sec
        self.cache_dir = cache_dir
        self.width = width
        self.signals = ThumbnailSignals()

    def run(self):
        video_hash = abs(hash(self.video_path))
        thumb_name = f"thumb_{video_hash}_{int(self.time_sec)}.jpg"
        thumb_path = os.path.join(self.cache_dir, thumb_name)
        
        if not os.path.exists(thumb_path):
            VideoEngine.extract_thumbnail(self.video_path, self.time_sec, thumb_path, self.width)
        
        if os.path.exists(thumb_path):
            self.signals.finished.emit(self.video_path, thumb_path, self.time_sec)
