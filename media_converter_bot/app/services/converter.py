import asyncio
import logging
import os
import uuid
from pathlib import Path
from config import DOWNLOADS_DIR, OUTPUTS_DIR

logger = logging.getLogger(__name__)


class MediaConverter:
    @staticmethod
    def _generate_output_path(extension: str) -> Path:
        filename = f"{uuid.uuid4().hex}.{extension}"
        return OUTPUTS_DIR / filename

    @staticmethod
    async def _run_ffmpeg(cmd: list[str]) -> tuple[bool, str]:
        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            _, stderr = await asyncio.wait_for(process.communicate(), timeout=300)
            if process.returncode == 0:
                return True, ""
            error_msg = stderr.decode("utf-8", errors="replace")[-500:]
            logger.error(f"FFmpeg error: {error_msg}")
            return False, error_msg
        except asyncio.TimeoutError:
            logger.error("FFmpeg timeout")
            return False, "Conversion timed out (5 min limit)"
        except Exception as e:
            logger.error(f"FFmpeg exception: {e}")
            return False, str(e)

    # ─── Video conversion ────────────────────────────────────
    async def convert_video(self, input_path: str, target_format: str) -> tuple[bool, str]:
        output_path = self._generate_output_path(target_format)
        cmd = [
            "ffmpeg", "-y", "-i", input_path,
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-c:a", "aac", "-b:a", "128k",
            str(output_path),
        ]
        if target_format == "avi":
            cmd = [
                "ffmpeg", "-y", "-i", input_path,
                "-c:v", "mpeg4", "-q:v", "5",
                "-c:a", "mp3", "-b:a", "128k",
                str(output_path),
            ]
        elif target_format == "mkv":
            cmd = [
                "ffmpeg", "-y", "-i", input_path,
                "-c:v", "libx264", "-preset", "fast", "-crf", "23",
                "-c:a", "aac", "-b:a", "128k",
                str(output_path),
            ]
        elif target_format == "mov":
            cmd = [
                "ffmpeg", "-y", "-i", input_path,
                "-c:v", "libx264", "-preset", "fast", "-crf", "23",
                "-c:a", "aac", "-b:a", "128k",
                "-movflags", "+faststart",
                str(output_path),
            ]

        success, error = await self._run_ffmpeg(cmd)
        return (True, str(output_path)) if success else (False, error)

    # ─── Audio conversion ────────────────────────────────────
    async def convert_audio(self, input_path: str, target_format: str) -> tuple[bool, str]:
        output_path = self._generate_output_path(target_format)
        codec_map = {
            "mp3": ["-c:a", "libmp3lame", "-b:a", "192k"],
            "wav": ["-c:a", "pcm_s16le"],
            "aac": ["-c:a", "aac", "-b:a", "192k"],
            "ogg": ["-c:a", "libvorbis", "-q:a", "5"],
        }
        codec_args = codec_map.get(target_format, ["-c:a", "copy"])
        cmd = ["ffmpeg", "-y", "-i", input_path] + codec_args + [str(output_path)]

        success, error = await self._run_ffmpeg(cmd)
        return (True, str(output_path)) if success else (False, error)

    # ─── Image conversion ────────────────────────────────────
    async def convert_image(self, input_path: str, target_format: str) -> tuple[bool, str]:
        output_path = self._generate_output_path(target_format)
        cmd = ["ffmpeg", "-y", "-i", input_path, str(output_path)]

        success, error = await self._run_ffmpeg(cmd)
        return (True, str(output_path)) if success else (False, error)

    # ─── Extract audio from video ────────────────────────────
    async def extract_audio(self, input_path: str, audio_format: str = "mp3") -> tuple[bool, str]:
        output_path = self._generate_output_path(audio_format)
        codec_map = {
            "mp3": ["-c:a", "libmp3lame", "-b:a", "192k"],
            "wav": ["-c:a", "pcm_s16le"],
            "aac": ["-c:a", "aac", "-b:a", "192k"],
            "ogg": ["-c:a", "libvorbis", "-q:a", "5"],
        }
        codec_args = codec_map.get(audio_format, ["-c:a", "libmp3lame", "-b:a", "192k"])
        cmd = ["ffmpeg", "-y", "-i", input_path, "-vn"] + codec_args + [str(output_path)]

        success, error = await self._run_ffmpeg(cmd)
        return (True, str(output_path)) if success else (False, error)

    # ─── Compress video ──────────────────────────────────────
    async def compress_video(self, input_path: str) -> tuple[bool, str]:
        output_path = self._generate_output_path("mp4")
        cmd = [
            "ffmpeg", "-y", "-i", input_path,
            "-c:v", "libx264", "-preset", "slow", "-crf", "28",
            "-c:a", "aac", "-b:a", "96k",
            "-movflags", "+faststart",
            str(output_path),
        ]
        success, error = await self._run_ffmpeg(cmd)
        return (True, str(output_path)) if success else (False, error)

    # ─── Compress audio ──────────────────────────────────────
    async def compress_audio(self, input_path: str) -> tuple[bool, str]:
        output_path = self._generate_output_path("mp3")
        cmd = [
            "ffmpeg", "-y", "-i", input_path,
            "-c:a", "libmp3lame", "-b:a", "96k",
            str(output_path),
        ]
        success, error = await self._run_ffmpeg(cmd)
        return (True, str(output_path)) if success else (False, error)

    # ─── Compress image ──────────────────────────────────────
    async def compress_image(self, input_path: str) -> tuple[bool, str]:
        output_path = self._generate_output_path("jpg")
        cmd = [
            "ffmpeg", "-y", "-i", input_path,
            "-q:v", "10",
            str(output_path),
        ]
        success, error = await self._run_ffmpeg(cmd)
        return (True, str(output_path)) if success else (False, error)

    @staticmethod
    def cleanup(*paths: str):
        for path in paths:
            try:
                if path and os.path.exists(path):
                    os.remove(path)
            except OSError:
                pass
