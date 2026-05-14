import requests
import time

# Test videosu
video_path = 'uploads/test_video.mp4'
url = 'http://localhost:8000/predict'

try:
    # Video yükle
    print('Video yükleniyor...')
    with open(video_path, 'rb') as f:
        response = requests.post(url, files={'file': ('test_video.mp4', f, 'video/mp4')})

    if response.status_code == 200:
        data = response.json()
        print(f'Video yüklendi: {data}')
        
        filename = data.get('filename')
        session_id = 'test_session_' + str(int(time.time()))
        
        # Video metadata kontrolü
        print('Video metadata kontrol ediliyor...')
        time.sleep(2)
        
        meta_url = f'http://localhost:8000/video_metadata?filename={filename}&session_id={session_id}'
        meta_response = requests.get(meta_url)
        
        if meta_response.status_code == 200:
            meta_data = meta_response.json()
            print(f'Video metadata BAŞARILI:')
            print(f'  Status: {meta_data.get("status")}')
            print(f'  Tespitler: {len(meta_data.get("detections", []))}')
            print(f'  Özet: {meta_data.get("summary")}')
            print(f'  Frame: {meta_data.get("current_frame")}/{meta_data.get("total_frames")}')
        else:
            print(f'Metadata HATA: {meta_response.status_code}')
            print(meta_response.text[:200])
    else:
        print(f'HATA: {response.status_code}')
        print(response.text[:500])
except Exception as e:
    print(f'Exception: {e}')
    import traceback
    traceback.print_exc()
