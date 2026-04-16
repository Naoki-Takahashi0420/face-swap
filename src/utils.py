"""ユーティリティモジュール - ロガー設定、ファイル検証、共通関数"""

import logging
import time
from pathlib import Path
from functools import wraps

SUPPORTED_IMAGE_FORMATS = {".jpg", ".jpeg", ".png"}
SUPPORTED_AUDIO_FORMATS = {".wav", ".mp3"}


def setup_logger(name: str = "face_swap", level: int = logging.INFO) -> logging.Logger:
    """ロガーのセットアップ"""
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(level)
    handler = logging.StreamHandler()
    handler.setLevel(level)
    formatter = logging.Formatter(
        "[%(asctime)s] %(levelname)s - %(message)s",
        datefmt="%H:%M:%S",
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    return logger


def validate_file_format(path: Path, allowed_formats: set[str]) -> bool:
    """ファイル形式が許可されたものかチェック"""
    return path.suffix.lower() in allowed_formats


def ensure_directory(path: Path) -> Path:
    """ディレクトリの存在確認・作成"""
    path.mkdir(parents=True, exist_ok=True)
    return path


def format_duration(seconds: float) -> str:
    """処理時間を読みやすい形式にフォーマット"""
    if seconds < 60:
        return f"{seconds:.1f}秒"
    minutes = int(seconds // 60)
    secs = seconds % 60
    return f"{minutes}分{secs:.1f}秒"


def timer(func):
    """処理時間を計測するデコレータ"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        logger = setup_logger()
        start = time.time()
        result = func(*args, **kwargs)
        elapsed = time.time() - start
        logger.info(f"{func.__name__} 完了 ({format_duration(elapsed)})")
        return result
    return wrapper
