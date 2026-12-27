"""H.264 export through FFmpeg."""
import subprocess
from pathlib import Path

import imageio_ffmpeg


class Mp4:
    def __init__(self, path, width, height, fps, crf=18):
        # Only use the executable from the hash-verified package, never PATH
        # or an environment-variable override.
        bundled = Path(imageio_ffmpeg.__file__).resolve().parent / "binaries"
        candidates = [p for p in bundled.glob("ffmpeg-*") if p.is_file()]
        if len(candidates) != 1:
            raise RuntimeError("Expected exactly one bundled FFmpeg executable")
        self.process = subprocess.Popen([
            str(candidates[0]), "-y", "-v", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{width}x{height}", "-r", str(fps), "-i", "-",
            "-vf", "scale=out_color_matrix=bt709:out_range=tv,"
            "setparams=color_primaries=bt709:color_trc=bt709",
            "-c:v", "libx264", "-threads", "4", "-preset", "slow", "-crf", str(crf),
            "-pix_fmt", "yuv420p", "-profile:v", "high",
            "-colorspace", "bt709", "-color_primaries", "bt709",
            "-color_trc", "bt709", "-movflags", "+faststart", str(path),
        ], stdin=subprocess.PIPE)

    def write(self, rgb):
        self.process.stdin.write(rgb)

    def close(self):
        self.process.stdin.close()
        if self.process.wait():
            raise RuntimeError("ffmpeg failed")
