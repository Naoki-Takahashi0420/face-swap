"""カスタム例外定義"""


class FaceSwapError(Exception):
    """基底例外クラス"""
    pass


class FaceNotDetectedError(FaceSwapError):
    """顔が検出できない"""
    def __init__(self, image_path: str = ""):
        msg = "顔が検出できませんでした。"
        if image_path:
            msg += f" 画像: {image_path}"
        msg += "\n人物の顔がはっきり写っている画像を使用してください。"
        super().__init__(msg)


class AudioLoadError(FaceSwapError):
    """音声ファイルの読み込み失敗"""
    def __init__(self, audio_path: str = "", detail: str = ""):
        msg = f"音声ファイルを読み込めません: {audio_path}"
        if detail:
            msg += f"\n詳細: {detail}"
        msg += "\nwav/mp3形式の正常なファイルを指定してください。"
        super().__init__(msg)


class ModelNotFoundError(FaceSwapError):
    """モデルファイルが見つからない"""
    def __init__(self, model_dir: str = ""):
        msg = "必要なモデルファイルが見つかりません。"
        if model_dir:
            msg += f"\n探索先: {model_dir}"
        msg += "\nREADME.md のモデルダウンロード手順を参照してください。"
        super().__init__(msg)


class UnsupportedFormatError(FaceSwapError):
    """非対応ファイル形式"""
    def __init__(self, path: str = "", supported: list[str] = None):
        msg = f"非対応のファイル形式です: {path}"
        if supported:
            msg += f"\n対応形式: {', '.join(supported)}"
        super().__init__(msg)


class FFmpegError(FaceSwapError):
    """ffmpeg関連エラー"""
    def __init__(self, detail: str = ""):
        msg = "ffmpegの実行に失敗しました。"
        if detail:
            msg += f"\n詳細: {detail}"
        msg += "\nffmpegがインストールされているか確認してください: brew install ffmpeg"
        super().__init__(msg)
