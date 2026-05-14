from fastapi import FastAPI, UploadFile, File, Query, Response, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel
from ultralytics import YOLO
import cv2
import numpy as np
import os
import shutil
import base64
import uuid

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
MODEL_PATH = os.path.join(BASE_DIR, "best.pt")
DEFAULT_INFER_SIZE = 320
LIVE_INFER_SIZE = 256
DEFAULT_MAX_HEIGHT = 640
LIVE_MAX_HEIGHT = 320

app = FastAPI()

# Dizinlerin var olduğundan emin ol
os.makedirs(STATIC_DIR, exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Modeli yükle
try:
    model = YOLO(MODEL_PATH)
    model.fuse()
except Exception as e:
    model = None
    print(f"Model yükleme hatası: {e}")

# Çeviri Haritası
TR_NAMES = {
    'Hardhat': 'Kask',
    'Mask': 'Maske',
    'NO-Hardhat': 'KASK YOK!',
    'NO-Mask': 'MASKE YOK!',
    'NO-Safety Vest': 'YELEK YOK!',
    'Person': 'Personel',
    'Safety Cone': 'Guvenlik Dubasi',
    'Safety Vest': 'Guvenlik Yelegi',
    'machinery': 'Makine',
    'vehicle': 'Arac'
}

# Statik dosyaları bağla
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

class FramePayload(BaseModel):
    image: str


def ensure_model_ready():
    if model is None:
        raise HTTPException(status_code=500, detail="YOLO modeli yüklenemedi. best.pt dosyasını kontrol edin.")


def safe_upload_name(original_name: str) -> str:
    """Kullanıcı dosya adını güvenli hale getirir."""
    ext = os.path.splitext(original_name or "upload")[1].lower()
    if ext not in [".jpg", ".jpeg", ".png", ".webp", ".mp4", ".avi", ".mov", ".mkv"]:
        ext = ".bin"
    return f"{uuid.uuid4().hex}{ext}"


def translate_result_names(results):
    for r in results:
        for i, name in r.names.items():
            if name in TR_NAMES:
                r.names[i] = TR_NAMES[name]


def get_turkish_summary(detections):
    if not detections:
        return "Nesne tespit edilemedi."

    counts = {}
    for d in detections:
        counts[d['class']] = counts.get(d['class'], 0) + 1

    summary_parts = [f"{count} {label}" for label, count in counts.items()]
    return ", ".join(summary_parts) + "."


def run_detection_on_frame(frame, max_height=DEFAULT_MAX_HEIGHT, imgsz=DEFAULT_INFER_SIZE, jpeg_quality=82):
    """OpenCV frame üzerinde YOLO çalıştırır ve base64 anotasyon döndürür."""
    ensure_model_ready()

    # Mobil canlı kamerada gecikmeyi azaltmak için büyük kareleri küçült
    h, w = frame.shape[:2]
    if h > max_height:
        scale = max_height / h
        frame = cv2.resize(frame, (int(w * scale), max_height), interpolation=cv2.INTER_AREA)

    results = model.predict(frame, imgsz=imgsz, conf=0.35, verbose=False)
    translate_result_names(results)

    detections = []
    for box in results[0].boxes:
        detections.append({
            "class": results[0].names[int(box.cls)],
            "confidence": float(box.conf),
            "bbox": box.xyxy[0].tolist()
        })

    annotated_frame = results[0].plot()
    ok, buffer = cv2.imencode('.jpg', annotated_frame, [int(cv2.IMWRITE_JPEG_QUALITY), jpeg_quality])
    if not ok:
        raise HTTPException(status_code=500, detail="Görüntü işlenemedi.")

    img_base64 = base64.b64encode(buffer).decode('utf-8')
    return {
        "image": img_base64,
        "detections": detections,
        "summary": get_turkish_summary(detections)
    }


@app.get("/", response_class=HTMLResponse)
async def read_index():
    with open(os.path.join(STATIC_DIR, "index.html"), "r", encoding="utf-8") as f:
        return f.read()


@app.post("/predict")
async def predict(file: UploadFile = File(...)):
    ensure_model_ready()

    original_name = file.filename or "upload"
    stored_name = safe_upload_name(original_name)
    file_path = os.path.join(UPLOAD_DIR, stored_name)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    is_video = any(original_name.lower().endswith(ext) for ext in ['.mp4', '.avi', '.mov', '.mkv'])

    if is_video:
        return JSONResponse(content={"status": "video_ready", "filename": stored_name, "original_filename": original_name})

    frame = cv2.imread(file_path)
    if frame is None:
        raise HTTPException(status_code=400, detail="Görsel okunamadı.")

    return JSONResponse(content=run_detection_on_frame(frame))


@app.post("/predict_frame")
async def predict_frame(payload: FramePayload):
    """
    Telefon kamerasından gelen canlı kareyi analiz eder.
    Frontend iOS/Android tarayıcıda getUserMedia ile kamerayı açar,
    canvas üzerinden frame alıp bu endpoint'e gönderir.
    """
    ensure_model_ready()

    image_data = payload.image
    if "," in image_data:
        image_data = image_data.split(",", 1)[1]

    try:
        img_bytes = base64.b64decode(image_data)
        np_arr = np.frombuffer(img_bytes, np.uint8)
        frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    except Exception:
        raise HTTPException(status_code=400, detail="Kamera görüntüsü çözümlenemedi.")

    if frame is None:
        raise HTTPException(status_code=400, detail="Kamera görüntüsü okunamadı.")

    return JSONResponse(content=run_detection_on_frame(
        frame,
        max_height=LIVE_MAX_HEIGHT,
        imgsz=LIVE_INFER_SIZE,
        jpeg_quality=68
    ))


# Video/Webcam oturum meta verileri
video_metadata = {}


def generate_frames(path, start_frame=0, session_id=None):
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        return

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0

    if start_frame > 0:
        cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)

    metadata_key = session_id if session_id else ("webcam" if path == 0 else os.path.basename(str(path)))
    first_frame = True

    while cap.isOpened():
        success, frame = cap.read()
        if not success:
            break

        current_idx = int(cap.get(cv2.CAP_PROP_POS_FRAMES))
        skip_rate = 3 if path == 0 else 4
        if not first_frame and current_idx % skip_rate != 0:
            continue

        first_frame = False

        detection_result = run_detection_on_frame(frame)
        current_detections = [
            {"class": d["class"], "confidence": d["confidence"]}
            for d in detection_result["detections"]
        ]

        video_metadata[metadata_key] = {
            "detections": current_detections,
            "summary": detection_result["summary"],
            "status": "processing",
            "current_frame": current_idx,
            "total_frames": total_frames,
            "fps": fps
        }

        jpg_bytes = base64.b64decode(detection_result["image"])
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + jpg_bytes + b'\r\n')

    cap.release()
    if metadata_key in video_metadata:
        video_metadata[metadata_key]["status"] = "completed"


@app.get("/video_feed")
async def video_feed(filename: str = Query(...), start_frame: int = Query(0), session_id: str = Query(None)):
    file_path = os.path.join(UPLOAD_DIR, os.path.basename(filename))
    return StreamingResponse(generate_frames(file_path, start_frame, session_id), media_type="multipart/x-mixed-replace; boundary=frame")


@app.get("/webcam_feed")
async def webcam_feed(session_id: str = Query(None)):
    # Bu endpoint sunucunun kamerasını açar. Telefon kamerası için /predict_frame kullanılıyor.
    return StreamingResponse(generate_frames(0, 0, session_id), media_type="multipart/x-mixed-replace; boundary=frame")


@app.get("/video_frame")
async def get_video_frame(filename: str = Query(...), frame_idx: int = Query(...), session_id: str = Query(None)):
    file_path = os.path.join(UPLOAD_DIR, os.path.basename(filename))
    cap = cv2.VideoCapture(file_path)
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
    success, frame = cap.read()

    if not success:
        cap.release()
        return Response(status_code=404)

    detection_result = run_detection_on_frame(frame)
    current_detections = [
        {"class": d["class"], "confidence": d["confidence"]}
        for d in detection_result["detections"]
    ]

    metadata_key = session_id if session_id else filename
    video_metadata[metadata_key] = {
        "detections": current_detections,
        "summary": detection_result["summary"],
        "status": "processing",
        "current_frame": frame_idx,
        "total_frames": int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
        "fps": cap.get(cv2.CAP_PROP_FPS) or 30.0
    }

    cap.release()
    jpg_bytes = base64.b64decode(detection_result["image"])
    return Response(content=jpg_bytes, media_type="image/jpeg")


@app.get("/video_metadata")
async def get_video_metadata(filename: str = Query(...), session_id: str = Query(None)):
    key = session_id if session_id else filename
    data = video_metadata.get(key, {"detections": [], "summary": "Analiz başlatılıyor...", "status": "waiting"})
    return JSONResponse(content=data)


@app.get("/clear_metadata")
async def clear_metadata(filename: str = Query(...), session_id: str = Query(None)):
    key = session_id if session_id else filename
    if key in video_metadata:
        del video_metadata[key]
    return JSONResponse(content={"status": "cleared"})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
