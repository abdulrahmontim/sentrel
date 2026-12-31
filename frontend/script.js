const WS_URL = "ws://localhost:8000/stream/ws";
const CONFIG_URL = "http://localhost:8000/stream/config";
const MAX_FPS = 30;

// The video plays slightly late, so results are back before a picture is shown.
const MIN_DELAY_MS = 300;
const MAX_DELAY_MS = 1000;

const video = document.getElementById("webcam");
const canvas = document.getElementById("capture-canvas");
const ctx = canvas.getContext("2d");
const overlay = document.getElementById("overlay");
const overlayCtx = overlay.getContext("2d");
const startBtn = document.getElementById("start-btn");
const stopBtn = document.getElementById("stop-btn");

let ws = null;
let stream = null;
let timer = null;
let lastSentAt = 0;
let lastSentTime = 0;
let smoothness = 1;
let captureId = null;
let playId = null;
let frames = [];
let spareCanvases = [];
let delay = MIN_DELAY_MS;
let shownTime = 0;

const LABEL_COLORS = { person: "#22d3ee" };
const OTHER_COLORS = ["#a78bfa", "#fbbf24", "#34d399", "#fb7185", "#60a5fa"];

function colorFor(label) {
    let sum = 0;
    for (const char of label) {
        sum += char.charCodeAt(0);
    }
    return LABEL_COLORS[label] ?? OTHER_COLORS[sum % OTHER_COLORS.length];
}

function clearOverlay() {
    const scale = (overlay.clientWidth * window.devicePixelRatio) / canvas.width;
    const width = Math.round(canvas.width * scale);
    const height = Math.round(canvas.height * scale);
    if (overlay.width !== width || overlay.height !== height) {
        overlay.width = width;
        overlay.height = height;
    }
    overlayCtx.setTransform(scale, 0, 0, scale, 0, 0);
    overlayCtx.clearRect(0, 0, canvas.width, canvas.height);
}

function drawResult(picture, detections) {
    clearOverlay();
    overlayCtx.drawImage(picture, 0, 0, canvas.width, canvas.height);

    overlayCtx.lineWidth = 2;
    overlayCtx.font = "600 13px system-ui, sans-serif";
    overlayCtx.textBaseline = "middle";

    for (const { label, confidence, box } of detections) {
        const [x1, y1, x2, y2] = box;
        const color = colorFor(label);

        overlayCtx.beginPath();
        overlayCtx.roundRect(x1, y1, x2 - x1, y2 - y1, 8);
        overlayCtx.fillStyle = color + "1f";
        overlayCtx.fill();
        overlayCtx.strokeStyle = color;
        overlayCtx.stroke();

        const text = `${label} ${Math.round(confidence * 100)}%`;
        const tagWidth = overlayCtx.measureText(text).width + 14;
        const tagX = Math.max(0, Math.min(x1, canvas.width - tagWidth));
        const tagY = y1 >= 26 ? y1 - 26 : y1 + 4;

        overlayCtx.beginPath();
        overlayCtx.roundRect(tagX, tagY, tagWidth, 22, 6);
        overlayCtx.fillStyle = color;
        overlayCtx.fill();
        overlayCtx.fillStyle = "#0b1120";
        overlayCtx.fillText(text, tagX + 7, tagY + 11);
    }
}

function captureFrame() {
    const picture = spareCanvases.pop() ?? document.createElement("canvas");
    picture.width = canvas.width;
    picture.height = canvas.height;
    picture.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
    frames.push({ time: performance.now(), canvas: picture });
    if (smoothness === 0 && frames.length > 1) {
        spareCanvases.push(frames.shift().canvas); // only the newest is needed
    }
    captureId = video.requestVideoFrameCallback(captureFrame);
}

function playFrame() {
    const playTime = performance.now() - delay;
    while (frames.length > 1 && frames[1].time <= playTime) {
        spareCanvases.push(frames.shift().canvas);
    }
    const frame = frames[0];
    if (frame && frame.time <= playTime && frame.time > shownTime) {
        shownTime = frame.time;
        drawResult(frame.canvas, detectionsAt(frame.time));
    }
    playId = requestAnimationFrame(playFrame);
}

function updateDelay(roundTrip) {
    const target = Math.min(MAX_DELAY_MS, Math.max(MIN_DELAY_MS, roundTrip * 3));
    delay += (target * smoothness - delay) * 0.1;
}

function sendFrame() {
    const socket = ws;
    const frame = frames.at(-1);
    if (!frame || frame.time === lastSentTime) {
        timer = setTimeout(sendFrame, 10); // no new picture yet, try again
        return;
    }
    lastSentTime = frame.time;
    lastSentAt = performance.now();
    ctx.drawImage(frame.canvas, 0, 0, canvas.width, canvas.height);
    canvas.toBlob((blob) => {
        if (socket.readyState !== WebSocket.OPEN) {
            return;
        }
        if (blob) {
            socket.send(blob);
        } else {
            timer = setTimeout(sendFrame, 100);
        }
    }, "image/jpeg", 0.8);
}

async function loadConfig() {
    try {
        const response = await fetch(CONFIG_URL);
        if (!response.ok) {
            throw new Error(`the server answered ${response.status}`);
        }
        smoothness = (await response.json()).smoothness;
    } catch (err) {
        console.warn(`Could not load the settings, using smooth playback: ${err}`);
        smoothness = 1;
    }
}

function showAlert({ message, image }) {
    const text = document.createElement("p");
    text.textContent = message;

    const picture = document.createElement("img");
    picture.src = `http://localhost:8000${image}`;
    picture.width = 240;
    picture.height = 180;

    document.getElementById("alerts").prepend(text, picture);
}

async function startStreaming() {
    startBtn.disabled = true;

    try {
        stream = await navigator.mediaDevices.getUserMedia({
            video: { width: 640, height: 480 },
            audio: false
        });
    } catch (err) {
        console.error(`Could not open the camera: ${err}`);
        alert("Could not access the camera. Check permissions");
        startBtn.disabled = false;
        return;
    }

    await loadConfig();

    video.srcObject = stream;
    frames = [];
    delay = MIN_DELAY_MS * smoothness;
    resetTracks();
    captureId = video.requestVideoFrameCallback(captureFrame);
    if (smoothness > 0) {
        playId = requestAnimationFrame(playFrame);
    }

    ws = new WebSocket(WS_URL);
    ws.onopen = sendFrame;
    ws.onmessage = (event) => {
        const { detections, alerts = [] } = JSON.parse(event.data);
        alerts.forEach(showAlert);

        if (smoothness > 0) {
            addDetections(lastSentTime, detections);
            updateDelay(performance.now() - lastSentAt);
        } else {
            drawResult(canvas, detections);
        }

        const elapsed = performance.now() - lastSentAt;
        timer = setTimeout(sendFrame, Math.max(0, 1000 / MAX_FPS - elapsed));
    };

    stopBtn.disabled = false;
}

function stopStreaming() {
    video.cancelVideoFrameCallback(captureId);
    cancelAnimationFrame(playId);
    clearTimeout(timer);
    stream?.getTracks().forEach(track => track.stop());
    video.srcObject = null;
    ws?.close();
    clearOverlay();

    startBtn.disabled = false;
    stopBtn.disabled = true;
}

startBtn.addEventListener("click", startStreaming);
stopBtn.addEventListener("click", stopStreaming);