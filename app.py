"""PixelLab - local Flask server. Each request processes one image in memory."""

from io import BytesIO
import math
import os

import numpy as np
from flask import Flask, jsonify, render_template, request, send_file
from PIL import Image, ImageOps

from catalog import GROUPS, OPERATIONS

app = Flask(__name__)
# An uploaded JPEG can become a larger PNG when used as input for the next step.
app.config["MAX_CONTENT_LENGTH"] = 48 * 1024 * 1024
MAX_PIXELS = 13_000_000


@app.get("/")
def home():
    methods = {key: dict(name=name, controls=controls)
               for key, (_, name, controls) in OPERATIONS.items()}
    return render_template("index.html", groups=GROUPS, methods=methods)


def read_image(stream):
    """Decode JPEG/PNG, honor camera orientation and normalize to RGB or L."""
    with Image.open(stream, formats=["JPEG", "PNG"]) as image:
        if image.width * image.height > MAX_PIXELS or max(image.size) > 8192:
            raise OverflowError
        image = ImageOps.exif_transpose(image)
        if image.mode == "I;16":
            return (np.asarray(image) // 257).astype(np.uint8)
        if "A" in image.getbands() or "transparency" in image.info:
            # Flatten transparency on white before processing.
            rgba = image.convert("RGBA")
            base = Image.new("RGB", image.size, "white")
            base.paste(rgba, mask=rgba.getchannel("A"))
            return np.asarray(base)
        if image.mode in ("L", "1"):
            return np.asarray(image.convert("L"))
        return np.asarray(image.convert("RGB"))


def parameters(controls, form):
    values = {}
    for key, spec in controls.items():
        value = float(form.get(key, spec["default"]))
        if not math.isfinite(value) or not spec["min"] <= value <= spec["max"]:
            raise ValueError
        steps = (value - spec["min"]) / spec["step"]
        if abs(steps - round(steps)) > 1e-6:
            raise ValueError
        values[key] = int(value) if isinstance(spec["step"], int) else value
    return values


@app.errorhandler(413)
def too_large(_):
    return jsonify(error="Choose a smaller file. The request limit is 48 MB."), 413


@app.post("/api/process")
def process():
    upload = request.files.get("image")
    key = request.form.get("operation")
    if upload is None:
        return jsonify(error="Select a JPG or PNG image first."), 400
    if key != "open" and key not in OPERATIONS:
        return jsonify(error="Choose a valid filter."), 400
    try:
        img = read_image(upload.stream)
    except (OverflowError, Image.DecompressionBombError):
        return jsonify(error="Use an image up to 13 megapixels and 8192 px per side."), 413
    except (OSError, ValueError, SyntaxError):
        return jsonify(error="This file could not be read. Try a valid JPG or PNG."), 400

    if key != "open":
        function, _, controls = OPERATIONS[key]
        try:
            values = parameters(controls, request.form)
        except ValueError:
            return jsonify(error="Check the filter settings and try again."), 400
        img = function(img, **values)

    output = BytesIO()
    Image.fromarray(img).save(output, format="PNG", compress_level=2)
    output.seek(0)
    response = send_file(output, mimetype="image/png", download_name="result.png")
    response.headers["X-Color-Mode"] = "RGB" if img.ndim == 3 else "Grayscale"
    response.headers["Cache-Control"] = "no-store"
    return response


if __name__ == "__main__":
    import sys

    if "--open" in sys.argv:
        import webbrowser
        from werkzeug.serving import make_server

        # Ask Windows for a free port, then open the browser after binding.
        with make_server("127.0.0.1", 0, app, threaded=True) as server:
            url = f"http://127.0.0.1:{server.server_port}/"
            print(f"PixelLab is running at {url}\nPress Ctrl+C to stop.", flush=True)
            webbrowser.open(url)
            server.serve_forever()
    else:
        app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=False)
