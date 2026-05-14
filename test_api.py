import requests
import os

# Test görseli
img_path = 'construction safety_dataset/test/images/000005_jpg.rf.96e9379ccae638140c4a90fc4b700a2b.jpg'
url = 'http://localhost:8000/predict'

try:
    with open(img_path, 'rb') as f:
        response = requests.post(url, files={'file': f})

    if response.status_code == 200:
        data = response.json()
        print('Görsel analizi BAŞARILI')
        print(f'Tespit sayısı: {len(data["detections"])}')
        print(f'Özet: {data["summary"]}')
    else:
        print(f'HATA: {response.status_code}')
        print(response.text)
except Exception as e:
    print(f'Exception: {e}')
