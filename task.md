# Implementation Plan

## Phase 1: MVP (Minimum Viable Product)

### 環境・基盤

- [ ] 1. プロジェクト構成の初期化
  - `main.py`, `src/__init__.py`, `src/config.py`, `src/pipeline.py`, `src/utils.py` を作成
  - `input/`, `output/`, `models/` ディレクトリを作成し `.gitkeep` を配置
  - `requirements.txt` に依存パッケージを定義
  - _Requirements: Requirement 11_

- [ ] 2. ユーティリティ基盤の実装 (`src/utils.py`)
  - `setup_logger()`: ロガー設定（フォーマット: タイムスタンプ + レベル + メッセージ）
  - `validate_file_format()`: 拡張子チェック（画像: jpg/png、音声: wav/mp3）
  - `ensure_directory()`: ディレクトリ存在確認・自動作成
  - `format_duration()`: 処理時間の人間が読みやすい形式への変換
  - _Requirements: Requirement 7_

- [ ] 3. 設定管理の実装 (`src/config.py`)
  - `PipelineConfig` データクラス定義
  - `detect_device()`: CPU/CUDA/MPS の自動検出（torch依存）
  - `get_model_paths()`: モデルファイルパスの解決
  - `validate_model_files()`: モデル存在確認、未配置時のエラーメッセージ生成
  - `get_default_output_path()`: タイムスタンプ付きデフォルト出力パス
  - _Requirements: Requirement 8, Requirement 10_

- [ ] 4. CLI エントリポイントの実装 (`main.py`)
  - `argparse` で `--image`（必須）, `--audio`（必須）, `--output`（オプション）を定義
  - 不正引数時のヘルプ表示
  - `PipelineConfig` の生成と `Pipeline.run()` の呼び出し
  - 処理結果の表示（成功: 出力パス+処理時間、失敗: エラーメッセージ）
  - _Requirements: Requirement 4_

### コア機能

- [ ] 5. 入力バリデーションの実装
  - 画像ファイルの存在確認・形式チェック（jpg/png）
  - 音声ファイルの存在確認・形式チェック（wav/mp3）
  - 出力先ディレクトリの確認・自動作成
  - カスタム例外クラスの定義（`FaceNotDetectedError`, `AudioLoadError`, `ModelNotFoundError` 等）
  - _Requirements: Requirement 1, Requirement 2, Requirement 3_

- [ ] 6. SadTalker 導入とモデルセットアップ
  - SadTalker の依存関係を `requirements.txt` に追加
  - モデルダウンロードスクリプトまたは手順の整備
  - `models/` ディレクトリへのモデル配置確認ロジック
  - macOS (CPU/MPS) での動作確認
  - 注意: SadTalkerのインストール方式は `pip install` 可否で判断。不可なら git clone + sys.path 追加
  - _Requirements: Requirement 8, Requirement 10_

- [ ] 7. 顔検出の実装
  - SadTalkerの顔検出機能を利用、または `opencv` の `CascadeClassifier` / `dlib` でフォールバック
  - `FaceDetectionResult` データクラスへの結果格納
  - 顔未検出時の `FaceNotDetectedError` 送出
  - 検出結果のログ出力（バウンディングボックス、信頼度）
  - _Requirements: Requirement 5_

- [ ] 8. リップシンク生成パイプラインの実装 (`src/pipeline.py`)
  - `Pipeline.run()`: 全体フロー制御
  - 音声前処理: mp3→wav変換（ffmpegまたはlibrosa経由）
  - SadTalker推論呼び出し: `source_image` + `driven_audio` → アニメーションフレーム生成
  - 動画合成: ffmpegで最終mp4エンコード（H.264, AAC）
  - 各ステップの開始・完了ログ出力
  - 処理時間計測と結果返却
  - _Requirements: Requirement 6, Requirement 7_

- [ ] 9. エラーハンドリングの統合
  - パイプライン各ステップでのtry-except
  - カスタム例外→ユーザーフレンドリーメッセージ変換
  - ffmpeg未インストール時の検出と案内
  - 予期しないエラーのスタックトレース付きログ出力
  - _Requirements: Requirement 1, Requirement 2, Requirement 5, Requirement 7_

## Phase 2: 品質・使いやすさ改善

- [ ] 10. README.md の作成
  - プロジェクト概要
  - セットアップ手順（Python環境、依存インストール、ffmpeg導入）
  - モデルの取得方法（ダウンロードURL、配置先）
  - 実行コマンド例
  - よくあるエラーと対処法
  - MVPの制約事項
  - 将来の拡張案（複数テンプレート、TTS接続、バッチ処理、Web API化、Docker化、ComfyUI連携）
  - _Requirements: Requirement 9, Requirement 12_

- [ ] 11. サンプル入力の整備
  - `input/` にサンプル画像・音声の配置（またはダウンロード手順）
  - `input/README.md` にサンプルファイルの説明
  - _Requirements: Requirement 11_

- [ ] 12. 出力品質の調整
  - ffmpegエンコードパラメータの最適化（ビットレート、コーデック設定）
  - 出力解像度の調整（入力画像に合わせる）
  - フレームレートの安定化（25fps固定）
  - _Requirements: Requirement 3, Requirement 6_

## Phase 3: テスト・堅牢性

- [ ] 13. 単体テストの作成
  - `tests/test_config.py`: デバイス検出、パス解決
  - `tests/test_utils.py`: ファイル形式チェック、ディレクトリ作成
  - `tests/test_pipeline.py`: 入力バリデーション、エラーハンドリング
  - _Requirements: Requirement 1, Requirement 2, Requirement 5_

- [ ] 14. 結合テストの作成
  - サンプル画像+音声でのエンドツーエンドテスト
  - 各エラーパターン（顔なし画像、破損音声、モデル未配置）のテスト
  - CPU環境での動作確認テスト
  - _Requirements: Requirement 6, Requirement 10_

## Phase 4: 拡張準備

- [ ] 15. 設計の拡張性確認
  - バッチ処理対応のためのインターフェース設計レビュー
  - Web API化を見据えたパイプラインの分離確認
  - Docker化のための依存関係整理
  - 将来拡張案のREADME記載確認
  - _Requirements: Requirement 12_
