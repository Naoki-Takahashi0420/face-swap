"""MuseTalk Web UI - GPU対応リップシンク動画生成"""

import shutil
import tempfile
from pathlib import Path

import gradio as gr

from src.pipeline_musetalk import MuseTalkConfig, MuseTalkPipeline
from src.utils import setup_logger, format_duration, ensure_directory

logger = setup_logger()
pipeline = MuseTalkPipeline()


def generate_video(
    image_path: str,
    audio_path: str,
    bbox_shift: int,
    progress=gr.Progress(track_tqdm=True),
) -> str:
    """画像と音声からリップシンク動画を生成"""
    if not image_path:
        raise gr.Error("画像ファイルをアップロードしてください")
    if not audio_path:
        raise gr.Error("音声ファイルをアップロードしてください")

    output_dir = Path("output")
    ensure_directory(output_dir)
    output_path = output_dir / f"result_{int(__import__('time').time())}.mp4"

    config = MuseTalkConfig(
        image_path=Path(image_path),
        audio_path=Path(audio_path),
        output_path=output_path,
        bbox_shift=bbox_shift,
    )

    result = pipeline.run(config)

    if not result.success:
        raise gr.Error(f"生成失敗: {result.message}")

    logger.info(f"生成完了 ({format_duration(result.duration_seconds)})")
    return str(result.output_path)


with gr.Blocks(title="Face Swap - MuseTalk", theme=gr.themes.Soft()) as app:
    gr.Markdown("# Face Swap - リップシンク動画生成")
    gr.Markdown(
        "人物画像と音声ファイルをアップロードすると、その人物が喋っているような動画を生成します。\n\n"
        "**MuseTalk v1.5** エンジン搭載 / GPU推論 / 長時間動画対応"
    )

    with gr.Row():
        with gr.Column():
            image_input = gr.Image(
                label="人物画像 (jpg/png)",
                type="filepath",
                sources=["upload"],
            )
            audio_input = gr.Audio(
                label="音声ファイル (wav/mp3)",
                type="filepath",
                sources=["upload"],
            )
            bbox_shift = gr.Slider(
                label="顔位置の調整 (bbox_shift)",
                minimum=-20,
                maximum=20,
                value=0,
                step=1,
                info="口の開き具合を調整。デフォルト0でOK",
            )
            generate_btn = gr.Button("生成する", variant="primary", size="lg")

        with gr.Column():
            video_output = gr.Video(label="生成結果")

    generate_btn.click(
        fn=generate_video,
        inputs=[image_input, audio_input, bbox_shift],
        outputs=video_output,
    )

    gr.Markdown("---")
    gr.Markdown("Powered by [MuseTalk](https://github.com/TMElyralab/MuseTalk) v1.5")


if __name__ == "__main__":
    app.launch(server_name="0.0.0.0", server_port=7860)
