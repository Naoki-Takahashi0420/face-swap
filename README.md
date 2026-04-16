# Face Swap - リップシンク動画生成ツール

1枚の人物画像と音声ファイルから、その人物が喋っているように見えるリップシンク動画を生成する。

## 2つのモード

| | ローカル（SadTalker） | クラウド（MuseTalk） |
|--|--|--|
| 動作環境 | macOS | RunPod (GPU) |
| 速度 | 8秒動画に36分 | **リアルタイム（30FPS）** |
| 長時間動画 | 不可 | **1時間でもOK** |
| コスト | 0円 | ~$0.34/h (~50円/h) |
| 起動方法 | `python webui.py` | Docker → RunPod |

---

## A. ローカルモード（SadTalker）

短い動画のテスト・プロトタイプ用。

### セットアップ

```bash
# 1. ffmpeg
brew install ffmpeg

# 2. Python仮想環境
python3.10 -m venv venv
source venv/bin/activate

# 3. 依存パッケージ
pip install -r requirements.txt

# 4. SadTalker
git clone https://github.com/OpenTalker/SadTalker.git vendor/SadTalker

# 5. モデルダウンロード
mkdir -p vendor/SadTalker/checkpoints
curl -L -o vendor/SadTalker/checkpoints/SadTalker_V0.0.2_256.safetensors \
  "https://github.com/OpenTalker/SadTalker/releases/download/v0.0.2-rc/SadTalker_V0.0.2_256.safetensors"
curl -L -o vendor/SadTalker/checkpoints/mapping_00229-model.pth.tar \
  "https://github.com/OpenTalker/SadTalker/releases/download/v0.0.2-rc/mapping_00229-model.pth.tar"
curl -L -o vendor/SadTalker/checkpoints/mapping_00109-model.pth.tar \
  "https://github.com/OpenTalker/SadTalker/releases/download/v0.0.2-rc/mapping_00109-model.pth.tar"

# 6. 互換性パッチ
sed -i '' 's/np.float, copy=False/np.float64, copy=False/g' vendor/SadTalker/src/face3d/util/my_awing_arch.py
```

### 使い方

```bash
source venv/bin/activate

# CLI
python main.py --image ./input/face.png --audio ./input/voice.wav

# Web UI (http://localhost:7860)
python webui.py
```

---

## B. クラウドモード（MuseTalk） ← 本番用

長時間動画・量産用。RunPodにデプロイして使う。

### デプロイ

```bash
# 1. Dockerイメージをビルド
docker build -t YOUR_USER/face-swap:latest .

# 2. Docker Hubにプッシュ
docker push YOUR_USER/face-swap:latest

# 3. RunPodでデプロイ（詳細は DEPLOY.md）
```

### 使い方

1. RunPodでPod起動（RTX 4090推奨）
2. ブラウザで `http://POD_URL:7860` にアクセス
3. 画像と音声をアップロード → 「生成する」

詳しくは [DEPLOY.md](DEPLOY.md) を参照。

---

## プロジェクト構成

```
face_swap/
├── main.py                # CLI (SadTalker)
├── webui.py               # Web UI (SadTalker/ローカル)
├── webui_musetalk.py      # Web UI (MuseTalk/GPU)
├── Dockerfile             # クラウドデプロイ用
├── docker-entrypoint.sh   # モデル自動DL + 起動
├── DEPLOY.md              # RunPodデプロイ手順
├── src/
│   ├── config.py          # 設定管理
│   ├── pipeline.py        # SadTalkerパイプライン
│   ├── pipeline_musetalk.py # MuseTalkパイプライン
│   ├── exceptions.py      # カスタム例外
│   └── utils.py           # ユーティリティ
├── vendor/
│   ├── SadTalker/         # ローカル用エンジン
│   └── MuseTalk/          # クラウド用エンジン
├── input/                 # サンプル入力
└── output/                # 生成動画
```

## 技術スタック

| コンポーネント | ローカル | クラウド |
|--------------|---------|---------|
| リップシンク | SadTalker | **MuseTalk v1.5** |
| 推論 | CPU | CUDA (GPU) |
| Web UI | Gradio | Gradio |
| デプロイ | - | Docker + RunPod |
