"""Small known-answer cases for the underlying math, independent of Flask."""

import unittest

import numpy as np
from numpy.testing import assert_array_equal

import filters as f


class TestPointOperations(unittest.TestCase):
    def test_gray_formula_and_partial_blend(self):
        rgb = np.array([[[255, 0, 0], [0, 255, 0], [0, 0, 255]]], np.uint8)
        assert_array_equal(f.grayscale(rgb), [[76, 150, 29]])
        assert_array_equal(f.grayscale(rgb, intensity=0), rgb)
        assert_array_equal(f.grayscale(f.grayscale(rgb)), [[76, 150, 29]])

    def test_binary_boundary(self):
        row = np.array([[0, 127, 128, 255]], np.uint8)
        assert_array_equal(f.threshold(row), [[0, 0, 255, 255]])
        assert_array_equal(f.threshold(row, 127), [[0, 255, 255, 255]])

    def test_saturation(self):
        row = np.array([[0, 20, 240, 255]], np.uint8)
        assert_array_equal(f.brightness(row, 30), [[30, 50, 255, 255]])
        assert_array_equal(f.brightness(row, -30), [[0, 0, 210, 225]])

    def test_contrast_and_constant_case(self):
        row = np.array([[10, 10, 20, 50]], np.uint8)
        assert_array_equal(f.contrast_stretch(row), [[0, 0, 64, 255]])
        assert_array_equal(f.equalize_histogram(row), [[0, 0, 128, 255]])
        flat = np.full((5, 5, 3), 70, np.uint8)
        assert_array_equal(f.equalize_histogram(flat), flat)
        assert_array_equal(f.contrast_stretch(flat), flat)

    def test_gamma(self):
        row = np.array([[0, 64, 255]], np.uint8)
        assert_array_equal(f.gamma_correction(row, 1), row)
        assert_array_equal(f.gamma_correction(row, 2), [[0, 16, 255]])
        assert_array_equal(f.gamma_correction(row, 0.5), [[0, 128, 255]])


class TestSpatialFilters(unittest.TestCase):
    def test_impulse_and_average(self):
        impulse = np.zeros((5, 5), np.uint8)
        impulse[2, 2] = 255
        assert_array_equal(f.median_filter(impulse), np.zeros_like(impulse))
        expected = np.zeros_like(impulse)
        expected[1:4, 1:4] = 28
        assert_array_equal(f.average_filter(impulse), expected)
        self.assertEqual(impulse[2, 2], 255)

    def test_median_strip_boundaries(self):
        ramp = np.arange(105, dtype=np.uint8).reshape(35, 3)
        expected = ramp[:, 1].copy()
        # Top window repeats [0, 1, 2] twice. Bottom repeats [102, 103, 104].
        expected[0], expected[-1] = 2, 102
        assert_array_equal(f.median_filter(ramp)[:, 1], expected)

    def test_noise_is_whole_pixels(self):
        rgb = np.full((80, 80, 3), 123, np.uint8)
        noisy = f.add_noise(rgb, 100)
        self.assertTrue(np.isin(noisy, [0, 255]).all())
        assert_array_equal(noisy[:, :, 0], noisy[:, :, 2])
        assert_array_equal(f.add_noise(rgb, 0), rgb)

    def test_edge_kernels(self):
        step = np.array([[0, 0, 10, 10]] * 3, np.uint8)
        assert_array_equal(f.sobel(step), [[0, 40, 40, 0]] * 3)
        assert_array_equal(f.laplacian(step), [[0, 10, 10, 0]] * 3)


class TestFrequencyAndSegmentation(unittest.TestCase):
    def test_dc_on_odd_dimensions(self):
        flat = np.full((11, 9, 3), 83, np.uint8)
        for fn in (f.ideal_low_pass, f.gaussian_low_pass, f.butterworth_low_pass, f.sharpen):
            assert_array_equal(fn(flat), flat)
        for fn in (f.ideal_high_pass, f.gaussian_high_pass):
            assert_array_equal(fn(flat), np.zeros_like(flat))

    def test_high_frequency_checkerboard(self):
        board = ((np.indices((8, 8)).sum(axis=0) % 2) * 100 + 50).astype(np.uint8)
        assert_array_equal(f.ideal_low_pass(board), np.full_like(board, 100))
        assert_array_equal(f.ideal_high_pass(board), np.full_like(board, 50))
        sharp = f.sharpen(board, amount=1)
        self.assertGreater(sharp.max(), board.max())
        self.assertLess(sharp.min(), board.min())

    def test_fill_only_closed_holes(self):
        ring = np.zeros((7, 7), bool)
        ring[1:-1, 1:-1] = True
        solid = ring.copy()
        ring[2:5, 2:5] = False
        assert_array_equal(f.fill_holes(ring), solid)
        ring[1, 3] = False
        assert_array_equal(f.fill_holes(ring), ring)

    def test_edge_mask_fills_object(self):
        image = np.zeros((20, 20), np.uint8)
        image[5:15, 5:15] = 220
        mask = f.edge_segmentation(image)
        self.assertEqual(mask[10, 10], 255)
        self.assertEqual(mask[1, 1], 0)

    def test_knn_training_points(self):
        img = np.zeros((9, 12, 3), np.uint8)
        img[:, :6] = [255, 0, 0]
        img[:, 6:] = [0, 255, 0]
        mask = f.knn_segmentation(img, obj_x=20, bg_x=80)
        assert_array_equal(mask[:, :6], np.full((9, 6), 255))
        assert_array_equal(mask[:, 6:], np.zeros((9, 6)))
        reverse = f.knn_segmentation(f.grayscale(img), obj_x=80, bg_x=20)
        assert_array_equal(reverse, 255 - mask)


if __name__ == "__main__":
    unittest.main()
