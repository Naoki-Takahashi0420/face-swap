# Design Document

## Overview
本システムは、1枚の人物画像と音声ファイルからリップシンク動画を生成するCLIツールである。OSSのSadTalkerをコアエンジンとして採用し、顔検出→3D顔モデリング→音声駆動アニメーション→動画合成のパイプラインをPythonで実装する。macOS上でCPU/GPU両対応のローカル完結型アーキテクチャとする。

### OSS選定結果

| 項目 | Wav2Lip | SadTalker | MuseTalk | Hallo |
|------|---------|-----------|----------|-------|
| 導入しやすさ | △ 古い依存関係 | ◎ 整備済み | △ 新しいが情報少 | × 複雑 |
| 精度 | ○ 口元のみ | ◎ 頭部全体 | ◎ 高品質 | ◎ 最高品質 |
| 保守性 | △ メンテ停滞 | ◎ 活発 | ○ 発展中 | △ 実験的 |
| 実行速度(CPU) | ○ 軽量 | ○ 実用的 | △ 重い | × GPU必須 |
| ライセンス | △ 研究用 | ◎ MIT系 | ○ Apache 2.0 | △ 制限あり |
| macOS対応 | △ 課題あり | ◎ 良好 | △ Linux向け | × Linux/CUDA |

**選定: SadTalker**
- 導入・保守・ライセンス・macOS対応のバランスが最良
- CPU推論に対応しMVPに最適
- 口元だけでなく頭部の自然な動きも生成可能
- pip installで依存解決が比較的容易

## Architecture

### High-Level Architecture
```mermaid
graph TD
    A[CLI Entry Point<br/>main.py] --> B[Argument Parser]
    B --> C[Config Manager<br/>src/config.py]
    C --> D[Pipeline Orchestrator<br/>src/pipeline.py]
    D --> E[Input Validator]
    D --> F[Face Detector]
    D --> G[LipSync Engine<br/>SadTalker]
    D --> H[Video Composer]
    E --> |validated inputs| F
    F --> |face data| G
    G --> |animated frames| H
    H --> I[MP4 Output]
    J[Utils<br/>src/utils.py] --> D
    K[Models<br/>models/] --> F
    K --> G
```

### System Components

| コンポーネント | ファイル | 責務 |
|--------------|---------|------|
| CLI Entry Point | `main.py` | 引数解析、パイプライン起動 |
| Config Manager | `src/config.py` | 設定値管理、パス解決、デバイス検出 |
| Pipeline Orchestrator | `src/pipeline.py` | 処理フロー全体の制御 |
| Utils | `src/utils.py` | 共通ユーティリティ（ログ、ファイル操作） |
| Models | `models/` | 学習済みモデルの格納 |

## Components and Interfaces

### Core Interfaces

```python
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

@dataclass
class PipelineConfig:
    """パイプライン実行の設定"""
    image_path: Path          # 入力画像パス
    audio_path: Path          # 入力音声パス
    output_path: Path         # 出力動画パス
    model_dir: Path           # モデルディレクトリ
    device: str               # "cpu" or "cuda" or "mps"
    fps: int = 25             # 出力フレームレート

@dataclass  
class FaceDetectionResult:
    """顔検出結果"""
    bbox: tuple               # (x1, y1, x2, y2)
    landmarks: list           # 顔のランドマーク座標
    confidence: float         # 検出信頼度

@dataclass
class PipelineResult:
    """パイプライン実行結果"""
    success: bool             # 成功/失敗
    output_path: Optional[Path]  # 出力ファイルパス
    duration_seconds: float   # 処理時間
    message: str              # 結果メッセージ
```

### CLI Entry Point (`main.py`)
**Responsibilities:**
- コマンドライン引数の定義と解析
- PipelineConfigの生成
- Pipelineの起動と結果表示

**Key Methods:**
- `parse_args() -> argparse.Namespace`: 引数解析
- `main()`: エントリポイント

### Config Manager (`src/config.py`)
**Responsibilities:**
- デフォルト設定値の管理
- デバイス（CPU/GPU/MPS）の自動検出
- パスの解決とバリデーション
- モデルファイルの存在確認

**Key Methods:**
- `detect_device() -> str`: 利用可能なデバイスを検出
- `get_model_paths() -> dict[str, Path]`: モデルファイルパスの取得
- `validate_model_files() -> bool`: モデルファイルの存在確認
- `get_default_output_path() -> Path`: タイムスタンプ付きデフォルト出力パス生成

### Pipeline Orchestrator (`src/pipeline.py`)
**Responsibilities:**
- 入力バリデーション
- 処理フロー全体の制御（顔検出→リップシンク→動画出力）
- 各ステップの進捗ログ出力
- エラーハンドリングと結果返却

**Key Methods:**
- `run(config: PipelineConfig) -> PipelineResult`: パイプライン全体の実行
- `_validate_inputs(config: PipelineConfig) -> None`: 入力ファイルのバリデーション
- `_detect_face(image_path: Path) -> FaceDetectionResult`: 顔検出
- `_generate_lipsync(config: PipelineConfig, face: FaceDetectionResult) -> Path`: リップシンク動画生成
- `_compose_video(frames_path: Path, audio_path: Path, output_path: Path) -> Path`: 最終動画合成

### Utils (`src/utils.py`)
**Responsibilities:**
- ロガー設定
- ファイル形式チェック
- ディレクトリ作成
- 処理時間計測

**Key Methods:**
- `setup_logger(name: str) -> logging.Logger`: ロガーのセットアップ
- `validate_file_format(path: Path, allowed_formats: list[str]) -> bool`: ファイル形式検証
- `ensure_directory(path: Path) -> Path`: ディレクトリの存在確認・作成
- `format_duration(seconds: float) -> str`: 処理時間のフォーマット

## Data Models

### File Storage Structure
```
project-root/
├── README.md                  # ドキュメント
├── requirements.txt           # Python依存パッケージ
├── main.py                    # CLIエントリポイント
├── src/
│   ├── __init__.py
│   ├── config.py              # 設定管理
│   ├── pipeline.py            # パイプラインオーケストレータ
│   └── utils.py               # ユーティリティ
├── input/                     # サンプル入力
│   └── .gitkeep
├── output/                    # 生成動画出力先
│   └── .gitkeep
├── models/                    # 学習済みモデル格納
│   └── README.md              # モデルダウンロード手順
├── requirements.md            # 要件定義書
├── design.md                  # 技術設計書
└── task.md                    # 実装計画
```

### Model Files
SadTalkerの動作に必要なモデルファイル:
- `models/SadTalker/` - SadTalkerの事前学習済みチェックポイント群
  - 顔3Dモデル係数推定モデル
  - 音声→表情パラメータ変換モデル
  - 顔レンダリングモデル

モデルは初回実行時にダウンロードスクリプトで取得するか、手動ダウンロードの手順をREADMEに記載する。

## SadTalker Integration

### インストール方式
SadTalkerをgit submoduleまたはpip installで導入する。
MVPでは `pip install sadtalker` が利用可能であればそれを使い、不可能な場合はリポジトリをクローンしてPATHに追加する。

### 実行フロー
1. **入力前処理**: 画像のリサイズ（必要に応じて）、音声のwav変換（mp3入力時）
2. **SadTalker推論**: `--driven_audio` と `--source_image` を渡してリップシンク動画生成
3. **出力後処理**: ffmpegで最終的なmp4エンコード（品質・コーデック調整）

### デバイス対応
```python
import torch

def detect_device() -> str:
    if torch.cuda.is_available():
        return "cuda"
    elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        return "mps"
    else:
        return "cpu"
```

## Error Handling

| エラー種別 | 発生条件 | 対処 |
|-----------|---------|------|
| FileNotFoundError | 入力ファイルが存在しない | ファイルパスを確認するようメッセージ表示 |
| UnsupportedFormatError | 非対応形式のファイル | 対応形式を案内 |
| FaceNotDetectedError | 顔が検出できない | 画像に顔が含まれているか確認を促す |
| AudioLoadError | 音声ファイル読み込み失敗 | ファイルの破損を確認するよう案内 |
| ModelNotFoundError | モデルファイル未配置 | ダウンロード手順を案内 |
| DeviceError | GPU/MPS利用不可 | CPUにフォールバック |
| FFmpegError | ffmpeg未インストール | インストール方法を案内 |

エラーはすべてカスタム例外クラスとして定義し、パイプライン内で適切にキャッチしてユーザーフレンドリーなメッセージを出力する。

## Testing Strategy

### 単体テスト
- `src/config.py`: デバイス検出、パス解決、バリデーション
- `src/utils.py`: ファイル形式チェック、ディレクトリ作成
- `src/pipeline.py`: 各処理ステップの入出力

### 結合テスト
- サンプル画像+音声でパイプライン全体を通しで実行
- CPU環境での動作確認
- 各エラーパターン（顔なし画像、不正音声等）での動作確認

### 手動テスト
- 異なるサイズ・解像度の画像での動作確認
- 異なる長さ・形式の音声での動作確認
- 出力動画の品質目視確認

## External Dependencies

### Python パッケージ
- `torch` / `torchaudio`: 推論エンジン
- `opencv-python`: 画像処理・顔検出
- `numpy`: 数値計算
- `scipy`: 信号処理
- `librosa` or `soundfile`: 音声読み込み
- `sadtalker` 関連パッケージ（またはソースから利用）

### システム依存
- `ffmpeg`: 動画エンコード（brew install ffmpeg）
- Python 3.9+
