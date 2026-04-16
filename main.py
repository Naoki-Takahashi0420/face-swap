"""Face Swap CLI - 画像+音声からリップシンク動画を生成"""

import argparse
import sys
import time

from src.config import PipelineConfig
from src.pipeline import Pipeline
from src.utils import setup_logger, format_duration

logger = setup_logger()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="人物画像と音声からリップシンク動画を生成します",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用例:
  python main.py --image ./input/face.png --audio ./input/voice.wav
  python main.py --image ./input/face.png --audio ./input/voice.wav --output ./output/result.mp4
        """,
    )
    parser.add_argument(
        "--image", required=True, help="入力画像パス (jpg/png)"
    )
    parser.add_argument(
        "--audio", required=True, help="入力音声パス (wav/mp3)"
    )
    parser.add_argument(
        "--output", default=None, help="出力動画パス (デフォルト: output/result_YYYYMMDD_HHMMSS.mp4)"
    )
    return parser.parse_args()


def main():
    args = parse_args()

    logger.info("=" * 50)
    logger.info("Face Swap - リップシンク動画生成")
    logger.info("=" * 50)

    config = PipelineConfig(
        image_path=args.image,
        audio_path=args.audio,
        output_path=args.output,
    )

    logger.info(f"入力画像: {config.image_path}")
    logger.info(f"入力音声: {config.audio_path}")
    logger.info(f"出力先:   {config.output_path}")
    logger.info(f"デバイス: {config.device}")

    start_time = time.time()

    pipeline = Pipeline()
    result = pipeline.run(config)

    elapsed = time.time() - start_time

    if result.success:
        logger.info("=" * 50)
        logger.info(f"完了! 出力: {result.output_path}")
        logger.info(f"処理時間: {format_duration(elapsed)}")
        logger.info("=" * 50)
    else:
        logger.error(f"失敗: {result.message}")
        sys.exit(1)


if __name__ == "__main__":
    main()
