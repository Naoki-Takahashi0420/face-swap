"""Face Swap Web UI - Gradioベースのリップシンク動画生成インターフェース"""

import shutil
import tempfile
from pathlib import Path

import gradio as gr

from src.config import PipelineConfig
from src.pipeline import Pipeline
from src.utils import setup_logger, format_duration

logger = setup_logger()
pipeline = Pipeline()


def generate_video(image_path: str, audio_path: str) -> str:
    """画像と音声からリップシンク動画を生成"""
    if not image_path:
        raise gr.Error("画像ファイルをアップロードしてください")
    if not audio_path:
        raise gr.Error("音声ファイルをアップロードしてください")

    # 一時出力ファイル（Gradioが管理するtmpdirに作成）
    output_path = Path(tempfile.mktemp(suffix=".mp4"))

    config = PipelineConfig(
        image_path=Path(image_path),
        audio_path=Path(audio_path),
        output_path=output_path,
    )

    logger.info(f"Web UI: 生成開始 image={image_path} audio={audio_path}")

    result = pipeline.run(config)

    if not result.success:
        raise gr.Error(f"生成失敗: {result.message}")

    logger.info(f"Web UI: 生成完了 ({format_duration(result.duration_seconds)})")

    # 永続出力もコピー
    permanent_output = Path("output") / output_path.name
    permanent_output.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(output_path, permanent_output)

    return str(output_path)


with gr.Blocks(title="Face Swap - リップシンク動画生成", theme=gr.themes.Soft()) as app:
    gr.Markdown("# Face Swap - リップシンク動画生成")
    gr.Markdown("人物画像と音声ファイルをアップロードすると、その人物が喋っているような動画を生成します。")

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
            generate_btn = gr.Button("生成する", variant="primary", size="lg")
            gr.Markdown(
                "> CPU推論のため、生成には数十分かかります。"
            )

        with gr.Column():
            video_output = gr.Video(label="生成結果")

    generate_btn.click(
        fn=generate_video,
        inputs=[image_input, audio_input],
        outputs=video_output,
    )

    gr.Markdown("---")
    gr.Markdown("Powered by [SadTalker](https://github.com/OpenTalker/SadTalker)")


if __name__ == "__main__":
    app.launch(server_name="0.0.0.0", server_port=7860)
