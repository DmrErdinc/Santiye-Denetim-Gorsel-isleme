const dropZone = document.getElementById('drop-zone');
const fileInput = document.getElementById('file-input');
const resultsSection = document.getElementById('results-section');
const resultImage = document.getElementById('result-image');
const statsList = document.getElementById('stats-list');
const summaryText = document.getElementById('summary-text');
const latencyBadge = document.getElementById('latency');
const webcamBtn = document.getElementById('webcam-btn');
const actionGrid = document.querySelector('.action-grid');
const videoControls = document.getElementById('video-controls');
const playPauseBtn = document.getElementById('play-pause-btn');
const videoProgress = document.getElementById('video-progress');
const videoTime = document.getElementById('video-time');
const cameraVideo = document.getElementById('camera-video');
const cameraCanvas = document.getElementById('camera-canvas');

let pollingInterval = null;
let liveCameraInterval = null;
let cameraStream = null;
let liveFrameBusy = false;
let lastLiveAnnounce = 0;
let lastPersonSeenAt = 0;
let hasAnnouncedCurrentPerson = false;
let lastAnnouncedFrameFingerprint = null;
let sceneChangeFrames = 0;
let speechDelayTimeout = null;
let isPaused = false;
let currentVideoFile = null;
let currentSessionId = null;
const LIVE_MAX_WIDTH = 320;
const LIVE_JPEG_QUALITY = 0.55;
const LIVE_FRAME_INTERVAL_MS = 250;
const PERSON_RESET_DELAY_MS = 2000;
const ANNOUNCE_COOLDOWN_MS = 5000;
const SCENE_CHANGE_THRESHOLD = 60;
const SCENE_CHANGE_REQUIRED_FRAMES = 4;

function generateSessionId() {
    return Math.random().toString(36).substring(7);
}

function isSecureCameraContext() {
    return window.isSecureContext || location.hostname === 'localhost' || location.hostname === '127.0.0.1';
}

function stopLiveCamera() {
    if (liveCameraInterval) {
        clearInterval(liveCameraInterval);
        liveCameraInterval = null;
    }

    if (cameraStream) {
        cameraStream.getTracks().forEach(track => track.stop());
        cameraStream = null;
    }

    liveFrameBusy = false;
    clearPendingSpeech();
    cameraVideo.pause();
    cameraVideo.srcObject = null;
    cameraVideo.classList.add('hidden');
}

playPauseBtn.addEventListener('click', async () => {
    isPaused = !isPaused;
    playPauseBtn.textContent = isPaused ? '▶' : '⏸';

    const currentFrame = parseInt(videoProgress.value);

    if (isPaused) {
        resultImage.src = `/video_frame?filename=${encodeURIComponent(currentVideoFile)}&frame_idx=${currentFrame}&session_id=${currentSessionId}&t=${Date.now()}`;

        const response = await fetch(`/video_metadata?filename=${encodeURIComponent(currentVideoFile)}&session_id=${currentSessionId}&t=${Date.now()}`);
        if (response.ok) {
            const data = await response.json();
            updateStats(data.detections);
            summaryText.innerHTML = data.summary;
            announceResults(data.detections);
        }
    } else {
        currentSessionId = generateSessionId();
        resultImage.src = `/video_feed?filename=${encodeURIComponent(currentVideoFile)}&start_frame=${currentFrame}&session_id=${currentSessionId}&t=${Date.now()}`;
        startPolling(currentVideoFile);
    }
});

let isSeeking = false;
videoProgress.addEventListener('mousedown', () => isSeeking = true);
videoProgress.addEventListener('touchstart', () => isSeeking = true);

videoProgress.addEventListener('change', () => {
    isSeeking = false;
    const seekFrame = parseInt(videoProgress.value);
    isPaused = false;
    playPauseBtn.textContent = '⏸';

    currentSessionId = generateSessionId();
    resultImage.src = `/video_feed?filename=${encodeURIComponent(currentVideoFile)}&start_frame=${seekFrame}&session_id=${currentSessionId}&t=${Date.now()}`;
    startPolling(currentVideoFile);
});

webcamBtn.addEventListener('click', () => startWebcam());
dropZone.addEventListener('click', () => fileInput.click());

dropZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    dropZone.style.borderColor = 'var(--primary)';
});

dropZone.addEventListener('dragleave', () => {
    dropZone.style.borderColor = 'var(--glass-border)';
});

dropZone.addEventListener('drop', (e) => {
    e.preventDefault();
    const files = e.dataTransfer.files;
    if (files.length > 0) {
        handleFileUpload(files[0]);
    }
});

fileInput.addEventListener('change', (e) => {
    if (e.target.files.length > 0) {
        handleFileUpload(e.target.files[0]);
    }
});

async function handleFileUpload(file) {
    stopLiveCamera();

    const isVideo = file.type.startsWith('video/');
    if (!file.type.startsWith('image/') && !isVideo) {
        alert('Lütfen geçerli bir görsel veya video dosyası yükleyin.');
        return;
    }

    currentVideoFile = isVideo ? file.name : null;
    currentSessionId = generateSessionId();
    isPaused = false;
    playPauseBtn.textContent = '⏸';

    actionGrid.classList.add('hidden');
    resultsSection.classList.remove('hidden');
    resultImage.src = '';
    latencyBadge.textContent = isVideo ? 'Video Analizi' : 'İşleniyor...';
    statsList.innerHTML = '';

    if (isVideo) {
        videoControls.classList.remove('hidden');
    } else {
        videoControls.classList.add('hidden');
    }

    const formData = new FormData();
    formData.append('file', file);

    try {
        if (isVideo) {
            summaryText.innerHTML = 'Video yükleniyor ve hazırlanıyor...';
            const response = await fetch('/predict', { method: 'POST', body: formData });
            if (!response.ok) throw new Error('Video yükleme başarısız');

            const data = await response.json();
            currentVideoFile = data.filename;
            resultImage.src = `/video_feed?filename=${encodeURIComponent(data.filename)}&session_id=${currentSessionId}`;
            startPolling(data.filename);
        } else {
            const startTime = performance.now();
            const response = await fetch('/predict', { method: 'POST', body: formData });
            if (!response.ok) throw new Error('İşlem başarısız oldu');

            const data = await response.json();
            const endTime = performance.now();
            const latency = (endTime - startTime).toFixed(2);

            resultImage.src = `data:image/jpeg;base64,${data.image}`;
            latencyBadge.textContent = `${latency}ms`;
            summaryText.innerHTML = data.summary;

            updateStats(data.detections);
            announceResults(data.detections);
        }
    } catch (error) {
        console.error(error);
        alert('Hata: ' + error.message);
        resetApp();
    }
}

async function startWebcam() {
    stopPolling();
    stopLiveCamera();

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        alert('Bu tarayıcı kamera erişimini desteklemiyor. iPhone’da Safari veya güncel Chrome kullanın.');
        return;
    }

    if (!isSecureCameraContext()) {
        alert('iOS kamera izni için sayfayı HTTPS üzerinden açmalısınız. LAN IP ile http://192.168.x.x:8000 şeklinde açarsanız iPhone kamera izni vermez. Ngrok/Cloudflare Tunnel veya HTTPS domain kullanın.');
        return;
    }

    lastLiveAnnounce = 0;
    lastPersonSeenAt = 0;
    hasAnnouncedCurrentPerson = false;
    lastAnnouncedFrameFingerprint = null;
    sceneChangeFrames = 0;
    clearPendingSpeech();
    currentVideoFile = 'phone-camera';
    currentSessionId = generateSessionId();
    videoControls.classList.add('hidden');
    summaryText.innerHTML = 'iPhone kamera izni bekleniyor...';
    statsList.innerHTML = '';
    resultImage.src = '';

    actionGrid.classList.add('hidden');
    resultsSection.classList.remove('hidden');
    latencyBadge.textContent = 'Telefon Kamerası';

    try {
        cameraStream = await navigator.mediaDevices.getUserMedia({
            audio: false,
            video: {
    facingMode: "environment",
    width: { ideal: 320, max: 640 },
    height: { ideal: 240, max: 480 },
    frameRate: { ideal: 15, max: 20 }
}
        });

        cameraVideo.srcObject = cameraStream;
        cameraVideo.setAttribute('playsinline', 'true');
        cameraVideo.muted = true;
        await cameraVideo.play();

        summaryText.innerHTML = 'Kamera açıldı. Canlı analiz başlatıldı.';
        startPhoneCameraDetection();
    } catch (error) {
        console.error('Kamera erişim hatası:', error);
        let msg = 'Kamera açılamadı.';

        if (error.name === 'NotAllowedError') {
            msg = 'Kamera izni reddedildi. iOS Ayarlar > Safari > Kamera iznini kontrol edin.';
        } else if (error.name === 'NotFoundError') {
            msg = 'Kamera bulunamadı.';
        } else if (error.name === 'NotReadableError') {
            msg = 'Kamera başka bir uygulama tarafından kullanılıyor olabilir.';
        }

        alert(msg);
        resetApp();
    }
}

function startPhoneCameraDetection() {
    if (liveCameraInterval) clearInterval(liveCameraInterval);

    liveCameraInterval = setInterval(async () => {
        if (liveFrameBusy || !cameraStream || cameraVideo.readyState < 2) return;

        liveFrameBusy = true;
        const started = performance.now();

        try {
            const sourceWidth = cameraVideo.videoWidth || LIVE_MAX_WIDTH;
            const sourceHeight = cameraVideo.videoHeight || 240;
            const scale = Math.min(1, LIVE_MAX_WIDTH / sourceWidth);
            const width = Math.round(sourceWidth * scale);
            const height = Math.round(sourceHeight * scale);

            cameraCanvas.width = width;
            cameraCanvas.height = height;

            const ctx = cameraCanvas.getContext('2d');
            ctx.drawImage(cameraVideo, 0, 0, width, height);
            const frameFingerprint = getFrameFingerprint(ctx, width, height);

            const image = cameraCanvas.toDataURL('image/jpeg', LIVE_JPEG_QUALITY);

            const response = await fetch('/predict_frame', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ image })
            });

            if (!response.ok) throw new Error('Canlı kare analizi başarısız');

            const data = await response.json();
            const latency = (performance.now() - started).toFixed(0);

            resultImage.src = `data:image/jpeg;base64,${data.image}`;
            latencyBadge.textContent = `${latency}ms`;
            summaryText.innerHTML = data.summary;
            updateStats(data.detections);

            const now = Date.now();
            const personDetected = hasDetectedPerson(data.detections);
            const sceneDistance = lastAnnouncedFrameFingerprint
                ? getFingerprintDistance(frameFingerprint, lastAnnouncedFrameFingerprint)
                : 0;
            const sceneChanged = lastAnnouncedFrameFingerprint &&
                sceneDistance > SCENE_CHANGE_THRESHOLD;
            const canAnnounce = now - lastLiveAnnounce > ANNOUNCE_COOLDOWN_MS;

            if (sceneChanged) {
                sceneChangeFrames += 1;
            } else {
                sceneChangeFrames = 0;
            }

            const confirmedNewScene =
                sceneChangeFrames >= SCENE_CHANGE_REQUIRED_FRAMES && canAnnounce;

            if (personDetected) {
                lastPersonSeenAt = now;
                if (confirmedNewScene) {
                    hasAnnouncedCurrentPerson = false;
                    clearPendingSpeech();
                }
            } else if (now - lastPersonSeenAt > PERSON_RESET_DELAY_MS) {
                hasAnnouncedCurrentPerson = false;
                lastAnnouncedFrameFingerprint = null;
                sceneChangeFrames = 0;
                clearPendingSpeech();
            }

            if (personDetected && !hasAnnouncedCurrentPerson) {
                announceResults(data.detections);
                lastLiveAnnounce = now;
                hasAnnouncedCurrentPerson = true;
                lastAnnouncedFrameFingerprint = frameFingerprint;
                sceneChangeFrames = 0;
            }
        } catch (error) {
            console.error('Canlı analiz hatası:', error);
            summaryText.innerHTML = 'Canlı analiz sırasında hata oluştu.';
        } finally {
            liveFrameBusy = false;
        }
    }, LIVE_FRAME_INTERVAL_MS);
}

function formatTime(seconds) {
    const min = Math.floor(seconds / 60);
    const sec = Math.floor(seconds % 60);
    return `${min.toString().padStart(2, '0')}:${sec.toString().padStart(2, '0')}`;
}

let isFetching = false;
function startPolling(filename) {
    if (pollingInterval) clearInterval(pollingInterval);

    pollingInterval = setInterval(async () => {
        if (isPaused || isFetching) return;

        isFetching = true;
        try {
            const response = await fetch(`/video_metadata?filename=${encodeURIComponent(filename)}&session_id=${currentSessionId}&t=${Date.now()}`);
            if (response.ok) {
                const data = await response.json();
                updateStats(data.detections);

                let cleanSummary = data.summary
                    .replace(/ms/g, ' ms')
                    .replace(/speed/gi, 'Hız')
                    .replace(/image \d+\/\d+/gi, '');

                summaryText.innerHTML = cleanSummary;

                if (data.total_frames && filename !== 'webcam') {
                    videoProgress.max = data.total_frames;

                    if (!isSeeking) {
                        videoProgress.value = data.current_frame;
                    }

                    const currentTime = data.current_frame / data.fps;
                    const totalTime = data.total_frames / data.fps;
                    videoTime.textContent = `${formatTime(currentTime)} / ${formatTime(totalTime)}`;
                } else if (filename !== 'webcam') {
                    videoTime.textContent = 'Eşitleniyor...';
                    summaryText.innerHTML = 'Analiz Hazırlanıyor...';
                }

                if (data.status === 'completed') {
                    stopPolling();
                    latencyBadge.textContent = 'Tamamlandı';
                    summaryText.innerHTML = '<strong>Analiz Bitti:</strong> ' + cleanSummary;
                    playPauseBtn.textContent = '▶';
                    announceResults(data.detections);
                }
            }
        } catch (e) {
            console.error('Yoklama hatası:', e);
        } finally {
            isFetching = false;
        }
    }, 300);
}

function stopPolling() {
    if (pollingInterval) {
        clearInterval(pollingInterval);
        pollingInterval = null;
    }
}

function updateStats(detections) {
    const counts = {};
    detections.forEach(det => {
        counts[det.class] = (counts[det.class] || 0) + 1;
    });

    statsList.innerHTML = '';

    const actualObjects = detections.filter(det => !det.class.toUpperCase().includes('YOK'));
    const totalCard = createStatCard(actualObjects.length, 'Toplam Nesne');
    statsList.appendChild(totalCard);

    Object.entries(counts).forEach(([label, count]) => {
        const isDanger = label.toUpperCase().includes('YOK');
        const card = createStatCard(count, label, isDanger);
        statsList.appendChild(card);
    });
}

function createStatCard(value, label, isDanger = false) {
    const div = document.createElement('div');
    div.className = `stat-card ${isDanger ? 'danger' : ''}`;
    div.innerHTML = `
        <span class="value">${value}</span>
        <span class="label">${label}</span>
    `;
    return div;
}

function hasSafetyViolation(detections) {
    return detections.some(det => {
        const label = det.class.toUpperCase();
        return label.includes('YOK') && !label.includes('MASKE');
    });
}

function hasDetectedPerson(detections) {
    return detections.some(det => det.class.toUpperCase().includes('PERSONEL'));
}

function getFrameFingerprint(ctx, width, height) {
    const cols = 8;
    const rows = 6;
    const values = [];

    for (let y = 0; y < rows; y++) {
        for (let x = 0; x < cols; x++) {
            const px = Math.min(width - 1, Math.floor((x + 0.5) * width / cols));
            const py = Math.min(height - 1, Math.floor((y + 0.5) * height / rows));
            const pixel = ctx.getImageData(px, py, 1, 1).data;
            values.push(Math.round((pixel[0] + pixel[1] + pixel[2]) / 3));
        }
    }

    return values;
}

function getFingerprintDistance(current, previous) {
    if (!current || !previous || current.length !== previous.length) return 0;

    const total = current.reduce((sum, value, index) => {
        return sum + Math.abs(value - previous[index]);
    }, 0);

    return total / current.length;
}

function clearPendingSpeech() {
    if (speechDelayTimeout) {
        clearTimeout(speechDelayTimeout);
        speechDelayTimeout = null;
    }

    window.speechSynthesis.cancel();
}

function playSound(type) {
    const audioCtx = new (window.AudioContext || window.webkitAudioContext)();

    function playTone(freq, type, start, duration, vol) {
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();
        osc.type = type;
        osc.frequency.setValueAtTime(freq, start);
        gain.gain.setValueAtTime(vol, start);
        gain.gain.exponentialRampToValueAtTime(0.01, start + duration);
        osc.connect(gain);
        gain.connect(audioCtx.destination);
        osc.start(start);
        osc.stop(start + duration);
    }

    if (type === 'success') {
        playTone(660, 'sine', audioCtx.currentTime, 0.2, 0.1);
        playTone(880, 'sine', audioCtx.currentTime + 0.1, 0.3, 0.1);
    } else {
        playTone(440, 'square', audioCtx.currentTime, 0.15, 0.05);
        playTone(330, 'square', audioCtx.currentTime + 0.15, 0.15, 0.05);
        playTone(220, 'square', audioCtx.currentTime + 0.3, 0.2, 0.05);
    }
}

function announceResults(detections) {
    if (!detections || detections.length === 0 || !hasDetectedPerson(detections)) return;

    const hasViolation = hasSafetyViolation(detections);

    clearPendingSpeech();
    playSound(hasViolation ? 'error' : 'success');

    const message = hasViolation
        ? 'Güvenlik kurallarına aykırı'
        : 'Güvenlik kurallarına uygun';

    const utterance = new SpeechSynthesisUtterance(message);
    utterance.lang = 'tr-TR';
    utterance.rate = 1.0;

    speechDelayTimeout = setTimeout(() => {
        speechDelayTimeout = null;
        window.speechSynthesis.cancel();
        window.speechSynthesis.speak(utterance);
    }, 400);
}

async function resetApp() {
    stopPolling();
    stopLiveCamera();

    resultsSection.classList.add('hidden');
    actionGrid.classList.remove('hidden');
    fileInput.value = '';
    resultImage.src = '';
    statsList.innerHTML = '';
    summaryText.innerHTML = 'Hazırlanıyor...';
    videoTime.textContent = '00:00 / 00:00';
    videoProgress.value = 0;

    lastLiveAnnounce = 0;
    lastPersonSeenAt = 0;
    hasAnnouncedCurrentPerson = false;
    lastAnnouncedFrameFingerprint = null;
    sceneChangeFrames = 0;
    clearPendingSpeech();
    const oldSession = currentSessionId;
    const oldFile = currentVideoFile;
    currentSessionId = null;
    currentVideoFile = null;

    if (oldSession || oldFile) {
        try {
            await fetch(`/clear_metadata?filename=${encodeURIComponent(oldFile || 'webcam')}&session_id=${oldSession}`);
        } catch (e) { console.error('Temizleme hatası:', e); }
    }
}
