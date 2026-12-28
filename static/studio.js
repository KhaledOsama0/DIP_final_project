"use strict";

const $ = selector => document.querySelector(selector);
const all = selector => document.querySelectorAll(selector);
const { groups, methods } = JSON.parse($("#catalog").textContent);
const samplePath = $("#original-img").src;
const historyLimit = 10;
let edits = [];
let index = 0;
let busy = false;
let selected = groups[0];
let points = {};
let notification;

function notify(text) {
  clearTimeout(notification);
  $(".toast").textContent = text;
  $(".toast").hidden = false;
  notification = setTimeout(() => $(".toast").hidden = true, 4000);
}

function updateButtons() {
  const unavailable = busy || !edits.length;
  $("#upload-btn").disabled = busy;
  $("#restore-sample").disabled = busy;
  $("#apply-btn").disabled = unavailable;
  $("#apply-btn span").textContent = busy ? "Processing…" : "Apply filter";
  $("#undo-btn").disabled = unavailable || index === 0;
  $("#redo-btn").disabled = unavailable || index + 1 >= edits.length;
  $("#reset-btn").disabled = unavailable || index === 0;
  $("#compare-btn").disabled = unavailable;
  $("#download-link").setAttribute("aria-disabled", String(unavailable));
  $("#pick-btn").disabled = unavailable;
  $("#stack").disabled = busy;
  all(".expand").forEach(button => button.disabled = unavailable);
  all(".tile, .settings input, .settings select").forEach(input => input.disabled = busy);
}

async function run(action, loadingOriginal = false) {
  if (busy) return;
  busy = true;
  updateButtons();
  $("#result-card .loader").hidden = false;
  $("#original-card .loader").hidden = !loadingOriginal;
  try {
    await action();
  } catch (error) {
    notify(error.message || "Unable to process the image.");
  } finally {
    busy = false;
    updateButtons();
    all(".loader").forEach(layer => layer.hidden = true);
  }
}

async function processImage(blob, operation, params = {}) {
  const data = new FormData();
  data.set("image", blob, "input");
  data.set("operation", operation);
  for (const [key, value] of Object.entries(params)) data.set(key, value);
  const response = await fetch("/api/process", { method: "POST", body: data });
  if (!response.ok) {
    const info = await response.json().catch(() => ({}));
    throw new Error(info.error || "Processing failed. Try a smaller image.");
  }
  return makeEntry(await response.blob(), response.headers.get("X-Color-Mode"));
}

async function makeEntry(blob, mode) {
  const url = URL.createObjectURL(blob);
  const img = new Image();
  img.src = url;
  try {
    await img.decode();
  } catch {
    URL.revokeObjectURL(url);
    throw new Error("The browser could not decode this image.");
  }
  return { url, blob, mode, size: blob.size, width: img.naturalWidth, height: img.naturalHeight,
           histogram: countPixels(img, mode) };
}

// The histogram is a visualization only. All image edits run in Python.
function countPixels(img, mode) {
  const canvas = document.createElement("canvas");
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  const channels = mode === "RGB" ? 3 : 1;
  const bins = Array.from({ length: channels }, () => new Uint32Array(256));
  // Read strips at native resolution to avoid a second full-size bitmap.
  canvas.width = img.naturalWidth;
  canvas.height = 256;
  for (let y = 0; y < img.naturalHeight; y += canvas.height) {
    const rows = Math.min(canvas.height, img.naturalHeight - y);
    ctx.drawImage(img, 0, -y);
    const data = ctx.getImageData(0, 0, canvas.width, rows).data;
    for (let i = 0; i < data.length; i += 4) {
      for (let c = 0; c < channels; c++) bins[c][data[i + c]]++;
    }
  }
  return bins;
}

function drawChart(key, bins) {
  const canvas = $("#" + key + "-chart");
  const legend = $("#" + key + "-legend");
  const ctx = canvas.getContext("2d");
  const { width, height } = canvas;
  const maximum = Math.max(...bins.map(channel => Math.max(...channel)));
  const colors = bins.length === 1 ? ["#767b84"] : ["#f05a56", "#25ac78", "#4785ec"];
  ctx.clearRect(0, 0, width, height);
  legend.replaceChildren();
  bins.forEach((channel, c) => {
    const label = document.createElement("span");
    label.style.setProperty("--color", colors[c]);
    label.textContent = bins.length === 1 ? "Gray" : "RGB"[c];
    legend.append(label);
    ctx.beginPath();
    ctx.moveTo(0, height);
    channel.forEach((n, i) => {
      const y = height - (height - 5) * n / maximum;
      ctx.lineTo(i * 4, y);
      ctx.lineTo(i * 4 + 4, y);
    });
    ctx.lineTo(width, height);
    ctx.fillStyle = colors[c] + (bins.length === 1 ? "70" : "4b");
    ctx.strokeStyle = colors[c];
    ctx.lineWidth = 2.7;
    ctx.fill();
    ctx.stroke();
  });
  canvas.onmousemove = event => {
    const tone = Math.min(255, Math.floor(256 * event.offsetX / canvas.clientWidth));
    canvas.title = "Level " + tone + " · " + bins.map((ch, i) =>
      (bins.length === 1 ? "Gray" : "RGB"[i]) + " " + ch[tone].toLocaleString()).join(" / ");
  };
}

function display(key, entry) {
  $("#" + key + "-img").src = entry.url;
  const meta = $("#" + key + "-meta");
  const bytes = entry.size;
  const size = bytes >= 1048576 ? (bytes / 1048576).toFixed(2) + " MB" : Math.ceil(bytes / 1024) + " KB";
  meta.replaceChildren();
  for (const value of [entry.width + " × " + entry.height + " px", entry.mode, size]) {
    const span = document.createElement("span");
    span.textContent = value;
    meta.append(span);
  }
  drawChart(key, entry.histogram);
}

function showEdit(next) {
  index = next;
  const entry = edits[index];
  display("result", entry);
  $("#applied").hidden = !entry.label;
  $("#applied").textContent = entry.label || "";
  $("#applied").title = entry.description || "";
  const name = $("#filename").textContent.replace(/\.[^.]+$/, "");
  $("#download-link").href = entry.url;
  $("#download-link").download = name + "-result.png";
  updateButtons();
}

function release(entries) {
  entries.forEach(entry => URL.revokeObjectURL(entry.url));
}

function loadImage(file) {
  return run(async () => {
    let source, preview;
    if (file) {
      source = await processImage(file, "open");
      source.size = file.size;
    } else {
      const response = await fetch(samplePath);
      if (!response.ok) throw new Error("Sample unavailable. Upload a JPG or PNG.");
      source = await makeEntry(await response.blob(), "RGB");
      preview = await processImage(source.blob, "grayscale");
      preview.label = "Grayscale";
    }
    release(edits);
    edits = preview ? [source, preview] : [source];
    $("#filename").textContent = file ? file.name : "coastal-drive.png";
    $("#filename").title = $("#filename").textContent;
    $("#sample").hidden = Boolean(file);
    $("#stack").checked = false;
    selectGroup(0);
    display("original", source);
    showEdit(edits.length - 1);
  }, Boolean(file));
}

function selectGroup(number) {
  selected = groups[number];
  all(".tile").forEach((tile, i) => tile.setAttribute("aria-pressed", String(i === number)));
  $("#method").replaceChildren();
  for (const id of selected[3]) $("#method").add(new Option(methods[id].name, id));
  $("#method-box").hidden = selected[3].length === 1;
  buildControls();
}

function buildControls() {
  const id = $("#method").value;
  const { controls } = methods[id];
  $("#goal").textContent = selected[2];
  $("#pick-btn").hidden = id !== "knn";
  $("#controls").replaceChildren();
  points = {};
  for (const [key, spec] of Object.entries(controls)) {
    if (!spec.label) {
      points[key] = spec.default;
      continue;
    }
    const row = document.createElement("div");
    row.className = "control";
    const label = document.createElement("label");
    label.textContent = spec.label;
    const output = document.createElement("output");
    const input = document.createElement("input");
    Object.assign(input, { type: "range", id: "range-" + key, name: key, min: spec.min,
                           max: spec.max, step: spec.step, value: spec.default });
    label.htmlFor = input.id;
    output.htmlFor = input.id;
    function update() {
      const n = input.valueAsNumber;
      input.style.setProperty("--progress", 100 * (n - spec.min) / (spec.max - spec.min) + "%");
      output.value = key === "size" ? n + " × " + n : n + spec.unit;
    }
    input.oninput = update;
    update();
    label.append(output);
    row.append(label, input);
    $("#controls").append(row);
  }
}

function inputEntry() {
  return edits[$("#stack").checked ? index : 0];
}

function applyFilter() {
  if (!edits.length) return;
  return run(async () => {
    const key = $("#method").value;
    const params = { ...points };
    all("#controls input").forEach(input => params[input.name] = input.value);
    const result = await processImage(inputEntry().blob, key, params);
    result.label = selected[1];
    result.description = methods[key].name + " · " + Object.entries(params)
      .map(([k, v]) => k + "=" + v).join(", ");
    release(edits.splice(index + 1));
    edits.push(result);
    // Keep the original even when trimming old undo entries.
    if (edits.length > historyLimit + 1) release(edits.splice(1, 1));
    showEdit(edits.length - 1);
    if (key === "noise") {
      $("#stack").checked = true;
      notify("Stack filters is on. Try Denoise on the noisy result.");
    }
  });
}

// Expanded view, draggable comparison and labeled KNN sample points.
let activeSpot = "obj";
let draft;
function chooseSpot(spot) {
  activeSpot = spot;
  all("[data-spot]").forEach(button =>
    button.setAttribute("aria-pressed", String(button.dataset.spot === spot)));
  for (const name of ["obj", "bg"]) {
    const marker = $("#" + name + "-mark");
    marker.style.left = draft[name + "_x"] + "%";
    marker.style.top = draft[name + "_y"] + "%";
  }
}

function openViewer(mode) {
  const picking = mode === "pick";
  const entry = picking ? inputEntry() : edits[mode === "original" ? 0 : index];
  $("#viewer").style.setProperty("--ratio", entry.width / entry.height);
  $("#viewer-title").textContent = { original: "Original", result: "Result",
    compare: "Compare", pick: "Pick samples" }[mode];
  $("#view-image").src = entry.url;
  $("#split").hidden = mode !== "compare";
  $("#points").hidden = $("#pick-tools").hidden = $("#pick-hint").hidden = !picking;
  if (mode === "compare") {
    $("#overlay").src = edits[0].url;
    $("#wipe").value = 50;
    $("#wipe").oninput();
  }
  if (picking) {
    draft = { ...points };
    chooseSpot("obj");
  }
  $("#viewer").showModal();
}

$("#points").onclick = event => {
  const box = $("#points").getBoundingClientRect();
  draft[activeSpot + "_x"] = +(100 * (event.clientX - box.left) / box.width).toFixed(2);
  draft[activeSpot + "_y"] = +(100 * (event.clientY - box.top) / box.height).toFixed(2);
  chooseSpot(activeSpot === "obj" ? "bg" : "obj");
};
all("[data-spot]").forEach(button => button.onclick = () => chooseSpot(button.dataset.spot));
$("#done-btn").onclick = () => { points = draft; $("#viewer").close(); };
$("#wipe").oninput = () => $("#split").style.setProperty("--split", $("#wipe").value + "%");
$("#pick-btn").onclick = () => openViewer("pick");
$("#compare-btn").onclick = () => openViewer("compare");
all(".expand").forEach(button => button.onclick = () => openViewer(button.dataset.open));
$("#guide-btn").onclick = () => $("#guide").showModal();
all(".close").forEach(button => button.onclick = () => button.closest("dialog").close());
$("#restore-sample").onclick = () => { $("#guide").close(); loadImage(); };

all(".tile").forEach(button => button.onclick = () => selectGroup(+button.dataset.group));
$("#method").onchange = buildControls;
$("#apply-btn").onclick = applyFilter;
$("#undo-btn").onclick = () => showEdit(index - 1);
$("#redo-btn").onclick = () => showEdit(index + 1);
$("#reset-btn").onclick = () => {
  $("#stack").checked = false;
  showEdit(0);
};
$("#download-link").onclick = event => {
  if (busy || !edits.length) event.preventDefault();
};
$("#upload-btn").onclick = () => $("#file").click();
$("#file").onchange = () => {
  if ($("#file").files.length) loadImage($("#file").files[0]);
  $("#file").value = "";
};

document.addEventListener("keydown", event => {
  if (busy || $("dialog[open]") || !(event.ctrlKey || event.metaKey)) return;
  const key = event.key.toLowerCase();
  if (key !== "z" && key !== "y") return;
  event.preventDefault();
  $(key === "y" || event.shiftKey ? "#redo-btn" : "#undo-btn").click();
});
document.addEventListener("dragover", event => {
  event.preventDefault();
  if (!busy && !$("dialog[open]") && event.dataTransfer.types.includes("Files")) $("#drop").hidden = false;
});
document.addEventListener("dragleave", event => {
  if (!event.relatedTarget) $("#drop").hidden = true;
});
document.addEventListener("drop", event => {
  event.preventDefault();
  $("#drop").hidden = true;
  if (!$("dialog[open]") && event.dataTransfer.files.length) loadImage(event.dataTransfer.files[0]);
});

selectGroup(0);
loadImage();
