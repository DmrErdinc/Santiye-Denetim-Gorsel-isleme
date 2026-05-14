from ultralytics import YOLO
try:
    model = YOLO("best.pt")
    print(f"Orijinal isimler: {model.names}")
    model.names[0] = "DENEME"
    print(f"Güncellenmiş isimler: {model.names}")
except Exception as e:
    print(f"Hata: {e}")
