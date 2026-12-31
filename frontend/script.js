const WS_URL = "ws://localhost:8000/stream/ws";
const MAX_FPS = 30;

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
    // Match the overlay to its size on screen so lines and text stay sharp.
    // Setting the size also wipes whatever was drawn before.
    const scale = (overlay.clientWidth * window.devicePixelRatio) / canvas.width;
    overlay.width = Math.round(canvas.width * scale);
    overlay.height = Math.round(canvas.height * scale);
    overlayCtx.scale(scale, scale);
}

function drawResult(detections) {
    clearOverlay();

    // The capture canvas still holds the picture these boxes belong to,
    // because the next one is only taken after this reply.
    overlayCtx.drawImage(canvas, 0, 0, canvas.width, canvas.height);

    overlayCtx.lineWidth = 2;
    overlayCtx.font = "600 13px system-ui, sans-serif";
    overlayCtx.textBaseline = "middle";

    for (const { label, confidence, box } of detections) {
        const [x1, y1, x2, y2] = box;
        const color = colorFor(label);

        overlayCtx.beginPath();
        overlayCtx.roundRect(x1, y1, x2 - x1, y2 - y1, 8);
        overlayCtx.fillStyle = color + "1f"; // same colour, mostly see-through
        overlayCtx.fill();
        overlayCtx.strokeStyle = color;
        overlayCtx.stroke();

        // Put the tag above the box, or inside it when there is no room.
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

function sendFrame() {
    const socket = ws;
    lastSentAt = Date.now();
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob((blob) => {
        if (socket.readyState !== WebSocket.OPEN) {
            return;
        }
        if (blob) {
            socket.send(blob);
        } else {
            timer = setTimeout(sendFrame, 100); // no picture yet, try again
        }
    }, "image/jpeg", 0.8);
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

    video.srcObject = stream;

    ws = new WebSocket(WS_URL);
    ws.onopen = sendFrame;
    ws.onmessage = (event) => {
        drawResult(JSON.parse(event.data).detections);

        // Send the next picture straight away, but never faster than MAX_FPS.
        const elapsed = Date.now() - lastSentAt;
        timer = setTimeout(sendFrame, Math.max(0, 1000 / MAX_FPS - elapsed));
    };

    stopBtn.disabled = false;
}

function stopStreaming() {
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