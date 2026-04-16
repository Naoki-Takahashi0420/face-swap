"""設定管理モジュール - パイプライン設定、デバイス検出、モデル管理"""

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

from .utils import setup_logger

logger = setup_logger()

PROJECT_ROOT = Path(__file__).parent.parent
DEFAULT_MODEL_DIR = PROJECT_ROOT / "models"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "output"


@dataclass
class PipelineConfig:
    """パイプライン実行の設定"""
    image_path: Path
    audio_path: Path
    output_path: Optional[Path] = None
    model_dir: Path = field(default_factory=lambda: DEFAULT_MODEL_DIR)
    device: str = ""
    fps: int = 25

    def __post_init__(self):
        self.image_path = Path(self.image_path)
        self.audio_path = Path(self.audio_path)
        if self.output_path:
            self.output_path = Path(self.output_path)
        else:
            self.output_path = get_default_output_path()
        self.model_dir = Path(self.model_dir)
        if not self.device:
            self.device = detect_device()


def detect_device() -> str:
    """利用可能なデバイスを検出（SadTalkerはcudaとcpuのみ対応）"""
    try:
        import torch
        if torch.cuda.is_available():
            device = "cuda"
        else:
            # SadTalkerはMPS未対応のためcpuにフォールバック
            device = "cpu"
    except ImportError:
        device = "cpu"

    logger.info(f"デバイス: {device}")
    return device


def get_default_output_path() -> Path:
    """タイムスタンプ付きデフォルト出力パスを生成"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return DEFAULT_OUTPUT_DIR / f"result_{timestamp}.mp4"


def get_sadtalker_checkpoint_dir() -> Path:
    """SadTalkerチェックポイントディレクトリのパス"""
    return DEFAULT_MODEL_DIR / "SadTalker"


def validate_model_files() -> bool:
    """モデルファイルの存在確認"""
    checkpoint_dir = get_sadtalker_checkpoint_dir()
    if not checkpoint_dir.exists():
        logger.error(
            f"モデルが見つかりません: {checkpoint_dir}\n"
            "README.md のモデルダウンロード手順を参照してください。"
        )
        return False
    return True
