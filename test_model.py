from ultralytics import YOLO
import cv2
import numpy as np

try:
    print("Proje modeli (best.pt) yükleniyor...")
    model = YOLO("best.pt")
    print("Model başarıyla yüklendi!")
    
    # Test için boş bir görsel oluştur (siyah)
    img = np.zeros((640, 640, 3), dtype=np.uint8)
    
    print("Test çıkarımı çalıştırılıyor...")
    results = model(img)
    print("Çıkarım başarılı!")
    print(f"Tespit edilen sınıflar: {model.names}")
    
except Exception as e:
    print(f"Model test hatası: {e}")
