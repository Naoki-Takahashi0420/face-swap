# RunPod デプロイ手順

## 概要

MuseTalkベースのリップシンク動画生成ツールをRunPodのGPUサーバーにデプロイする。
ブラウザからアクセスして、画像+音声 → リップシンク動画を生成する。

## 費用

| GPU | 時間単価 | 1時間動画の目安 |
|-----|---------|---------------|
| RTX 4090 | $0.34/h | ~$0.34 (約50円) |
| RTX 3090 | $0.22/h | ~$0.22 (約33円) |
| A100 | $0.79/h | ~$0.79 (約120円) |

使った時間だけ課金。使わなければ0円。

## 手順

### 1. RunPodアカウント作成

https://www.runpod.io/ でアカウント作成。クレジットカード登録。

### 2. Dockerイメージのビルド・プッシュ

ローカルまたはCI/CDでDockerイメージをビルドしてDocker Hubにプッシュする。

```bash
# Docker Hubにログイン
docker login

# ビルド
docker build -t YOUR_DOCKERHUB_USER/face-swap:latest .

# プッシュ
docker push YOUR_DOCKERHUB_USER/face-swap:latest
```

### 3. RunPodでPodを作成

1. RunPodダッシュボード → **GPU Pods** → **Deploy**
2. GPU選択: **RTX 4090** ($0.34/h) を推奨
3. **Container Image**: `YOUR_DOCKERHUB_USER/face-swap:latest`
4. **Expose HTTP Ports**: `7860`
5. **Volume**: `/app/vendor/MuseTalk/models` に 10GB のボリュームをマウント
   - モデルが永続化され、再起動時にダウンロード不要になる
6. **Deploy** をクリック

### 4. アクセス

Podが起動したら:
1. **Connect** → **HTTP [Port 7860]** のURLをクリック
2. ブラウザでWeb UIが開く
3. 画像と音声をアップロードして「生成する」

### 5. 使い終わったら

**Podを停止する**（Stopボタン）。課金が止まる。
次に使うときはResumeで再開。ボリュームにモデルが残っているので即起動。

## 代替: RunPod Serverless

定期的に使うなら Serverless の方が安い場合がある:
- リクエストがない間は課金されない
- リクエストが来たらGPUが起動して処理
- コールドスタートに1〜2分かかる

設定は RunPod Serverless Endpoint から Docker イメージを指定するだけ。

## トラブルシューティング

| 問題 | 対処 |
|------|------|
| モデルダウンロードが遅い | ボリュームを使えば初回のみ |
| Out of Memory | batch_sizeを下げる（Web UIから調整不可なら環境変数で） |
| 動画が生成されない | Podのログを確認（`runpodctl logs`） |
| ポートにアクセスできない | Expose HTTP Portsに7860が設定されているか確認 |
