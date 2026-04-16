"""MuseTalkベースのリップシンクパイプライン（GPU専用）"""

import os
import sys
import glob
import copy
import shutil
import pickle
import re
import time
from pathlib import Path
from dataclasses import dataclass
from typing import Optional

import numpy as np
import cv2
import torch
import imageio
from tqdm import tqdm

# MuseTalkをインポートパスに追加
VENDOR_MUSETALK_DIR = Path(__file__).parent.parent / "vendor" / "MuseTalk"
if str(VENDOR_MUSETALK_DIR) not in sys.path:
    sys.path.insert(0, str(VENDOR_MUSETALK_DIR))

from musetalk.utils.utils import load_all_model, datagen, get_file_type, get_video_fps
from musetalk.utils.preprocessing import get_landmark_and_bbox, read_imgs, coord_placeholder
from musetalk.utils.blending import get_image
from musetalk.utils.face_parsing import FaceParsing
from musetalk.utils.audio_processor import AudioProcessor
from transformers import WhisperModel

from .utils import setup_logger, format_duration, ensure_directory

logger = setup_logger()

MODELS_DIR = VENDOR_MUSETALK_DIR / "models"


@dataclass
class MuseTalkConfig:
    """MuseTalk推論の設定"""
    image_path: Path
    audio_path: Path
    output_path: Path
    batch_size: int = 8
    bbox_shift: int = 0
    extra_margin: int = 10
    fps: int = 25
    use_float16: bool = True


@dataclass
class PipelineResult:
    success: bool
    output_path: Optional[Path]
    duration_seconds: float
    message: str


class MuseTalkEngine:
    """MuseTalk推論エンジン（モデルは一度だけロード）"""

    def __init__(self):
        self.loaded = False
        self.device = None
        self.vae = None
        self.unet = None
        self.pe = None
        self.timesteps = None
        self.audio_processor = None
        self.whisper = None
        self.weight_dtype = None

    def load_models(self):
        if self.loaded:
            logger.info("モデルは既にロード済み")
            return

        logger.info("MuseTalk モデルをロード中...")
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        logger.info(f"デバイス: {self.device}")

        models_dir = str(MODELS_DIR)

        self.vae, self.unet, self.pe = load_all_model(
            unet_model_path=os.path.join(models_dir, "musetalkV15", "unet.pth"),
            vae_type="sd-vae",
            unet_config=os.path.join(models_dir, "musetalkV15", "musetalk.json"),
            device=self.device,
        )

        # fp16で高速化
        self.weight_dtype = torch.float16
        self.pe = self.pe.half().to(self.device)
        self.vae.vae = self.vae.vae.half().to(self.device)
        self.unet.model = self.unet.model.half().to(self.device)

        self.timesteps = torch.tensor([0], device=self.device)

        # Whisper
        whisper_path = os.path.join(models_dir, "whisper")
        self.audio_processor = AudioProcessor(feature_extractor_path=whisper_path)
        self.whisper = WhisperModel.from_pretrained(whisper_path)
        self.whisper = self.whisper.to(device=self.device, dtype=self.weight_dtype).eval()
        self.whisper.requires_grad_(False)

        self.loaded = True
        logger.info("モデルロード完了")


# シングルトンエンジン（Web UI用にモデルを使い回す）
_engine = MuseTalkEngine()


class MuseTalkPipeline:
    """MuseTalkリップシンクパイプライン"""

    def run(self, config: MuseTalkConfig) -> PipelineResult:
        start_time = time.time()

        try:
            self._validate(config)
            _engine.load_models()

            logger.info("リップシンク生成を開始...")
            output_path = self._generate(config)

            elapsed = time.time() - start_time
            return PipelineResult(
                success=True,
                output_path=Path(output_path),
                duration_seconds=elapsed,
                message="動画生成が完了しました",
            )
        except Exception as e:
            elapsed = time.time() - start_time
            logger.exception("エラーが発生しました")
            return PipelineResult(
                success=False,
                output_path=None,
                duration_seconds=elapsed,
                message=str(e),
            )

    def _validate(self, config: MuseTalkConfig):
        if not config.image_path.exists():
            raise FileNotFoundError(f"画像が見つかりません: {config.image_path}")
        if not config.audio_path.exists():
            raise FileNotFoundError(f"音声が見つかりません: {config.audio_path}")
        if not (MODELS_DIR / "musetalkV15" / "unet.pth").exists():
            raise FileNotFoundError(
                "MuseTalkモデルが見つかりません。download_weights.sh を実行してください。"
            )
        ensure_directory(config.output_path.parent)

    @torch.no_grad()
    def _generate(self, config: MuseTalkConfig) -> str:
        engine = _engine
        device = engine.device
        weight_dtype = engine.weight_dtype

        temp_dir = Path(f"/tmp/musetalk_{int(time.time())}")
        temp_dir.mkdir(parents=True, exist_ok=True)
        result_img_dir = temp_dir / "frames"
        result_img_dir.mkdir()

        try:
            # === 1. 入力画像をフレームリストとして準備 ===
            logger.info("顔検出・前処理中...")
            img_path = str(config.image_path)
            input_img_list = [img_path]

            coord_list, frame_list = get_landmark_and_bbox(input_img_list, config.bbox_shift)

            if not coord_list or coord_list[0] == coord_placeholder:
                raise RuntimeError("顔が検出できませんでした。顔がはっきり写った画像を使用してください。")

            fp = FaceParsing(left_cheek_width=90, right_cheek_width=90)

            # latent化
            input_latent_list = []
            for bbox, frame in zip(coord_list, frame_list):
                if bbox == coord_placeholder:
                    continue
                x1, y1, x2, y2 = bbox
                y2 = y2 + config.extra_margin
                y2 = min(y2, frame.shape[0])
                crop_frame = frame[y1:y2, x1:x2]
                crop_frame = cv2.resize(crop_frame, (256, 256), interpolation=cv2.INTER_LANCZOS4)
                latents = engine.vae.get_latents_for_unet(crop_frame)
                input_latent_list.append(latents)

            # 静止画のループ用
            frame_list_cycle = frame_list + frame_list[::-1]
            coord_list_cycle = coord_list + coord_list[::-1]
            input_latent_list_cycle = input_latent_list + input_latent_list[::-1]

            # === 2. 音声特徴量抽出 ===
            logger.info("音声特徴量を抽出中...")
            whisper_features, lib_len = engine.audio_processor.get_audio_feature(str(config.audio_path))
            whisper_chunks = engine.audio_processor.get_whisper_chunk(
                whisper_features, device, weight_dtype, engine.whisper, lib_len,
                fps=config.fps,
                audio_padding_length_left=2,
                audio_padding_length_right=2,
            )

            video_num = len(whisper_chunks)
            logger.info(f"生成フレーム数: {video_num} ({video_num / config.fps:.1f}秒)")

            # === 3. バッチ推論 ===
            logger.info("リップシンク推論中...")
            gen = datagen(
                whisper_chunks=whisper_chunks,
                vae_encode_latents=input_latent_list_cycle,
                batch_size=config.batch_size,
                delay_frame=0,
                device=device,
            )

            res_frame_list = []
            total_batches = int(np.ceil(float(video_num) / config.batch_size))
            for i, (whisper_batch, latent_batch) in enumerate(tqdm(gen, total=total_batches, desc="推論")):
                audio_feature_batch = engine.pe(whisper_batch)
                latent_batch = latent_batch.to(dtype=weight_dtype)
                pred_latents = engine.unet.model(
                    latent_batch, engine.timesteps, encoder_hidden_states=audio_feature_batch
                ).sample
                recon = engine.vae.decode_latents(pred_latents)
                for res_frame in recon:
                    res_frame_list.append(res_frame)

            # === 4. 元画像に合成 ===
            logger.info("フレームを合成中...")
            for i, res_frame in enumerate(tqdm(res_frame_list, desc="合成")):
                bbox = coord_list_cycle[i % len(coord_list_cycle)]
                ori_frame = copy.deepcopy(frame_list_cycle[i % len(frame_list_cycle)])
                x1, y1, x2, y2 = bbox
                y2 = y2 + config.extra_margin
                y2 = min(y2, ori_frame.shape[0])
                try:
                    res_frame = cv2.resize(res_frame.astype(np.uint8), (x2 - x1, y2 - y1))
                except:
                    continue
                combine_frame = get_image(ori_frame, res_frame, [x1, y1, x2, y2], mode="jaw", fp=fp)
                cv2.imwrite(str(result_img_dir / f"{i:08d}.png"), combine_frame)

            # === 5. 動画書き出し ===
            logger.info("動画を書き出し中...")
            temp_video = str(temp_dir / "temp.mp4")

            images = []
            files = sorted(
                [f for f in os.listdir(result_img_dir) if re.match(r'\d{8}\.png', f)],
                key=lambda x: int(x.split('.')[0])
            )
            for f in files:
                images.append(imageio.imread(str(result_img_dir / f)))

            imageio.mimwrite(temp_video, images, 'FFMPEG', fps=config.fps, codec='libx264', pixelformat='yuv420p')

            # 音声をマージ
            output_path = str(config.output_path)
            from moviepy.editor import VideoFileClip, AudioFileClip
            video_clip = VideoFileClip(temp_video)
            audio_clip = AudioFileClip(str(config.audio_path))
            video_clip = video_clip.set_audio(audio_clip)
            video_clip.write_videofile(output_path, codec='libx264', audio_codec='aac', fps=config.fps, logger=None)
            video_clip.close()
            audio_clip.close()

            logger.info(f"出力: {output_path}")
            return output_path

        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)
