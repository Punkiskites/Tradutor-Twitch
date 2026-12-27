import struct
from pathlib import Path


def test_icon_file_has_small_and_large_sizes():
    data = (Path(__file__).resolve().parent.parent / "assets" / "icon.ico").read_bytes()
    reserved, kind, count = struct.unpack_from("<HHH", data)
    sizes = {data[6 + 16 * i] or 256 for i in range(count)}
    assert (reserved, kind) == (0, 1)
    assert {16, 32, 48, 256} <= sizes
