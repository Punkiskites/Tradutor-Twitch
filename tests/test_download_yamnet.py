import io
import zipfile

from scripts.download_yamnet import extract_model


def test_extract_model_puts_the_three_files_flat_in_target(tmp_path):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name in ("yamnet.onnx", "yamnet.data", "labels.txt"):
            z.writestr(f"yamnet-onnx-float/{name}", name)
        z.writestr("yamnet-onnx-float/../../fora.txt", "x")
    extract_model(buf.getvalue(), tmp_path / "yamnet")
    assert sorted(p.name for p in (tmp_path / "yamnet").iterdir()) == ["labels.txt", "yamnet.data", "yamnet.onnx"]
    assert not (tmp_path / "fora.txt").exists()
