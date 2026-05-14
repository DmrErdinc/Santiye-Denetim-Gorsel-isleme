

from ultralytics import YOLO
import torch
import os
import shutil

# ===============================
# GPU BELLEK TEMİZLİĞİ
# ===============================
torch.cuda.empty_cache()

# GPU durumunu kontrol et
if torch.cuda.is_available():
    gpu_adi = torch.cuda.get_device_name(0)
    gpu_bellek = torch.cuda.get_device_properties(0).total_mem / (1024**3)
    print(f"✅ GPU bulundu: {gpu_adi} ({gpu_bellek:.1f} GB)")
else:
    print("⚠️ GPU bulunamadı! Eğitim CPU üzerinde çok yavaş olacaktır.")
    print("   Kaggle veya Google Colab kullanmanız önerilir.")

# ===============================
# VERİ SETİ KONTROLÜ
# ===============================
proje_dizini = os.path.dirname(os.path.abspath(__file__))
veri_seti_dizini = os.path.join(proje_dizini, "construction safety_dataset")
yaml_dosyasi = os.path.join(veri_seti_dizini, "data.yaml")

# Veri setinin mevcut olduğunu kontrol et
if not os.path.exists(veri_seti_dizini):
    print(f"❌ Veri seti bulunamadı: {veri_seti_dizini}")
    print("   Roboflow'dan indirip 'construction safety_dataset' klasörüne yerleştirin.")
    exit(1)

if not os.path.exists(yaml_dosyasi):
    print(f"❌ Yapılandırma dosyası bulunamadı: {yaml_dosyasi}")
    exit(1)

# Veri seti istatistiklerini göster
egitim_sayisi = len(os.listdir(os.path.join(veri_seti_dizini, "train", "images")))
dogrulama_sayisi = len(os.listdir(os.path.join(veri_seti_dizini, "valid", "images")))
test_sayisi = len(os.listdir(os.path.join(veri_seti_dizini, "test", "images")))

print(f"\n📦 Veri seti yüklendi: {veri_seti_dizini}")
print(f"   Eğitim:    {egitim_sayisi} görsel")
print(f"   Doğrulama: {dogrulama_sayisi} görsel")
print(f"   Test:      {test_sayisi} görsel")

# ===============================
# TEMEL MODELİ YÜKLE
# ===============================

print("\n🔄 Temel model (yolov8s.pt) yükleniyor...")
model = YOLO("yolov8s.pt")

# ===============================
# MODEL EĞİTİMİ
# ===============================
print("\n🚀 Eğitim başlıyor...\n")

results = model.train(
    data=yaml_dosyasi,             # Veri seti yapılandırma dosyası
    epochs=100,                    # Toplam eğitim turu
    imgsz=640,                     # Görsel boyutu (Roboflow 640x640 ile uyumlu)
    batch=16,                      # Her turda işlenecek görsel sayısı (GPU belleğine göre ayarlayın)
    patience=30,                   # İyileşme olmazsa erken durdurma (early stopping)

    # === Optimizasyon Ayarları ===
    optimizer='AdamW',             # Optimizasyon algoritması
    lr0=0.0008,                    # Başlangıç öğrenme hızı
    lrf=0.01,                      # Son öğrenme hızı oranı
    weight_decay=0.0005,           # Ağırlık azalması (aşırı öğrenmeyi önler)
    cos_lr=True,                   # Kosinüs öğrenme hızı programı
    warmup_epochs=5,               # Isınma turu (yavaş başlangıç)

    # === Veri Artırma (Augmentation) Ayarları ===
    fliplr=0.5,                    # Yatay çevirme olasılığı (%50)

    scale=0.2,                     # Yakınlaştırma/uzaklaştırma (0-%20)
    translate=0.1,                 # Kaydırma oranı

    degrees=12,                    # Döndürme açısı (-12° ile +12° arası)
    shear=2.0,                     # Kesme dönüşümü (±2°)

    hsv_h=0.015,                   # Renk tonu değişimi (±15°)
    hsv_s=0.2,                     # Renk doygunluğu değişimi (±%20)
    hsv_v=0.25,                    # Parlaklık değişimi (±%25)

    perspective=0.0,               # Perspektif dönüşümü (kapalı)

    mosaic=1.0,                    # Mozaik veri artırma (aktif)
    close_mosaic=15,               # Son 15 turda mozaik kapatılır

    erasing=0.3,                   # Rastgele silme (Cutout benzeri, %30 olasılık)

    # === Performans Ayarları ===
    workers=2,                     # Veri yükleme iş parçacığı sayısı
    amp=True,                      # Otomatik karma hassasiyet (hız artışı)
    cache=True,                    # Veri setini RAM'e önbelleğe al
    multi_scale=False              # Çoklu ölçek eğitimi (Roboflow zaten boyutlandırdı)
)

# ===============================
# EN İYİ MODEL İLE DOĞRULAMA
# ===============================
print("\n" + "=" * 50)
print("  DOĞRULAMA AŞAMASI BAŞLIYOR")
print("=" * 50 + "\n")

en_iyi_model_yolu = os.path.join(results.save_dir, "best.pt")
model = YOLO(en_iyi_model_yolu)

metrikler = model.val(
    data=yaml_dosyasi,             # Aynı veri seti yapılandırması
    split="val",                   # Doğrulama seti üzerinde test et
    plots=True,                    # Grafikleri oluştur (confusion matrix vb.)
    conf=0.25,                     # Minimum güven eşiği
    iou=0.6                        # IoU eşiği (kesişim/birleşim oranı)
)

# ===============================
# SONUÇLARI GÖSTER
# ===============================
print("\n" + "=" * 50)
print("  EĞİTİM TAMAMLANDI!")
print("=" * 50)
print(f"\n📁 Model konumu: {en_iyi_model_yolu}")
print(f"📊 mAP50:        {metrikler.box.map50:.4f}")
print(f"📊 mAP50-95:     {metrikler.box.map:.4f}")
print(f"📊 Precision:    {metrikler.box.mp:.4f}")
print(f"📊 Recall:       {metrikler.box.mr:.4f}")

# ===============================
# EN İYİ MODELİ PROJE DİZİNİNE KOPYALA
# ===============================
hedef_yol = os.path.join(proje_dizini, "best.pt")

cevap = input(f"\n🔄 En iyi model '{hedef_yol}' konumuna kopyalansın mı? (e/h): ").strip().lower()
if cevap == 'e':
    shutil.copy2(en_iyi_model_yolu, hedef_yol)
    print(f"✅ Model başarıyla kopyalandı: {hedef_yol}")
else:
    print(f"ℹ️  Model kopyalanmadı. Manuel olarak buradan kopyalayabilirsiniz:")
    print(f"   {en_iyi_model_yolu}")

print("\n🎉 İşlem tamamlandı!")
