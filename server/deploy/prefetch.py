"""Download models once, so the first received video is not blocked by the network.

The Croatian HF winner (5roop/whisper-large-v3-ParlaSpeech-HR) is a Transformers model,
not a faster-whisper repository. CTranslate2 conversion is a separate step; do not download a
different model silently or pretend the conversion happened.
"""
import os
import sys
from pathlib import Path
from urllib.request import urlretrieve


def main():
    home = Path(os.environ.get("MAMA_USER_HOME", str(Path.home())))
    yunet = home / ".cache" / "yunet" / "yunet.onnx"
    yunet.parent.mkdir(parents=True, exist_ok=True)
    if not yunet.exists() or yunet.stat().st_size < 100000:
        print(f"YuNet -> {yunet}", flush=True)
        urlretrieve("https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/"
                    "face_detection_yunet/face_detection_yunet_2023mar.onnx", yunet)
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from pipeline import config
    model = os.environ.get("WHISPER_MODEL") or config.load().get("WHISPER_MODEL") or "large-v3"
    if Path(model).is_dir():        # the Croatian one came along from the Windows laptop: no 3 GB for one that nobody asks
        print(f"Model ready: {model}  YuNet ready: {yunet}")
        return 0
    if model == "5roop/whisper-large-v3-ParlaSpeech-HR":
        print(f"{model} is a Transformers model, not a faster-whisper local model. "
              "Convert it on the build machine (16 GB RAM), or copy its folder to the host. "
              "Do not replace mum's tested Croatian model implicitly.", file=sys.stderr)
        return 2
    from faster_whisper.utils import download_model
    print(f"   model za slušanje, 3 GB ({model})", flush=True)
    path = download_model(model)      # the normal cache of this user: WhisperModel(model) in the editor finds it there
    print(f"Model ready: {path}  YuNet ready: {yunet}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
