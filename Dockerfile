FROM nvidia/cuda:11.8.0-cudnn8-runtime-ubuntu22.04

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1

# システム依存
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3.10 python3.10-venv python3-pip \
    ffmpeg git curl wget \
    libgl1-mesa-glx libglib2.0-0 libsm6 libxext6 libxrender-dev \
    && rm -rf /var/lib/apt/lists/*

RUN ln -sf /usr/bin/python3.10 /usr/bin/python && \
    ln -sf /usr/bin/pip3 /usr/bin/pip

WORKDIR /app

# PyTorch (CUDA 11.8)
RUN pip install --no-cache-dir \
    torch==2.0.1 torchvision==0.15.2 torchaudio==2.0.2 \
    --index-url https://download.pytorch.org/whl/cu118

# MuseTalk依存パッケージ
COPY vendor/MuseTalk/requirements.txt /tmp/musetalk_requirements.txt
RUN pip install --no-cache-dir -r /tmp/musetalk_requirements.txt

# MMLab (MuseTalkの顔検出・ポーズ検出に必要)
RUN pip install --no-cache-dir -U openmim && \
    mim install mmengine "mmcv==2.0.1" "mmdet==3.1.0" "mmpose==1.1.0"

# アプリケーション依存
RUN pip install --no-cache-dir gradio

# MuseTalkソースコード
COPY vendor/MuseTalk /app/vendor/MuseTalk

# アプリケーションコード
COPY src/ /app/src/
COPY main.py webui_musetalk.py /app/

# モデルダウンロードスクリプト
COPY docker-entrypoint.sh /app/docker-entrypoint.sh
RUN chmod +x /app/docker-entrypoint.sh

# 出力ディレクトリ
RUN mkdir -p /app/output /app/input

EXPOSE 7860

ENTRYPOINT ["/app/docker-entrypoint.sh"]
CMD ["python", "webui_musetalk.py"]
