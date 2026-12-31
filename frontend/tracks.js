// Remembers where each object was over time, so a box can be placed at any
// moment between two YOLO results. All times are in milliseconds.

const MAX_GAP_MS = 1000; // an object missing for longer than this is a new one

let tracks = []; // each: { label, points: [{ time, confidence, box }] }
let lastResultTime = -Infinity;

function resetTracks() {
    tracks = [];
    lastResultTime = -Infinity;
}

// How far apart two boxes are, compared to their size (0 = same place).
function boxDistance(a, b) {
    const dx = (a[0] + a[2] - b[0] - b[2]) / 2;
    const dy = (a[1] + a[3] - b[1] - b[3]) / 2;
    const size = Math.max(a[2] - a[0], a[3] - a[1], b[2] - b[0], b[3] - b[1], 1);
    return Math.hypot(dx, dy) / size;
}

// Add the detections for the picture taken at `time`.
function addDetections(time, detections) {
    lastResultTime = time;
    tracks = tracks.filter((track) => time - track.points.at(-1).time <= MAX_GAP_MS);

    // Pair each detection with the closest known object of the same kind.
    const pairs = [];
    for (const track of tracks) {
        for (const detection of detections) {
            const distance = boxDistance(track.points.at(-1).box, detection.box);
            if (track.label === detection.label && distance < 1) {
                pairs.push({ track, detection, distance });
            }
        }
    }
    pairs.sort((a, b) => a.distance - b.distance);

    const used = new Set();
    for (const { track, detection } of pairs) {
        if (used.has(track) || used.has(detection)) {
            continue;
        }
        used.add(track).add(detection);
        track.points.push({ time, confidence: detection.confidence, box: detection.box });
    }

    // Anything left over has just appeared.
    for (const { label, confidence, box } of detections.filter((d) => !used.has(d))) {
        tracks.push({ label, points: [{ time, confidence, box }] });
    }
}

// Where every object was at `time`.
function detectionsAt(time) {
    const found = [];
    for (const { label, points } of tracks) {
        // Points older than the one just before `time` are no longer needed.
        while (points.length > 1 && points[1].time <= time) {
            points.shift();
        }

        const [before, after] = points;
        if (before.time > time) {
            continue; // not here yet
        }
        if (after) {
            // Slide from one known position to the next.
            const progress = (time - before.time) / (after.time - before.time);
            const box = before.box.map((v, i) => v + (after.box[i] - v) * progress);
            found.push({ label, confidence: before.confidence, box });
        } else if (before.time === lastResultTime) {
            // The next result is not back yet, so stay at the last position.
            found.push({ label, confidence: before.confidence, box: before.box });
        }
    }
    return found;
}
