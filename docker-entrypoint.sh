#!/bin/bash
# エラーでコンテナを殺さない（デバッグしやすく）

MODELS_DIR="/app/vendor/MuseTalk/models"

echo "=== face-swap container starting ==="
echo "date: $(date)"
echo "python: $(python --version 2>&1)"
echo "pwd: $(pwd)"
echo "ls /app:"
ls /app

# モデルが未ダウンロードならダウンロード
if [ ! -f "$MODELS_DIR/musetalkV15/unet.pth" ]; then
    echo "=== モデルをダウンロード中... ==="

    # 古いCLIコマンドをサポートするバージョンを固定
    pip install "huggingface_hub[cli]==0.25.2" gdown 2>&1 | tail -10 || echo "pip install failed"

    mkdir -p "$MODELS_DIR"/{musetalk,musetalkV15,syncnet,dwpose,face-parse-bisent,sd-vae,whisper}

    # MuseTalk V1.5
    huggingface-cli download TMElyralab/MuseTalk \
        --local-dir "$MODELS_DIR" \
        --include "musetalkV15/musetalk.json" "musetalkV15/unet.pth" || echo "MuseTalk DL failed"

    # SD VAE
    huggingface-cli download stabilityai/sd-vae-ft-mse \
        --local-dir "$MODELS_DIR/sd-vae" \
        --include "config.json" "diffusion_pytorch_model.bin" || echo "VAE DL failed"

    # Whisper
    huggingface-cli download openai/whisper-tiny \
        --local-dir "$MODELS_DIR/whisper" \
        --include "config.json" "pytorch_model.bin" "preprocessor_config.json" || echo "Whisper DL failed"

    # DWPose
    huggingface-cli download yzd-v/DWPose \
        --local-dir "$MODELS_DIR/dwpose" \
        --include "dw-ll_ucoco_384.pth" || echo "DWPose DL failed"

    # SyncNet
    huggingface-cli download ByteDance/LatentSync \
        --local-dir "$MODELS_DIR/syncnet" \
        --include "latentsync_syncnet.pt" || echo "SyncNet DL failed"

    # Face Parse (Google Drive)
    gdown --id 154JgKpzCPW82qINcVieuPH3fZ2e0P812 -O "$MODELS_DIR/face-parse-bisent/79999_iter.pth" || echo "face-parse DL failed"
    curl -L https://download.pytorch.org/models/resnet18-5c106cde.pth \
        -o "$MODELS_DIR/face-parse-bisent/resnet18-5c106cde.pth" || echo "resnet DL failed"

    echo "=== モデルダウンロード完了 ==="
    ls -la "$MODELS_DIR"
fi

echo "=== Face Swap 起動 ==="

# 失敗した場合もsleepして調査できるようにする
"$@" || {
    echo "!!! Main command failed. Keeping container alive for debugging. !!!"
    sleep infinity
}
