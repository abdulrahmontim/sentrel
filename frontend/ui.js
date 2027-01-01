const API_URL = "http://localhost:8000";
const MAX_ALERTS = 20;
const MAX_LOG_LINES = 100;
const STATUS_TEXT = {
    off: "Off",
    connecting: "Connecting",
    live: "Live",
    disconnected: "Disconnected"
};

const cameraStatus = document.getElementById("camera-status");
const cameraMessage = document.getElementById("camera-message");
const alertList = document.getElementById("alerts");
const alertCount = document.getElementById("alert-count");
const logLines = document.getElementById("log-lines");
const smoothnessSlider = document.getElementById("smoothness");
const smoothnessValue = document.getElementById("smoothness-value");

let alertTotal = 0;

function showStatus(state) {
    cameraStatus.dataset.state = state;
    cameraStatus.textContent = STATUS_TEXT[state];
}

function showCameraMessage(text) {
    cameraMessage.textContent = text;
    cameraMessage.hidden = text === "";
}

function showSmoothness(value) {
    smoothnessSlider.value = value;
    smoothnessValue.textContent = value.toFixed(2);
}

function addToTop(list, item, limit) {
    list.prepend(item);
    while (list.children.length > limit) {
        list.lastElementChild.remove();
    }
}

function currentTime() {
    return new Date().toLocaleTimeString("en-GB");
}

function addLog(text, shownTime = currentTime()) {
    const time = document.createElement("time");
    time.textContent = shownTime;

    const message = document.createElement("span");
    message.textContent = text;

    const line = document.createElement("li");
    line.append(time, " ", message);
    addToTop(logLines, line, MAX_LOG_LINES);
}

function createSnapshotLink(image) {
    const picture = document.createElement("img");
    picture.src = API_URL + image;
    picture.alt = "Open snapshot in a new tab";
    picture.width = 640;
    picture.height = 480;

    const link = document.createElement("a");
    link.href = picture.src;
    link.target = "_blank";
    link.rel = "noopener";
    link.append(picture);
    return link;
}

function showAlertCount() {
    alertCount.textContent = alertTotal > MAX_ALERTS
        ? `Latest ${MAX_ALERTS} of ${alertTotal}`
        : alertTotal;
}

function createAlertText(title, date, time) {
    const text = document.createElement("div");
    for (const line of [title, date, time]) {
        const row = document.createElement("p");
        row.textContent = line;
        text.append(row);
    }
    return text;
}

function showAlert({ message, image }) {
    const [title, when = ""] = message.split(" at ");
    const [date, time = currentTime()] = when.split(" ");

    const row = document.createElement("li");
    row.append(createSnapshotLink(image), createAlertText(title, date, time));
    addToTop(alertList, row, MAX_ALERTS);

    alertTotal += 1;
    showAlertCount();
    addLog(`Alert: ${title}`, time);
}
