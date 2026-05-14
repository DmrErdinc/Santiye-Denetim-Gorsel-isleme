import requests
import time

# Test videosu
video_path = 'uploads/test_video.mp4'
base_url = 'http://localhost:8000'
session_id = 'test_session_' + str(int(time.time()))

try:
    # Video yükle
    print('Video yükleniyor...')
    with open(video_path, 'rb') as f:
        response = requests.post(f'{base_url}/predict', files={'file': ('test_video.mp4', f, 'video/mp4')})

    if response.status_code == 200:
        data = response.json()
        filename = data.get('filename')
        print(f'Video yüklendi: {filename}')
        
        # Video frame testi - Tek bir frame al
        print('Video frame testi yapılıyor...')
        frame_url = f'{base_url}/video_frame?filename={filename}&frame_idx=0&session_id={session_id}'
        frame_response = requests.get(frame_url)
        
        if frame_response.status_code == 200:
            print(f'Frame analizi BAŞARILI: {len(frame_response.content)} bytes')
            
            # Metadata tekrar kontrol et
            meta_url = f'{base_url}/video_metadata?filename={filename}&session_id={session_id}'
            meta_response = requests.get(meta_url)
            
            if meta_response.status_code == 200:
                meta_data = meta_response.json()
                print(f'\nAnaliz Sonuçları:')
                print(f'  Status: {meta_data.get("status")}')
                print(f'  Tespit sayısı: {len(meta_data.get("detections", []))}')
                print(f'  Özet: {meta_data.get("summary")}')
                print(f'  Frame: {meta_data.get("current_frame")}/{meta_data.get("total_frames")}')
                print(f'  FPS: {meta_data.get("fps")}')
            else:
                print(f'Metadata HATA: {meta_response.status_code}')
        else:
            print(f'Frame HATA: {frame_response.status_code}')
            print(frame_response.text[:200])
    else:
        print(f'HATA: {response.status_code}')
        print(response.text[:500])
except Exception as e:
    print(f'Exception: {e}')
    import traceback
    traceback.print_exc()
