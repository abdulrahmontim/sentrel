const INGEST_URL = "ws://localhost:8000/ws/ingest";
const VIEW_URL = "ws://localhost:8000/ws/view";
const TARGET_FPS = 15;

const video = document.getElementById("webcam");
const canvas = document.getElementById("capture-canvas");
const ctx = canvas.getContext("2d");
const outputImg = document.getElementById("output-feed");
const startBtn = document.getElementById("start-btn");
const stopBtn = document.getElementById("stop-btn");

let ingestWs = null;
let viewWs = null;
let stream = null;
let timer = null;
let lastObjectUrl = null;


async function startStreaming() {
    viewWs = new WebSocket(VIEW_URL);
    viewWs.binaryType = "blob";
    viewWs.onmessage = (event) => {
        if (lastObjectUrl) {
            URL.revokeObjectURL(lastObjectUrl);
        }
        lastObjectUrl = URL.createObjectURL(event.data);
        outputImg.src = lastObjectUrl;
    };

    ingestWs = new WebSocket(INGEST_URL);

    stream = await navigator.mediaDevices.getUserMedia({
        video: { width: 640, height: 480 },
        audio: false
    });

    video.srcObject = stream;

    timer = setInterval(() => {
        if (!ingestWs || ingestWs.readyState !== WebSocket.OPEN) {
            return;
        }
        if (ingestWs.bufferedAmount > 0) {
            return;
        }
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
        canvas.toBlob((blob) => {
            if (blob && ingestWs.readyState === WebSocket.OPEN) {
                ingestWs.send(blob);
            }
        },
        "image/jpeg",
        0.8
    );
    }, 1000 / TARGET_FPS);

    startBtn.disabled = true;
    stopBtn.disabled = false;

}

function stopStreaming() {
    clearInterval(timer);
    stream?.getTracks().forEach(track => track.stop());
    ingestWs?.close();
    viewWs?.close();

    startBtn.disabled = false;
    stopBtn.disabled = true;
}

startBtn.addEventListener("click", startStreaming);
stopBtn.addEventListener("click", stopStreaming);