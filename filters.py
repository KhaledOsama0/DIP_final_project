"""Digital image processing on 8-bit H x W or H x W x 3 NumPy arrays.

All filters are implemented here. Pillow is only used by app.py for image I/O.
"""

import numpy as np


def to_byte(values):
    """Round and saturate. Casting before clipping would wrap around at 256."""
    return np.clip(np.rint(values), 0, 255).astype(np.uint8)


def grayscale(img, intensity=100):
    if img.ndim == 2:
        return img.copy()
    r, g, b = img.astype(np.float32).transpose(2, 0, 1)
    gray = 0.299 * r + 0.587 * g + 0.114 * b
    if intensity == 100:
        return to_byte(gray)
    weight = intensity / 100
    return to_byte(img * (1 - weight) + gray[..., None] * weight)


def threshold(img, level=128):
    return np.where(grayscale(img) >= level, 255, 0).astype(np.uint8)


def brightness(img, bias=30):
    return to_byte(img.astype(np.float32) + bias)


def contrast_stretch(img):
    """Stretch the occupied intensity range. Keep constant channels unchanged."""
    pixels = img.astype(np.float32)
    low = pixels.min(axis=(0, 1))
    span = pixels.max(axis=(0, 1)) - low
    stretched = (pixels - low) * 255 / np.maximum(span, 1)
    return to_byte(np.where(span == 0, pixels, stretched))


def equalize_histogram(img):
    """Map luminance through its cumulative distribution function (CDF)."""
    gray = grayscale(img)
    counts = np.bincount(gray.ravel(), minlength=256)
    cdf = np.cumsum(counts)
    minimum = cdf[counts > 0][0]
    if minimum == gray.size:
        return img.copy()
    lookup = to_byte(255 * (cdf - minimum) / (gray.size - minimum))
    if img.ndim == 2:
        return lookup[gray]
    # Apply the same change to all channels to preserve color differences.
    change = lookup[gray].astype(np.int16) - gray
    return to_byte(img.astype(np.int16) + change[:, :, None])


def gamma_correction(img, gamma=0.7):
    values = img.astype(np.float32) / 255
    return to_byte(255 * values ** gamma)


def add_noise(img, percent=5):
    """Salt and pepper. All channels of a selected pixel change together."""
    random = np.random.default_rng().random(img.shape[:2])
    result = img.copy()
    result[random < percent / 200] = 0
    result[random >= 1 - percent / 200] = 255
    return result


def _pad(img, radius):
    pads = [(radius, radius), (radius, radius)]
    if img.ndim == 3:
        pads.append((0, 0))
    return np.pad(img, pads, mode="edge")


def average_filter(img, size=3):
    """Accumulate aligned copies of the image, one for each offset."""
    h, w = img.shape[:2]
    padded = _pad(img, size // 2)
    total = np.zeros(img.shape, dtype=np.float32)
    for y in range(size):
        for x in range(size):
            total += padded[y:y + h, x:x + w]
    return to_byte(total / (size * size))


def median_filter(img, size=3):
    """Find the middle order statistic, processing strips to bound memory."""
    h, w = img.shape[:2]
    padded = _pad(img, size // 2)
    result = np.empty_like(img)
    middle = size * size // 2
    for start in range(0, h, 32):
        stop = min(start + 32, h)
        neighbors = np.stack([
            padded[start + dy:stop + dy, dx:dx + w]
            for dy in range(size) for dx in range(size)
        ], axis=-1)
        neighbors.partition(middle, axis=-1)
        result[start:stop] = neighbors[..., middle]
    return result


def _kernel_response(gray, kernel):
    """Apply a 3 x 3 stencil with replicated borders and signed arithmetic."""
    h, w = gray.shape
    padded = _pad(gray.astype(np.float32), 1)
    response = np.zeros((h, w), dtype=np.float32)
    for i in range(3):
        for j in range(3):
            response += kernel[i][j] * padded[i:i + h, j:j + w]
    return response


def sobel(img):
    gray = grayscale(img)
    gx = _kernel_response(gray, [[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]])
    gy = _kernel_response(gray, [[-1, -2, -1], [0, 0, 0], [1, 2, 1]])
    return to_byte(np.sqrt(gx * gx + gy * gy))


def laplacian(img):
    response = _kernel_response(grayscale(img), [[0, 1, 0], [1, -4, 1], [0, 1, 0]])
    return to_byte(np.abs(response))


# Frequency domain: frequencies are in cycles per 100 pixels, independent of size.
def _distance_squared(shape):
    h, w = shape[:2]
    fy = np.fft.fftfreq(h).astype(np.float32) * 100
    fx = np.fft.fftfreq(w).astype(np.float32) * 100
    return fy[:, None] ** 2 + fx[None, :] ** 2


def _filter_fft(img, mask):
    """Use unshifted FFT ordering. DC is at [0, 0] in both mask and spectrum."""
    result = np.empty(img.shape, dtype=np.float32)
    source = img[..., None] if img.ndim == 2 else img
    target = result[..., None] if img.ndim == 2 else result
    for i in range(source.shape[-1]):
        spectrum = np.fft.fft2(source[:, :, i].astype(np.float32))
        target[:, :, i] = np.fft.ifft2(spectrum * mask).real
    return result


def ideal_low_pass(img, cutoff=8):
    mask = _distance_squared(img.shape) <= cutoff ** 2
    return to_byte(_filter_fft(img, mask))


def ideal_high_pass(img, cutoff=8):
    mask = _distance_squared(img.shape) > cutoff ** 2
    return to_byte(np.abs(_filter_fft(img, mask)))


def _gaussian(shape, cutoff):
    return np.exp(-_distance_squared(shape) / (2 * cutoff ** 2))


def gaussian_low_pass(img, cutoff=4):
    return to_byte(_filter_fft(img, _gaussian(img.shape, cutoff)))


def gaussian_high_pass(img, cutoff=4):
    return to_byte(np.abs(_filter_fft(img, 1 - _gaussian(img.shape, cutoff))))


def _butterworth(shape, cutoff, order):
    return 1 / (1 + (_distance_squared(shape) / cutoff ** 2) ** order)


def butterworth_low_pass(img, cutoff=5, order=2):
    return to_byte(_filter_fft(img, _butterworth(img.shape, cutoff, order)))


def sharpen(img, cutoff=8, order=2, amount=1.5):
    high_pass = 1 - _butterworth(img.shape, cutoff, order)
    detail = _filter_fft(img, high_pass)
    return to_byte(img + amount * detail)


def _morphology(mask, dilate):
    """Grow (OR) or shrink (AND) a binary region by one pixel."""
    h, w = mask.shape
    padded = _pad(mask, 1)
    result = mask.copy()
    for y in range(3):
        for x in range(3):
            neighbor = padded[y:y + h, x:x + w]
            if dilate:
                result |= neighbor
            else:
                result &= neighbor
    return result


def fill_holes(edges):
    """Flood the exterior from a false frame. Unreachable gaps are holes.

    Store horizontal runs in the stack instead of visiting each pixel in Python.
    """
    remaining = ~np.pad(edges.astype(bool), 1)
    h, w = remaining.shape
    stack = [(0, 0)]
    while stack:
        y, x = stack.pop()
        if not remaining[y, x]:
            continue
        row = remaining[y]
        left = x
        right = x + 1
        while left > 0 and row[left - 1]:
            left -= 1
        while right < w and row[right]:
            right += 1
        row[left:right] = False
        for ny in (y - 1, y + 1):
            if 0 <= ny < h:
                previous = False
                for nx in range(left, right):
                    if remaining[ny, nx] and not previous:
                        stack.append((ny, nx))
                    previous = remaining[ny, nx]
    # 'remaining' contains only enclosed background. Keep the boundary as well.
    return edges.astype(bool) | remaining[1:-1, 1:-1]


def edge_segmentation(img, level=90):
    edges = sobel(img) >= level
    # Closing connects small breaks before the exterior flood fill.
    closed = _morphology(_morphology(edges, True), False)
    return fill_holes(closed).astype(np.uint8) * 255


def knn_segmentation(img, k=5, obj_x=50, obj_y=55, bg_x=15, bg_y=15):
    """Classify colors using two labeled 3 x 3 patches and majority voting."""
    source = img[..., None] if img.ndim == 2 else img
    h, w, channels = source.shape
    padded = _pad(source, 1)

    def samples(x_percent, y_percent):
        x = round((w - 1) * x_percent / 100)
        y = round((h - 1) * y_percent / 100)
        return padded[y:y + 3, x:x + 3].reshape(9, channels)

    train = np.vstack([samples(obj_x, obj_y), samples(bg_x, bg_y)]).astype(np.float32)
    labels = np.array([1] * 9 + [0] * 9)
    pixels = source.reshape(-1, channels)
    result = np.empty(len(pixels), dtype=np.uint8)
    for start in range(0, len(pixels), 32768):
        batch = pixels[start:start + 32768].astype(np.float32)
        # Squared Euclidean distances give the same neighbor order as distances.
        distances = np.zeros((len(batch), len(train)), dtype=np.float32)
        for c in range(channels):
            distances += (batch[:, c, None] - train[:, c]) ** 2
        nearest = np.argsort(distances, axis=1, kind="stable")[:, :k]
        votes = labels[nearest].sum(axis=1)
        result[start:start + len(batch)] = (votes > k // 2) * 255
    return result.reshape(h, w)
