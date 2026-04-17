#!/bin/bash
set -e

MODELS_DIR="/app/vendor/MuseTalk/models"

# モデルが未ダウンロードならダウンロード
if [ ! -f "$MODELS_DIR/musetalkV15/unet.pth" ]; then
    echo "=== モデルをダウンロード中... ==="

    # 古いバージョンを固定（新バージョンではhuggingface-cliがhfに変更されたため）
    pip install -q "huggingface_hub[cli]==0.25.2" gdown

    mkdir -p "$MODELS_DIR"/{musetalk,musetalkV15,syncnet,dwpose,face-parse-bisent,sd-vae,whisper}

    # MuseTalk V1.5
    huggingface-cli download TMElyralab/MuseTalk \
        --local-dir "$MODELS_DIR" \
        --include "musetalkV15/musetalk.json" "musetalkV15/unet.pth"

    # SD VAE
    huggingface-cli download stabilityai/sd-vae-ft-mse \
        --local-dir "$MODELS_DIR/sd-vae" \
        --include "config.json" "diffusion_pytorch_model.bin"

    # Whisper
    huggingface-cli download openai/whisper-tiny \
        --local-dir "$MODELS_DIR/whisper" \
        --include "config.json" "pytorch_model.bin" "preprocessor_config.json"

    # DWPose
    huggingface-cli download yzd-v/DWPose \
        --local-dir "$MODELS_DIR/dwpose" \
        --include "dw-ll_ucoco_384.pth"

    # SyncNet
    huggingface-cli download ByteDance/LatentSync \
        --local-dir "$MODELS_DIR/syncnet" \
        --include "latentsync_syncnet.pt"

    # Face Parse
    gdown --id 154JgKpzCPW82qINcVieuPH3fZ2e0P812 -O "$MODELS_DIR/face-parse-bisent/79999_iter.pth"
    curl -L https://download.pytorch.org/models/resnet18-5c106cde.pth \
        -o "$MODELS_DIR/face-parse-bisent/resnet18-5c106cde.pth"

    echo "=== モデルダウンロード完了 ==="
fi

echo "=== Face Swap (MuseTalk) 起動中... ==="
exec "$@"
