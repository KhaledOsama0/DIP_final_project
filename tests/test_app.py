"""Exercise the same multipart POST endpoint the browser uses."""

from io import BytesIO
import unittest

import numpy as np
from numpy.testing import assert_array_equal
from PIL import Image

from app import app
from catalog import GROUPS, OPERATIONS


def encode(img, fmt="PNG", **kwargs):
    stream = BytesIO()
    Image.fromarray(img).save(stream, format=fmt, **kwargs)
    return stream.getvalue()


class TestWebApp(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.gray = np.arange(180, dtype=np.uint8).reshape(12, 15)
        self.rgb = np.stack([self.gray, self.gray[::-1], self.gray[:, ::-1]], axis=2)

    def post(self, raw, operation="open", **params):
        data = {"operation": operation, "image": (BytesIO(raw), "test.png"), **params}
        return self.client.post("/api/process", data=data)

    def test_page_and_catalog(self):
        page = self.client.get("/")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"PixelLab", page.data)
        self.assertEqual({key for _, _, _, keys in GROUPS for key in keys}, set(OPERATIONS))
        for _, label, _, _ in GROUPS:
            self.assertIn(label.encode(), page.data)

    def test_all_operations_for_jpeg_png_rgb_and_gray(self):
        for fmt in ("JPEG", "PNG"):
            for img in (self.rgb, self.gray):
                raw = encode(img, fmt)
                for operation in ["open", *OPERATIONS]:
                    with self.subTest(fmt=fmt, shape=img.shape, op=operation):
                        response = self.post(raw, operation)
                        self.assertEqual(response.status_code, 200)
                        self.assertEqual(response.mimetype, "image/png")
                        with Image.open(BytesIO(response.data)) as result:
                            result.load()
                            self.assertEqual(result.size, (15, 12))
                            self.assertIn(result.mode, ("L", "RGB"))
                            if img.ndim == 2 or operation in {
                                "grayscale", "binary", "sobel", "laplacian", "edge_segment", "knn"
                            }:
                                self.assertEqual(result.mode, "L")

    def test_stack_results(self):
        brighter = self.post(encode(self.gray), "brightness", bias="20")
        binary = self.post(brighter.data, "binary", level="120")
        result = np.asarray(Image.open(BytesIO(binary.data)))
        assert_array_equal(result, (self.gray >= 100) * 255)

    def test_orientation_and_alpha(self):
        exif = Image.Exif()
        exif[274] = 6
        rotated = self.post(encode(self.rgb, "JPEG", exif=exif))
        self.assertEqual(Image.open(BytesIO(rotated.data)).size, (12, 15))
        transparent = np.zeros((2, 2, 4), np.uint8)
        flattened = self.post(encode(transparent))
        assert_array_equal(np.array(Image.open(BytesIO(flattened.data))), np.full((2, 2, 3), 255))

    def test_invalid_inputs(self):
        self.assertEqual(self.client.post("/api/process").status_code, 400)
        self.assertEqual(self.post(b"not a photo").status_code, 400)
        self.assertEqual(self.post(encode(self.gray, "GIF")).status_code, 400)
        self.assertEqual(self.post(encode(np.zeros((1, 8193), np.uint8))).status_code, 413)
        raw = encode(self.gray)
        for name, options in [
            ("invalid", {}), ("median", {"size": 4}), ("gamma", {"gamma": "nan"}),
            ("brightness", {"bias": 300}), ("binary", {"level": "abc"}),
            ("gaussian_low", {"cutoff": 0}), ("knn", {"obj_y": 101})
        ]:
            response = self.post(raw, name, **options)
            self.assertEqual(response.status_code, 400)
            self.assertIn("error", response.json)


if __name__ == "__main__":
    unittest.main()
