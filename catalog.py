"""One source for the UI choices, allowed parameters and Python functions."""

import filters as f


def slider(label, low, high, step, default, unit=""):
    return dict(label=label, min=low, max=high, step=step, default=default, unit=unit)


size = slider("Kernel size", 3, 9, 2, 3, "px")
cutoff = slider("Cutoff", 1, 50, 1, 5, "%")
order = slider("Order", 1, 5, 1, 2)
position = slider("", 0, 100, 0.01, 50)

# op id: (function, method name, controls). A group can offer several methods.
OPERATIONS = {
    "grayscale": (f.grayscale, "Weighted grayscale", {
        "intensity": slider("Intensity", 0, 100, 1, 100, "%")}),
    "binary": (f.threshold, "Binary threshold", {
        "level": slider("Threshold", 0, 255, 1, 128)}),
    "brightness": (f.brightness, "Brightness", {
        "bias": slider("Brightness", -255, 255, 1, 30)}),
    "stretch": (f.contrast_stretch, "Contrast stretching", {}),
    "equalize": (f.equalize_histogram, "Histogram equalization", {}),
    "gamma": (f.gamma_correction, "Gamma correction", {
        "gamma": slider("Gamma", 0.1, 3, 0.1, 0.7)}),
    "median": (f.median_filter, "Median", {"size": size}),
    "average": (f.average_filter, "Average", {"size": size}),
    "gaussian_low": (f.gaussian_low_pass, "Gaussian low-pass", {"cutoff": cutoff}),
    "butterworth_low": (f.butterworth_low_pass, "Butterworth low-pass", {
        "cutoff": cutoff, "order": order}),
    "sobel": (f.sobel, "Sobel", {}),
    "laplacian": (f.laplacian, "Laplacian", {}),
    "sharpen": (f.sharpen, "Butterworth sharpening", {
        "amount": slider("Strength", 0.1, 4, 0.1, 1.5), "cutoff": cutoff, "order": order}),
    "ideal_low": (f.ideal_low_pass, "Ideal low-pass", {"cutoff": cutoff}),
    "ideal_high": (f.ideal_high_pass, "Ideal high-pass", {"cutoff": cutoff}),
    "gaussian_high": (f.gaussian_high_pass, "Gaussian high-pass", {"cutoff": cutoff}),
    "edge_segment": (f.edge_segmentation, "Edges and hole filling", {
        "level": slider("Edge threshold", 1, 255, 1, 90)}),
    "knn": (f.knn_segmentation, "Color samples (KNN)", {
        "k": slider("Neighbors", 1, 9, 2, 5),
        "obj_x": position, "obj_y": dict(position, default=55),
        "bg_x": dict(position, default=15), "bg_y": dict(position, default=15)}),
    "noise": (f.add_noise, "Salt and pepper", {
        "percent": slider("Noise density", 1, 50, 1, 5, "%")}),
}

# Icon id, visible label, plain-language goal, available operation ids
GROUPS = [
    ("grayscale", "Grayscale", "Remove color and keep shades of gray.", ["grayscale"]),
    ("binary", "Binary", "Turn pixels black or white using a threshold.", ["binary"]),
    ("brightness", "Brightness", "Make the whole image brighter or darker.", ["brightness"]),
    ("contrast", "Contrast", "Increase the difference between light and dark areas.", ["stretch", "equalize"]),
    ("gamma", "Gamma", "Use a value below 1 to brighten midtones, or above 1 to darken them.", ["gamma"]),
    ("denoise", "Denoise", "Remove noise. Median works well for black and white specks.", ["median", "average"]),
    ("blur", "Blur", "Smooth fine detail and soften edges.", ["gaussian_low", "average", "butterworth_low"]),
    ("edges", "Edges", "Find sharp changes in brightness.", ["sobel", "laplacian"]),
    ("sharpen", "Sharpen", "Bring out fine details using a Butterworth high-pass filter.", ["sharpen"]),
    ("frequency", "Frequency", "Keep smooth areas with low-pass or isolate details with high-pass.",
     ["ideal_low", "ideal_high", "gaussian_low", "gaussian_high"]),
    ("segment", "Segment", "Separate objects from their background.", ["edge_segment", "knn"]),
    ("noise", "Add noise", "Add random black and white pixels to test denoising.", ["noise"]),
]
