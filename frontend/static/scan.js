(() => {
  const DETECTOR_FORMATS = [
    "ean_13",
    "ean_8",
    "upc_a",
    "upc_e",
    "qr_code",
    "data_matrix",
    "aztec",
    "pdf417",
    "code_128",
    "code_39",
    "codabar",
    "itf",
  ];

  const ZXING_ALL = [
    "EAN_13",
    "EAN_8",
    "UPC_A",
    "UPC_E",
    "QR_CODE",
    "DATA_MATRIX",
    "AZTEC",
    "PDF_417",
    "CODE_128",
    "CODE_39",
    "CODABAR",
    "ITF",
    "RSS_14",
    "RSS_EXPANDED",
  ];

  const ZXING_EAN = ["EAN_13", "EAN_8", "UPC_A", "UPC_E"];

  const video = document.getElementById("scan-video");
  const videoWrap = document.getElementById("video-wrap");
  const cameraButton = document.getElementById("camera-button");
  const readFrame = document.getElementById("read-frame");
  const photoButton = document.getElementById("photo-button");
  const photoInput = document.getElementById("photo-input");
  const cameraSelect = document.getElementById("camera-select");
  const scanError = document.getElementById("scan-error");
  const scanStatus = document.getElementById("scan-status");
  const secureWarning = document.getElementById("secure-warning");
  const lastMeta = document.getElementById("last-meta");
  const lastText = document.getElementById("last-text");
  const lastRaw = document.getElementById("last-raw");
  const lastParts = document.getElementById("last-parts");
  const logEl = document.getElementById("scan-log");
  const logCount = document.getElementById("log-count");
  const downloadLog = document.getElementById("download-log");
  const clearLog = document.getElementById("clear-log");

  const scans = [];
  const lastSeen = new Map();
  let cameraOn = false;
  let mediaStream = null;
  let detectTimer = null;
  let detecting = false;
  let zxingLiveReader = null;
  let detector = null;
  let selectedScanId = null;
  let audioCtx = null;
  const frameCanvas = document.createElement("canvas");
  const frameCtx = frameCanvas.getContext("2d", { willReadFrequently: true });

  if (!window.isSecureContext) {
    secureWarning.hidden = false;
  }

  function mode() {
    const checked = document.querySelector("input[name='scan-mode']:checked");
    return checked ? checked.value : "ean";
  }

  function setError(message) {
    scanError.hidden = !message;
    scanError.textContent = message || "";
  }

  function setStatus(message) {
    if (scanStatus) {
      scanStatus.textContent = message || "";
    }
  }

  function unlockAudio() {
    try {
      audioCtx = audioCtx || new AudioContext();
      if (audioCtx.state === "suspended") {
        audioCtx.resume();
      }
    } catch (_error) {
      // ignore
    }
  }

  function zxingFormatName(format) {
    if (window.ZXing && ZXing.BarcodeFormat) {
      const match = Object.entries(ZXing.BarcodeFormat).find(([, id]) => id === format);
      if (match) {
        return match[0];
      }
    }
    return String(format || "unknown");
  }

  function formatName(value) {
    const raw = (typeof value === "number" ? zxingFormatName(value) : String(value || "unknown"))
      .replace(/-/g, "_")
      .toLowerCase();
    const pretty = {
      ean_13: "EAN-13",
      ean_8: "EAN-8",
      upc_a: "UPC-A",
      upc_e: "UPC-E",
      isbn: "ISBN",
      qr_code: "QR",
      data_matrix: "Data Matrix",
      aztec: "Aztec",
      pdf_417: "PDF417",
      code_128: "Code 128",
      code_39: "Code 39",
      code_93: "Code 93",
      codabar: "Codabar",
      itf: "ITF",
      rss_14: "GS1 DataBar",
      rss_expanded: "GS1 DataBar Expanded",
    };
    return pretty[raw] || raw.replace(/_/g, " ");
  }

  function isEanFormat(format) {
    const name = formatName(format).toUpperCase();
    return name.startsWith("EAN") || name.startsWith("UPC") || name === "ISBN";
  }

  function allowedFormat(format) {
    return mode() === "all" || isEanFormat(format);
  }

  function toHex(bytes) {
    if (!bytes) {
      return "";
    }
    return Array.from(bytes)
      .map((b) => b.toString(16).padStart(2, "0"))
      .join(" ");
  }

  function utf8Bytes(text) {
    return new TextEncoder().encode(text);
  }

  function gtinInfo(text) {
    const digits = String(text || "").replace(/\D/g, "");
    if (![8, 12, 13, 14].includes(digits.length)) {
      return null;
    }
    const body = digits.slice(0, -1);
    const check = Number(digits.slice(-1));
    let sum = 0;
    const chars = body.split("").reverse();
    chars.forEach((ch, index) => {
      const n = Number(ch);
      sum += index % 2 === 0 ? n * 3 : n;
    });
    const expected = (10 - (sum % 10)) % 10;
    const prefix3 = digits.padStart(14, "0").slice(1, 4);
    return {
      digits,
      length: digits.length,
      checksumOk: expected === check,
      expectedCheckDigit: expected,
      gs1Prefix: prefix3,
    };
  }

  function payloadParts(text) {
    const value = String(text || "");
    const parts = [];
    if (value.includes("&")) {
      value.split("&").forEach((part, index) => {
        parts.push({ index, value: part });
      });
    }
    if (value.includes("\u001d")) {
      value.split("\u001d").forEach((part, index) => {
        if (part) {
          parts.push({ index, gs1Element: part });
        }
      });
    }
    try {
      if (/^https?:\/\//i.test(value)) {
        const url = new URL(value);
        parts.push({
          url: {
            host: url.host,
            path: url.pathname,
            query: Object.fromEntries(url.searchParams.entries()),
          },
        });
      }
    } catch (_error) {
      // not a URL
    }
    return parts;
  }

  function metadataFromZxing(result) {
    const out = {};
    if (!result || typeof result.getResultMetadata !== "function") {
      return out;
    }
    const meta = result.getResultMetadata();
    if (!meta) {
      return out;
    }
    const names = {};
    if (window.ZXing && ZXing.ResultMetadataType) {
      Object.entries(ZXing.ResultMetadataType).forEach(([name, id]) => {
        names[id] = name;
      });
    }
    const iterable = typeof meta.entries === "function" ? meta.entries() : [];
    for (const [key, value] of iterable) {
      const label = names[key] || String(key);
      if (Array.isArray(value)) {
        out[label] = value.map((item) => {
          if (item && item.length != null && typeof item !== "string") {
            return toHex(item);
          }
          return item;
        });
      } else if (value && value.length != null && typeof value !== "string") {
        out[label] = toHex(value);
      } else {
        out[label] = value;
      }
    }
    return out;
  }

  function buildRecord({ engine, format, text, rawBytes, metadata, corners, boundingBox }) {
    const bytes = rawBytes && rawBytes.length ? Array.from(rawBytes) : Array.from(utf8Bytes(text));
    return {
      id: `${Date.now()}-${scans.length}`,
      at: new Date().toISOString(),
      engine,
      format: formatName(format),
      formatRaw: String(format),
      text: String(text),
      textLength: String(text).length,
      hex: toHex(bytes),
      metadata: metadata || {},
      corners: corners || null,
      boundingBox: boundingBox || null,
      gtin: gtinInfo(text),
      payloadParts: payloadParts(text),
    };
  }

  function partLabel(part, index) {
    if (part && Object.prototype.hasOwnProperty.call(part, "value")) {
      return String(index + 1);
    }
    if (part && part.gs1Element) {
      return "GS1";
    }
    if (part && part.url) {
      return "URL";
    }
    return String(index + 1);
  }

  function partValue(part) {
    if (!part) {
      return "";
    }
    if (Object.prototype.hasOwnProperty.call(part, "value")) {
      return String(part.value);
    }
    if (part.gs1Element) {
      return String(part.gs1Element);
    }
    if (part.url) {
      return JSON.stringify(part.url);
    }
    return JSON.stringify(part);
  }

  function renderParts(record) {
    lastParts.replaceChildren();
    const parts = record.payloadParts || [];
    lastParts.hidden = parts.length === 0;
    parts.forEach((part, index) => {
      const row = document.createElement("div");
      row.className = "d-flex gap-2 small mb-1";
      const label = document.createElement("span");
      label.className = "text-muted";
      label.textContent = partLabel(part, index);
      const value = document.createElement("code");
      value.className = "scan-value";
      value.textContent = partValue(part);
      row.append(label, value);
      lastParts.append(row);
    });
  }

  function showRecord(record) {
    selectedScanId = record.id;
    lastMeta.textContent = `${record.format} · ${new Date(record.at).toLocaleTimeString()}`;
    lastText.textContent = record.text;
    renderParts(record);
    lastRaw.textContent = JSON.stringify(
      {
        engine: record.engine,
        format: record.format,
        formatRaw: record.formatRaw,
        text: record.text,
        textLength: record.textLength,
        hex: record.hex,
        gtin: record.gtin,
        payloadParts: record.payloadParts,
        metadata: record.metadata,
        corners: record.corners,
        boundingBox: record.boundingBox,
        at: record.at,
      },
      null,
      2
    );
    renderLog();
  }

  function renderLog() {
    logCount.textContent = String(scans.length);
    downloadLog.disabled = scans.length === 0;
    clearLog.disabled = scans.length === 0;
    logEl.replaceChildren();
    scans.forEach((record) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "list-group-item list-group-item-action scan-history-item";
      if (record.id === selectedScanId) {
        button.classList.add("is-selected");
      }
      const top = document.createElement("div");
      top.className = "d-flex justify-content-between gap-2";
      const format = document.createElement("strong");
      format.textContent = record.format;
      const time = document.createElement("span");
      time.className = "text-muted small";
      time.textContent = new Date(record.at).toLocaleTimeString();
      top.append(format, time);
      const value = document.createElement("div");
      value.className = "scan-value small mt-1";
      value.textContent = record.text;
      button.append(top, value);
      button.addEventListener("click", () => showRecord(record));
      logEl.append(button);
    });
  }

  function beep() {
    try {
      unlockAudio();
      if (!audioCtx) {
        return;
      }
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      osc.frequency.value = 880;
      gain.gain.value = 0.04;
      osc.connect(gain);
      gain.connect(audioCtx.destination);
      osc.start();
      osc.stop(audioCtx.currentTime + 0.08);
    } catch (_error) {
      // ignore
    }
  }

  function recordScan(partial) {
    if (!partial || partial.text == null || partial.text === "") {
      return;
    }
    if (!allowedFormat(partial.format)) {
      return;
    }
    const key = `${mode()}|${formatName(partial.format).toLowerCase()}|${partial.text}`;
    const now = Date.now();
    const previous = lastSeen.get(key);
    if (previous && now - previous < 1500) {
      return;
    }
    lastSeen.set(key, now);
    const record = buildRecord(partial);
    scans.unshift(record);
    beep();
    showRecord(record);
    setStatus(`Read ${record.format}`);
  }

  async function supportedDetectorFormats() {
    if (!("BarcodeDetector" in window)) {
      return [];
    }
    if (typeof BarcodeDetector.getSupportedFormats !== "function") {
      return DETECTOR_FORMATS;
    }
    const supported = await BarcodeDetector.getSupportedFormats();
    return DETECTOR_FORMATS.filter((format) => supported.includes(format));
  }

  async function ensureDetector() {
    let formats = await supportedDetectorFormats();
    if (mode() === "ean") {
      formats = formats.filter((format) => ["ean_13", "ean_8", "upc_a", "upc_e"].includes(format));
    }
    if (!formats.length) {
      detector = null;
      return [];
    }
    detector = new BarcodeDetector({ formats });
    return formats;
  }

  function boundingFromBox(box) {
    if (!box) {
      return null;
    }
    return {
      x: box.x,
      y: box.y,
      width: box.width,
      height: box.height,
    };
  }

  async function detectFromSource(source, engine) {
    if (detector) {
      const codes = await detector.detect(source);
      codes.forEach((code) => {
        recordScan({
          engine,
          format: code.format,
          text: code.rawValue,
          corners: code.cornerPoints,
          boundingBox: boundingFromBox(code.boundingBox),
        });
      });
      return codes.length > 0;
    }
    return false;
  }

  async function detectWithZxingImage(image) {
    if (!window.ZXing) {
      return false;
    }
    const hints = new Map();
    const formats = mode() === "ean" ? ZXING_EAN : ZXING_ALL;
    hints.set(
      ZXing.DecodeHintType.POSSIBLE_FORMATS,
      formats.map((name) => ZXing.BarcodeFormat[name]).filter(Boolean)
    );
    hints.set(ZXing.DecodeHintType.TRY_HARDER, true);
    const reader = new ZXing.BrowserMultiFormatReader(hints);
    try {
      const result = await reader.decodeFromImageElement(image);
      if (result) {
        recordScan({
          engine: "zxing",
          format: result.getBarcodeFormat(),
          text: result.getText(),
          rawBytes: result.getRawBytes && result.getRawBytes(),
          metadata: metadataFromZxing(result),
        });
        return true;
      }
    } catch (_error) {
      return false;
    } finally {
      reader.reset();
    }
    return false;
  }

  function makeZxingReader(tryHarder) {
    if (!window.ZXing) {
      return null;
    }
    const hints = new Map();
    const formats = mode() === "ean" ? ZXING_EAN : ZXING_ALL;
    hints.set(
      ZXing.DecodeHintType.POSSIBLE_FORMATS,
      formats.map((name) => ZXing.BarcodeFormat[name]).filter(Boolean)
    );
    if (tryHarder) {
      hints.set(ZXing.DecodeHintType.TRY_HARDER, true);
    }
    return new ZXing.BrowserMultiFormatReader(hints);
  }

  function drawVideoFrame() {
    const width = video.videoWidth;
    const height = video.videoHeight;
    if (!width || !height) {
      return null;
    }
    const scale = width > 960 ? 960 / width : 1;
    frameCanvas.width = Math.round(width * scale);
    frameCanvas.height = Math.round(height * scale);
    frameCtx.drawImage(video, 0, 0, frameCanvas.width, frameCanvas.height);
    return frameCanvas;
  }

  async function detectWithZxingCanvas(canvas) {
    if (!zxingLiveReader) {
      return false;
    }
    try {
      let result = null;
      if (typeof zxingLiveReader.decodeFromCanvas === "function") {
        result = await zxingLiveReader.decodeFromCanvas(canvas);
      } else if (typeof zxingLiveReader.decodeFromImageUrl === "function") {
        result = await zxingLiveReader.decodeFromImageUrl(canvas.toDataURL("image/jpeg", 0.7));
      }
      if (!result) {
        return false;
      }
      recordScan({
        engine: "zxing-live",
        format: result.getBarcodeFormat(),
        text: result.getText(),
        rawBytes: result.getRawBytes && result.getRawBytes(),
        metadata: metadataFromZxing(result),
      });
      return true;
    } catch (_error) {
      return false;
    }
  }

  async function detectFrame() {
    const canvas = drawVideoFrame();
    if (!canvas) {
      return false;
    }
    try {
      if (await detectFromSource(canvas, "barcode-detector")) {
        return true;
      }
    } catch (_error) {
      // try the next engine
    }
    if (typeof createImageBitmap === "function") {
      try {
        const bitmap = await createImageBitmap(canvas);
        try {
          if (await detectFromSource(bitmap, "barcode-detector-bitmap")) {
            return true;
          }
        } finally {
          bitmap.close();
        }
      } catch (_error) {
        // try ZXing
      }
    }
    return detectWithZxingCanvas(canvas);
  }

  async function loopDetect() {
    if (detecting || !cameraOn || video.readyState < 2) {
      return;
    }
    detecting = true;
    try {
      await detectFrame();
    } catch (_error) {
      // keep looping
    } finally {
      detecting = false;
    }
  }

  function stopZxing() {
    if (zxingLiveReader) {
      try {
        zxingLiveReader.reset();
      } catch (_error) {
        // ignore
      }
      zxingLiveReader = null;
    }
  }

  async function listCameras(preferredId) {
    const devices = await navigator.mediaDevices.enumerateDevices();
    const cameras = devices.filter((device) => device.kind === "videoinput");
    cameraSelect.replaceChildren();
    cameras.forEach((device, index) => {
      const option = document.createElement("option");
      option.value = device.deviceId;
      option.textContent = device.label || `Camera ${index + 1}`;
      cameraSelect.append(option);
    });
    if (preferredId && cameras.some((device) => device.deviceId === preferredId)) {
      cameraSelect.value = preferredId;
    } else {
      const back = cameras.find((device) => /back|rear|environment/i.test(device.label));
      if (back) {
        cameraSelect.value = back.deviceId;
      }
    }
    cameraSelect.hidden = cameras.length < 2;
    return cameras;
  }

  async function stopCamera() {
    cameraOn = false;
    detecting = false;
    if (detectTimer) {
      clearInterval(detectTimer);
      detectTimer = null;
    }
    stopZxing();
    if (mediaStream) {
      mediaStream.getTracks().forEach((track) => track.stop());
      mediaStream = null;
    }
    video.srcObject = null;
    videoWrap.classList.add("is-idle");
    cameraButton.textContent = "Start camera";
    if (readFrame) {
      readFrame.disabled = true;
    }
    setStatus("");
  }

  async function startCamera() {
    setError("");
    unlockAudio();
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setError("This browser cannot open a camera.");
      return;
    }
    await stopCamera();
    const preferredId = cameraSelect.value || undefined;
    try {
      const constraints = {
        audio: false,
        video: preferredId
          ? {
              deviceId: { exact: preferredId },
              width: { ideal: 1280 },
              height: { ideal: 720 },
              facingMode: { ideal: "environment" },
            }
          : {
              facingMode: { ideal: "environment" },
              width: { ideal: 1280 },
              height: { ideal: 720 },
            },
      };
      mediaStream = await navigator.mediaDevices.getUserMedia(constraints);
      video.srcObject = mediaStream;
      video.setAttribute("playsinline", "true");
      video.muted = true;
      await video.play();
      await listCameras(preferredId);
      cameraOn = true;
      videoWrap.classList.remove("is-idle");
      cameraButton.textContent = "Stop camera";
      if (readFrame) {
        readFrame.disabled = false;
      }

      const formats = await ensureDetector();
      zxingLiveReader = makeZxingReader(false);
      if (!formats.length && !zxingLiveReader) {
        throw new Error("No barcode engine is available in this browser.");
      }
      setStatus(mode() === "ean" ? "Looking for EAN bars…" : "Looking for a barcode…");
      detectTimer = setInterval(loopDetect, 200);
    } catch (error) {
      await stopCamera();
      if (error && error.name === "NotAllowedError") {
        setError("Camera permission was denied.");
        return;
      }
      if (!window.isSecureContext) {
        setError("Camera is blocked on HTTP. Open https://sainath.local:8443/scan");
        return;
      }
      setError(error.message || "Could not start the camera.");
    }
  }

  cameraButton.addEventListener("click", () => {
    if (cameraOn) {
      stopCamera();
    } else {
      startCamera();
    }
  });

  if (readFrame) {
    readFrame.addEventListener("click", async () => {
      if (!cameraOn) {
        return;
      }
      setError("");
      setStatus("Reading this frame…");
      const found = await detectFrame();
      if (!found) {
        setError("No barcode in this frame. Move closer and try again.");
        setStatus(mode() === "ean" ? "Looking for EAN bars…" : "Looking for a barcode…");
      }
    });
  }

  cameraSelect.addEventListener("change", () => {
    if (cameraOn) {
      startCamera();
    }
  });

  document.querySelectorAll("input[name='scan-mode']").forEach((input) => {
    input.addEventListener("change", () => {
      lastSeen.clear();
      if (cameraOn) {
        startCamera();
      }
    });
  });

  async function decodeBlob(blob, enginePrefix) {
    setError("");
    await ensureDetector();
    let found = false;
    if (typeof createImageBitmap === "function") {
      const bitmap = await createImageBitmap(blob);
      try {
        found = (await detectFromSource(bitmap, `${enginePrefix}-bitmap`)) || found;
      } finally {
        bitmap.close();
      }
    }
    const url = URL.createObjectURL(blob);
    const image = new Image();
    image.src = url;
    try {
      await image.decode();
      image.style.position = "fixed";
      image.style.left = "-9999px";
      document.body.append(image);
      found = (await detectFromSource(image, enginePrefix)) || found;
      found = (await detectWithZxingImage(image)) || found;
    } finally {
      image.remove();
      URL.revokeObjectURL(url);
    }
    if (!found) {
      setError("No barcode found in that photo.");
      return;
    }
    const cutoff = Date.now() - 3000;
    const recent = scans.filter((record) => Date.parse(record.at) >= cutoff);
    if (recent.length) {
      showRecord(recent.reduce((best, record) => (
        record.text.length > best.text.length ? record : best
      )));
    }
  }

  photoButton.addEventListener("click", () => photoInput.click());

  window.addEventListener("paste", async (event) => {
    const file = event.clipboardData && [...event.clipboardData.files].find((item) => item.type.startsWith("image/"));
    if (!file) {
      return;
    }
    event.preventDefault();
    try {
      await decodeBlob(file, "paste");
    } catch (error) {
      setError(error.message || "Could not read that photo.");
    }
  });

  photoInput.addEventListener("change", async () => {
    const file = photoInput.files && photoInput.files[0];
    photoInput.value = "";
    if (!file) {
      return;
    }
    try {
      await decodeBlob(file, "barcode-detector-photo");
    } catch (error) {
      setError(error.message || "Could not read that photo.");
    }
  });

  clearLog.addEventListener("click", () => {
    scans.splice(0, scans.length);
    lastSeen.clear();
    selectedScanId = null;
    lastMeta.textContent = "Nothing yet";
    lastText.textContent = "—";
    lastParts.replaceChildren();
    lastParts.hidden = true;
    lastRaw.textContent =
      "Scan a tag to see the full decoder output here: format, raw value, bytes, and any extra fields in the payload.";
    renderLog();
  });

  downloadLog.addEventListener("click", () => {
    const blob = new Blob([JSON.stringify(scans, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `scan-log-${new Date().toISOString().slice(0, 19).replace(/[:T]/g, "-")}.json`;
    link.click();
    URL.revokeObjectURL(url);
  });
})();
