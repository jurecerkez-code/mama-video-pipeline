"""E11: the faster zoom draws the same picture as PIL's transform did."""
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("cv2")
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "server" / "editor"))
mv = pytest.importorskip("mama_video")


@pytest.mark.parametrize("zoom", [1.0, 1.037, 1.12])
def test_same_picture_as_pil(zoom):
    from PIL import Image
    y, x = np.mgrid[0:1920, 0:1080]
    im = np.stack([128 + 100 * np.sin(x / 9), 128 + 100 * np.sin(y / 13), 128 + 100 * np.sin((x + y) / 17)], -1).astype(np.uint8)
    k, fy = 1 / zoom, 0.30
    old = np.asarray(Image.fromarray(im).transform((mv.W, mv.H), Image.AFFINE, (k, 0, 540 - 540 * k, 0, k, 1920 * fy - mv.H * fy * k),
                                                   resample=Image.BICUBIC)).astype(int)
    new = np.frombuffer(mv.zoom_frame(im.tobytes(), 1080, 1920, k), np.uint8).reshape(mv.H, mv.W, 3).astype(int)
    diff = np.abs(old - new)[4:-4, 4:-4]
    assert diff.mean() < 1.5 and np.percentile(diff, 99) <= 6
