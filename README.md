# SAĞ SALİM — PPE Detection & Occupational Safety

**Computer vision · Python · YOLO · OpenCV · FastAPI**

An AI-based occupational safety prototype that detects personal protective equipment and site objects in images, videos and live camera streams. The project combines model inference, video processing and a browser-based monitoring interface.

> Research and demonstration software. Detection results can contain false positives and false negatives; this tool does not replace qualified safety inspections.

[Developer portfolio](https://github.com/DmrErdinc)

## Türkçe proje açıklaması

SAĞ SALİM, iş sahalarında kişisel koruyucu ekipman kullanımını yapay zeka ile denetleyen bir web uygulamasıdır. YOLO tabanlı model ile görsel, video ve kamera görüntülerinde kask, maske, güvenlik yeleği, personel, araç ve iş makinesi gibi nesneler tespit edilir.

## Ekran Görüntüleri

![SAĞ SALİM ana ekran](<./SAĞ SALİM - İş Güvenliği Denetimi - Brave 14.05.2026 02_51_34.png>)

![SAĞ SALİM analiz ekranı](<./SAĞ SALİM - İş Güvenliği Denetimi - Brave 14.05.2026 02_51_44.png>)

![SAĞ SALİM sonuç ekranı](<./SAĞ SALİM - İş Güvenliği Denetimi - Brave 14.05.2026 02_51_52.png>)

## Özellikler

- Görsel yükleyerek iş güvenliği ekipmanı tespiti
- Video dosyası üzerinden kare kare analiz
- Canlı kamera görüntüsünden anlık denetim
- Tespit edilen nesneler için Türkçe sonuç özeti
- İhlal durumlarında arayüz üzerinden uyarı ve bulgu gösterimi
- FastAPI tabanlı backend ve sade web arayüzü

## Tespit Edilen Sınıflar

- Kask
- Maske
- Kask yok
- Maske yok
- Güvenlik yeleği
- Güvenlik yeleği yok
- Personel
- Güvenlik dubası
- Makine
- Araç

## Kullanılan Teknolojiler

- Python
- FastAPI
- Ultralytics YOLO
- OpenCV
- NumPy
- HTML, CSS ve JavaScript

## Kurulum

Projeyi bilgisayarınıza aldıktan sonra gerekli Python paketlerini yükleyin:

```bash
pip install -r requirements.txt
```

Model dosyasının proje ana dizininde bulunduğundan emin olun:

```text
best.pt
```

## Çalıştırma

Uygulamayı başlatmak için:

```bash
python api.py
```

Alternatif olarak:

```bash
uvicorn api:app --host 0.0.0.0 --port 8000 --reload
```

Ardından tarayıcıdan şu adrese gidin:

```text
http://localhost:8000
```

## API Uç Noktaları

- `GET /` - Web arayüzünü açar
- `POST /predict` - Görsel veya video dosyası yükleyerek analiz başlatır
- `POST /predict_frame` - Kameradan gelen tek kareyi analiz eder
- `GET /video_feed` - Video analiz akışını döndürür
- `GET /webcam_feed` - Sunucu kamerasından canlı analiz akışı döndürür
- `GET /video_frame` - Videodan belirli bir kareyi analiz eder
- `GET /video_metadata` - Video analiz sonuçlarını döndürür
- `GET /clear_metadata` - Video analiz oturum verisini temizler

## Proje Yapısı

```text
PPE-Detection/
├── api.py
├── best.pt
├── train.py
├── requirements.txt
├── static/
│   ├── index.html
│   ├── script.js
│   └── style.css
├── uploads/
├── egitim_sonuclari/
├── construction safety_dataset/
└── README.md
```

## Model Eğitimi

Modeli yeniden eğitmek için:

```bash
python train.py
```

Eğitim çıktıları `egitim_sonuclari/` klasöründe tutulur.

## Notlar

- `best.pt` dosyası uygulamanın çalışması için gereklidir.
- Video ve canlı kamera analizinde işlemci gücüne bağlı olarak gecikme yaşanabilir.
- Kamera kullanımı için tarayıcı kamera izni verilmelidir.
- GitHub'a yüklerken ekran görüntülerinin README ile aynı dizinde kalması, görsellerin doğru görünmesi için önemlidir.
