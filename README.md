# PixelLab · Digital Image Processing

PixelLab is a local web app for experimenting with image processing. Choose a goal, change a parameter and compare the result with the original. Each filter is a Python function built from NumPy operations. The browser shows the two images, their histograms and a draggable comparison.

**[دليل التشغيل والمناقشة بالمصري](GUIDE_AR.md)** · [Run locally](#run-locally) · [Try the experiments](#three-experiments) · [All 18 operations](#filter-reference) · [Code walkthrough](#from-click-to-pixel) · [Tests](#tests)

| Original RGB | Binary at 128 | Sobel edges | KNN with road sample |
| :---: | :---: | :---: | :---: |
| ![Orange car by the sea](static/coastal-drive.png) | ![Binary mask at a threshold of 128](docs/examples/binary.png) | ![Sobel response on the car, cliffs and trees](docs/examples/sobel.png) | ![White foreground selected from orange paint and road samples](docs/examples/knn-road.png) |

The last three images are PNG responses from the same Flask endpoint the editor uses. [Reproduce them with demo.py](#reproduce-the-results).

## Run locally

Use 64-bit Python 3.11–3.14. The tested setup used Python 3.14.6, Flask 3.1.3, NumPy 2.6.0 and Pillow 12.3.0. The first install needs internet access. After setup, processing runs locally without a database, API key or external image service.

Download and extract the ZIP from **Code → Download ZIP**, or clone the repository.

```sh
git clone https://github.com/KhaledOsama0/DIP_final_project.git
cd DIP_final_project
```

### Windows

Double-click [Run_PixelLab.bat](Run_PixelLab.bat) in the extracted folder. It creates a virtual environment if needed, installs missing dependencies and opens a browser on an available port. If no tab opens, use the address printed in the console. Leave that window open while editing. Press **Ctrl+C** there to stop.

For manual setup in PowerShell, run these commands from the project root.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

### macOS and Linux

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

Manual startup uses [127.0.0.1:5000](http://127.0.0.1:5000) by default. The double-click launcher uses a free port that can change between sessions. The GitHub repository contains the source. Start Flask locally to run the editor.

## Using the editor

1. **Open an image.** Start with the sample or drop a JPG or PNG onto the page. The sample starts with a grayscale result. A new upload starts with two copies of the normalized image.
2. **Choose a goal.** Select a tile, choose a method if offered, adjust the sliders and press **Apply filter**. Changing a setting alone keeps the previous result visible.
3. **Choose the input.** With **Stack filters** off, the next operation starts from the original. With it on, the displayed result becomes the next input. Applying **Add noise** turns stacking on automatically.
4. **Inspect the result.** Drag the divider in **Compare** or expand either image. Hover over a histogram to read counts at an intensity. Each plot scales to its own highest bin, so equal bar heights across two plots may mean different counts.
5. **Navigate and export.** **Undo** (Ctrl+Z) and **Redo** (Ctrl+Y) move through the last ten results. **Reset** selects the original and turns stacking off. A new edit after undo replaces later results. **Download result** saves the displayed result as a full-resolution PNG. Save before replacing an image or refreshing the page.

## Three experiments

### 1. How does a threshold change the mask?

Load the sample from **Quick guide**, leave stacking off and apply **Binary** twice, first at 128 and then at 200. Pixel values at or above the threshold become white.

| Threshold | White pixels out of 1,572,516 | White area |
| ---: | ---: | ---: |
| 128 | 804,240 | 51.14% |
| 200 | 93,709 | 5.96% |

Raising the threshold removes pixels with grayscale values from 128 through 199. If stacking is on for the second pass, only 0 and 255 remain as inputs and the second threshold leaves that mask unchanged.

### 2. Which pixels should count as the object?

Use **Segment → Color samples (KNN) → Pick object and background**. Click the orange paint, click a background point, then press **Done → Apply filter**. Keep stacking off for both trials. The coordinates below are percentages from the top-left, in `(x, y)` order.

| Background on the sea at (25, 37) | Background on the road at (40, 94) |
| :---: | :---: |
| ![Sea sample also classifies much of the road as foreground](docs/examples/knn-sea.png) | ![Road sample excludes most of the road and retains the painted car body](docs/examples/knn-road.png) |
| 616,311 foreground pixels | 204,858 foreground pixels |

Both runs use `k = 5` and the same paint sample at `(28, 61)`. The classifier compares colors. In the first run much of the pavement votes for the paint class. Changing only the negative examples excludes most of the road. The windows and tires can still be missed. These counts measure selected area. Measuring accuracy would require a labeled reference mask.

### 3. Why does the order of filters matter?

Start with **Reset**, enable **Stack filters**, apply **Brightness** at +30 and then **Binary** at 128. Reset and repeat with stacking enabled in the reverse order. For a grayscale pixel of 110 the two paths give different results.

| Order | Intermediate value | Final value |
| --- | ---: | ---: |
| Brightness → Binary | 140 | 255 |
| Binary → Brightness | 0 | 30 |

On the sample, reversing these steps changes **768,276 pixels**. Thresholding loses the original brightness levels.

For a noise-removal demonstration, reset, apply **Add noise** at 5% and then **Denoise → Median** at 3 × 3. Undo once to see the noisy input. Random locations change on each run.

### Reproduce the results

[demo.py](demo.py) sends the bundled photo through Flask's test client. It checks both threshold masks against the grayscale array, prints the counts and compares filter order. No running server is needed. The optional export writes four PNG files, replacing files of the same names in the chosen output directory.

```powershell
.\.venv\Scripts\python.exe demo.py
.\.venv\Scripts\python.exe demo.py --export tmp/examples
```

On macOS or Linux, use `.venv/bin/python demo.py --export tmp/examples`. Exact mouse clicks can select slightly different patches. The script fixes the coordinates.

## Filter reference

The 12 tiles cover 11 processing goals and an extra noise generator. Several tiles share the same method, yielding **18 distinct processing operations**. The table uses the web defaults in [catalog.py](catalog.py). Direct calls to some functions in [filters.py](filters.py) have different default cutoffs.

| UI control | Operation ID | Function | Web parameters and defaults |
| --- | --- | --- | --- |
| Grayscale | `grayscale` | `grayscale` | `intensity=100`, range 0–100% |
| Binary | `binary` | `threshold` | `level=128`, range 0–255 |
| Brightness | `brightness` | `brightness` | `bias=30`, range −255 to 255 |
| Contrast → Stretching | `stretch` | `contrast_stretch` | Per-channel minimum and maximum |
| Contrast → Equalization | `equalize` | `equalize_histogram` | Cumulative grayscale histogram |
| Gamma | `gamma` | `gamma_correction` | `gamma=0.7`, range 0.1–3 in steps of 0.1 |
| Denoise → Median | `median` | `median_filter` | `size=3`, odd values 3–9 |
| Denoise or Blur → Average | `average` | `average_filter` | `size=3`, odd values 3–9 |
| Blur or Frequency → Gaussian low-pass | `gaussian_low` | `gaussian_low_pass` | `cutoff=5` |
| Blur → Butterworth low-pass | `butterworth_low` | `butterworth_low_pass` | `cutoff=5`, `order=2` |
| Edges → Sobel | `sobel` | `sobel` | Gradient magnitude |
| Edges → Laplacian | `laplacian` | `laplacian` | Absolute second derivative response |
| Sharpen | `sharpen` | `sharpen` | `amount=1.5` in 0.1–4, `cutoff=5`, `order=2` |
| Frequency → Ideal low-pass | `ideal_low` | `ideal_low_pass` | `cutoff=5` |
| Frequency → Ideal high-pass | `ideal_high` | `ideal_high_pass` | `cutoff=5` |
| Frequency → Gaussian high-pass | `gaussian_high` | `gaussian_high_pass` | `cutoff=5` |
| Segment → Edges and hole filling | `edge_segment` | `edge_segmentation` | `level=90`, range 1–255 |
| Segment → Color samples | `knn` | `knn_segmentation` | Odd `k=5` in 1–9, object (50, 55), background (15, 15) |
| Add noise | `noise` | `add_noise` | `percent=5`, range 1–50% |

Every cutoff slider spans 1–50 cycles per 100 pixels. Butterworth order spans 1–5. KNN accepts `obj_x`, `obj_y`, `bg_x` and `bg_y` as percentages from 0 to 100 in steps of 0.01.

## How the algorithms work

### Intensity and contrast

- **Grayscale** uses `Y = 0.299R + 0.587G + 0.114B`. At full intensity it returns one channel. Partial intensity blends RGB with the same gray value in all three channels. Binary, edge detection and edge-based segmentation convert RGB to gray automatically.
- **Brightness** adds a signed offset. **Gamma** uses `255 × (x / 255)^γ`. Exponents below one brighten midtones, and exponents above one darken them. `to_byte` rounds, clips to 0–255 and casts to `uint8`.
- **Stretching** maps each nonconstant channel's endpoints to 0 and 255. **Equalization** computes histogram counts and a cumulative distribution. A lookup table maps level `i` to `255 × (CDF[i] − CDF_min) / (N − CDF_min)`. Constant luminance is left unchanged. On RGB input the same brightness change is added to each channel, subject to clipping.

### Neighborhoods and edges

- The code repeats border pixels and handles channels independently for the average and median. The average sums shifted arrays. The median uses `partition` to find the middle value for each neighborhood in strips of 32 rows. A single outlier can pull the mean away from its neighbors while leaving the median unchanged.
- Salt and pepper noise uses one random draw per pixel. At 5% density the probabilities of forcing black and white are 2.5% each. All color channels of the affected pixel change together.
- Sobel applies two 3 × 3 masks and computes `sqrt(Gx² + Gy²)`. The Laplacian uses four direct neighbors with a center weight of −4. Both outputs are rounded and clipped for display.

### Frequency filters

Each channel passes through `fft2`, multiplication by a radial mask and the real part of `ifft2`. The mask and spectrum share unshifted indexing, with the constant component at `[0, 0]`. Let `D` be radial frequency, `c` the cutoff and `n` the order.

| Low-pass mask | Transfer function | Effect |
| --- | --- | --- |
| Ideal | 1 where `D ≤ c`, otherwise 0 | Sharp separation can cause ringing |
| Gaussian | `exp(−D² / (2c²))` | Smooth transition |
| Butterworth | `1 / (1 + (D² / c²)^n)` | Higher order makes the transition steeper |

The high-pass mask is `1 − low_pass`. Standalone high-pass views show the absolute spatial response. Sharpening adds the **signed** Butterworth detail multiplied by the strength to the input before clipping. FFT filtering assumes periodic boundaries, which can create artifacts near opposite image edges.

### Segmentation

**Edge-based segmentation** thresholds the Sobel output, then closes small gaps by dilation followed by erosion. A four-connected flood fill starts outside the image. The final mask combines the boundary with background pixels unreachable from outside. Large gaps let the fill enter the object.

**KNN** takes nine labeled colors from a 3 × 3 patch around each of two clicks. It ranks the 18 samples by squared Euclidean distance to each pixel and uses a majority vote among the nearest `k`. The code processes up to 32,768 pixels per batch. Grayscale input uses one intensity feature. The classifier has no concept of object shape or position.

## From click to pixel

```mermaid
sequenceDiagram
    participant UI as Browser
    participant Web as Flask
    participant Ops as NumPy filters
    UI->>Web: GET /
    Web-->>UI: HTML with goals, methods and slider ranges
    UI->>Web: POST /api/process with image, operation and parameters
    Web->>Web: Decode image and validate settings
    Web->>Ops: Call the registered function on an array
    Ops-->>Web: uint8 result
    Web-->>UI: PNG and X-Color-Mode
    UI->>UI: Display, count pixels and update history
```

| File | Where to start reading |
| --- | --- |
| [app.py](app.py) | `home` renders the editor. `read_image` decodes input, `parameters` checks ranges and steps, and `process` dispatches one operation. |
| [catalog.py](catalog.py) | `GROUPS` controls the tiles. `OPERATIONS` associates IDs with functions, labels and slider specifications. The server and browser share the same definitions. |
| [filters.py](filters.py) | NumPy arrays, masks, neighborhood loops, Fourier transforms and classification. Pillow handles image I/O and orientation in the server. |
| [index.html](templates/index.html) and [icons.html](templates/icons.html) | Jinja templates for the editor, controls and dialogs. |
| [studio.js](static/studio.js) | `inputEntry` chooses the source. `applyFilter` and `processImage` submit it. `showEdit` changes the preview and download link. `countPixels` and `drawChart` build the histograms. |
| [studio.css](static/studio.css) | Responsive comparison layout and controls. |
| [demo.py](demo.py) and [tests](tests) | Reproducible experiments and numerical checks. |

### HTTP example

With the manual server running, send a multipart request from the repository root. Use `curl` on macOS or Linux.

```powershell
curl.exe -f http://127.0.0.1:5000/api/process -F "image=@static/coastal-drive.png" -F "operation=binary" -F "level=128" -o result.png
```

- `image` and `operation` are required. The special operation `open` decodes and normalizes an upload. Each processing request accepts one operation from the table. To chain operations, send the preceding result as the next input.
- A successful request returns `image/png`, `X-Color-Mode` set to `RGB` or `Grayscale`, and `Cache-Control: no-store`. The browser keeps the result as a blob and downloads that same data.
- Invalid inputs, unsupported files and invalid parameter values return HTTP 400 with a JSON error. Oversized images and requests return HTTP 413.

## Tests

Run from the project root on Windows.

```powershell
.\Run_PixelLab.bat --test
```

On macOS or Linux, run `.venv/bin/python -m unittest discover -s tests -v`.

- [test_filters.py](tests/test_filters.py) covers 14 numerical cases, including outliers, constant images, borders, edge responses, Fourier masks, holes and KNN labels.
- [test_app.py](tests/test_app.py) covers five web cases. One loops through the 18 operations plus `open` for both JPEG and PNG, in RGB and grayscale. Other cases cover validation, stacking, orientation, transparency and the page catalog.

## Limits and troubleshooting

| Symptom | What to check |
| --- | --- |
| Windows cannot find Python | Run `python --version` in PowerShell and make sure a supported 64-bit Python is on PATH. |
| Browser cannot connect | Keep the console open and use its printed address. With manual startup, set `$env:PORT = "5050"` before running `app.py` if port 5000 is busy. |
| Import error | Reinstall the packages with the virtual environment's Python and [requirements.txt](requirements.txt). |
| Upload rejected | Use a valid JPEG or PNG, at most 13,000,000 pixels, at most 8,192 pixels per side and at most 48 MiB per entire request. |
| Denoise appears to ignore the noisy image | Enable **Stack filters** and make sure the noisy version is the current result. |
| KNN misses the object | Choose samples away from boundaries and try a background color closer to the unwanted region. |

The server binds to loopback for local use. There is no server-side photo library. Images are decoded to 8-bit RGB or grayscale, transparency is composited on white and only the first frame of an animated PNG is read. The original size label uses the uploaded file's size. The processed image uses PNG size. Large FFTs, median windows and segmentation jobs can take longer.

The [sample photograph](static/coastal-drive.png) was generated with the built-in image generation tool. Its [prompt](SAMPLE_PROMPT.txt) is included. All examples above come from running the project on that photograph.
