# iOS Telefon Kamerası Kurulum Notları

Bu pakette telefon kamerası için şu değişiklikler yapıldı:

- `api.py` içine `/predict_frame` endpoint'i eklendi.
- `static/script.js` içindeki `startWebcam()` artık sunucunun kamerasını değil, telefon tarayıcısının kamerasını `navigator.mediaDevices.getUserMedia()` ile açar.
- Kamera görüntüsü canvas ile kare kare alınır ve `/predict_frame` endpoint'ine gönderilir.
- `static/index.html` içine gizli `video` ve `canvas` alanları eklendi.
- `static/style.css` içine kamera için yardımcı stiller eklendi.

## En kritik nokta

iPhone kamera izni `http://192.168.x.x:8000` gibi düz HTTP LAN adreslerinde çalışmaz. iOS tarayıcı kamera izni için HTTPS ister.

En kolay test yöntemi:

```bash
pip install -r requirements.txt
python api.py
```

Ayrı terminalde:

```bash
ngrok http 8000
```

Ngrok'un verdiği `https://...ngrok-free.app` adresini iPhone Safari'de açın. Sonra "Canlı Kamera" butonuna basın.

## Alternatif

Projeyi HTTPS destekli bir domain/VPS üzerinde çalıştırırsanız da kamera izni gelir.
