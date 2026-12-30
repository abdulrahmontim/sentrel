const WS_URL = "ws://localhost:8000/stream/ws";
const TARGET_FPS = 15;
const REPLY_TIMEOUT_MS = 5000;

const video = document.getElementById("webcam");
const canvas = document.getElementById("capture-canvas");
const ctx = canvas.getContext("2d");
const outputImg = document.getElementById("output-feed");
const startBtn = document.getElementById("start-btn");
const stopBtn = document.getElementById("stop-btn");

let ws = null;
let stream = null;
let timer = null;
let lastObjectUrl = null;
let waitingForReply = false;
let lastSentAt = 0;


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
    ws.binaryType = "blob";
    waitingForReply = false;
    ws.onmessage = (event) => {
        waitingForReply = false;
        if (lastObjectUrl) {
            URL.revokeObjectURL(lastObjectUrl);
        }
        lastObjectUrl = URL.createObjectURL(event.data);
        outputImg.src = lastObjectUrl;
    };

    timer = setInterval(() => {
        if (!ws || ws.readyState !== WebSocket.OPEN) {
            return;
        }
        if (waitingForReply && Date.now() - lastSentAt < REPLY_TIMEOUT_MS) {
            return;
        }
        waitingForReply = true;
        lastSentAt = Date.now();
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
        canvas.toBlob((blob) => {
            if (blob && ws.readyState === WebSocket.OPEN) {
                ws.send(blob);
            } else {
                waitingForReply = false;
            }
        }, "image/jpeg", 0.8);
    }, 1000 / TARGET_FPS);

    stopBtn.disabled = false;
}

function stopStreaming() {
    clearInterval(timer);
    stream?.getTracks().forEach(track => track.stop());
    video.srcObject = null;
    ws?.close();

    startBtn.disabled = false;
    stopBtn.disabled = true;
}

startBtn.addEventListener("click", startStreaming);
stopBtn.addEventListener("click", stopStreaming);