from ultralytics import YOLO
import numpy as np
model = YOLO("best.pt")
img = np.zeros((640, 640, 3), dtype=np.uint8)
results = model(img)
print(f"Sonuç isimleri (önce): {results[0].names}")
results[0].names[0] = "TURKCE"
print(f"Sonuç isimleri (sonra): {results[0].names}")
