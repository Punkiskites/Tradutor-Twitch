"""Baixa o detector de música (YAMNet em ONNX, ~14 MB) para models/yamnet."""
import io
import urllib.request
import zipfile
from pathlib import Path

URL = ("https://qaihub-public-assets.s3.us-west-2.amazonaws.com/qai-hub-models/models/yamnet/"
       "releases/v0.70.0/yamnet-onnx-float.zip")
FILES = ("yamnet.onnx", "yamnet.data", "labels.txt")
TARGET = Path(__file__).resolve().parent.parent / "models" / "yamnet"


def extract_model(data: bytes, target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        by_name = {Path(n).name: n for n in z.namelist()}
        missing = [f for f in FILES if f not in by_name]
        if missing:
            raise RuntimeError(f"faltam arquivos no pacote: {', '.join(missing)}")
        for f in FILES:
            (target / f).write_bytes(z.read(by_name[f]))


def main() -> None:
    if all((TARGET / f).exists() for f in FILES):
        print("detector de música já instalado")
        return
    print("baixando o detector de música…", flush=True)
    with urllib.request.urlopen(URL, timeout=120) as r:
        extract_model(r.read(), TARGET)
    print("ok")


if __name__ == "__main__":
    main()
