"""リップシンクパイプライン - SadTalkerをサブプロセスで呼び出す"""

import glob
import os
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .config import PipelineConfig
from .exceptions import (
    FaceNotDetectedError,
    AudioLoadError,
    ModelNotFoundError,
    UnsupportedFormatError,
    FFmpegError,
)
from .utils import (
    setup_logger,
    validate_file_format,
    ensure_directory,
    SUPPORTED_IMAGE_FORMATS,
    SUPPORTED_AUDIO_FORMATS,
)

logger = setup_logger()

PROJECT_ROOT = Path(__file__).parent.parent
VENDOR_SADTALKER_DIR = PROJECT_ROOT / "vendor" / "SadTalker"
VENV_PYTHON = PROJECT_ROOT / "venv" / "bin" / "python"


@dataclass
class PipelineResult:
    """パイプライン実行結果"""
    success: bool
    output_path: Optional[Path]
    duration_seconds: float
    message: str


class Pipeline:
    """リップシンク動画生成パイプライン"""

    def run(self, config: PipelineConfig) -> PipelineResult:
        start_time = time.time()

        try:
            self._validate_inputs(config)
            self._check_ffmpeg()
            self._check_models()

            logger.info("リップシンク生成を開始します...")
            output_path = self._generate(config)

            elapsed = time.time() - start_time
            return PipelineResult(
                success=True,
                output_path=Path(output_path),
                duration_seconds=elapsed,
                message="動画生成が完了しました",
            )

        except (FaceNotDetectedError, AudioLoadError, ModelNotFoundError,
                UnsupportedFormatError, FFmpegError) as e:
            elapsed = time.time() - start_time
            logger.error(str(e))
            return PipelineResult(
                success=False,
                output_path=None,
                duration_seconds=elapsed,
                message=str(e),
            )
        except Exception as e:
            elapsed = time.time() - start_time
            logger.exception("予期しないエラーが発生しました")
            return PipelineResult(
                success=False,
                output_path=None,
                duration_seconds=elapsed,
                message=f"予期しないエラー: {e}",
            )

    def _validate_inputs(self, config: PipelineConfig) -> None:
        """入力ファイルのバリデーション"""
        if not config.image_path.exists():
            raise FileNotFoundError(f"画像ファイルが見つかりません: {config.image_path}")
        if not validate_file_format(config.image_path, SUPPORTED_IMAGE_FORMATS):
            raise UnsupportedFormatError(
                str(config.image_path),
                sorted(SUPPORTED_IMAGE_FORMATS),
            )

        if not config.audio_path.exists():
            raise FileNotFoundError(f"音声ファイルが見つかりません: {config.audio_path}")
        if not validate_file_format(config.audio_path, SUPPORTED_AUDIO_FORMATS):
            raise UnsupportedFormatError(
                str(config.audio_path),
                sorted(SUPPORTED_AUDIO_FORMATS),
            )

        ensure_directory(config.output_path.parent)
        logger.info("入力バリデーション OK")

    def _check_ffmpeg(self) -> None:
        """ffmpegの存在確認"""
        if shutil.which("ffmpeg") is None:
            raise FFmpegError("ffmpegがインストールされていません")
        logger.info("ffmpeg OK")

    def _check_models(self) -> None:
        """モデルファイルの存在確認"""
        checkpoint_dir = VENDOR_SADTALKER_DIR / "checkpoints"
        if not checkpoint_dir.exists():
            raise ModelNotFoundError(str(checkpoint_dir))

        safetensors = list(checkpoint_dir.glob("*.safetensors"))
        if not safetensors:
            raise ModelNotFoundError(
                f"{checkpoint_dir} に .safetensors ファイルがありません"
            )
        logger.info("モデルファイル OK")

    def _generate(self, config: PipelineConfig) -> str:
        """SadTalkerをサブプロセスで呼び出してリップシンク動画を生成"""

        with tempfile.TemporaryDirectory() as tmpdir:
            result_dir = Path(tmpdir) / "results"
            result_dir.mkdir()

            # SadTalkerの inference.py をサブプロセスで実行
            # srcモジュール名の衝突を回避するため
            python_exe = str(VENV_PYTHON) if VENV_PYTHON.exists() else sys.executable

            cmd = [
                python_exe,
                str(VENDOR_SADTALKER_DIR / "inference.py"),
                "--source_image", str(config.image_path.resolve()),
                "--driven_audio", str(config.audio_path.resolve()),
                "--checkpoint_dir", str(VENDOR_SADTALKER_DIR / "checkpoints"),
                "--result_dir", str(result_dir),
                "--size", "256",
                "--still",
                "--preprocess", "crop",
                "--batch_size", "1",
            ]

            if config.device == "cpu":
                cmd.append("--cpu")

            logger.info("SadTalker 推論開始（数分かかります）...")

            proc = subprocess.run(
                cmd,
                cwd=str(VENDOR_SADTALKER_DIR),
                capture_output=True,
                text=True,
            )

            # stdout/stderrをログに出力
            if proc.stdout:
                for line in proc.stdout.strip().split("\n"):
                    if line.strip():
                        logger.info(f"[SadTalker] {line}")
            if proc.stderr:
                for line in proc.stderr.strip().split("\n"):
                    if line.strip():
                        logger.warning(f"[SadTalker] {line}")

            if proc.returncode != 0:
                error_msg = proc.stderr or proc.stdout or "不明なエラー"
                if "Can't get the coeffs" in error_msg or "No face" in error_msg:
                    raise FaceNotDetectedError(str(config.image_path))
                raise RuntimeError(f"SadTalker推論失敗 (code={proc.returncode}): {error_msg[-500:]}")

            # 生成された動画を探す
            result_videos = glob.glob(str(result_dir / "*.mp4"))
            if not result_videos:
                # SadTalker は result_dir 直下にタイムスタンプ付き.mp4を生成する
                result_videos = glob.glob(str(result_dir / "**" / "*.mp4"), recursive=True)

            if not result_videos:
                raise FaceNotDetectedError(str(config.image_path))

            result_video = result_videos[0]

            # 出力先にコピー
            ensure_directory(config.output_path.parent)
            shutil.copy2(result_video, config.output_path)

            logger.info(f"出力: {config.output_path}")
            return str(config.output_path)
