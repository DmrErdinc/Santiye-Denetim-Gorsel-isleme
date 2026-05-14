import cv2
import numpy as np
import os

# Test video oluştur
output_path = 'uploads/test_video.mp4'

# Görsel boyutları
width, height = 640, 480
fps = 10
duration = 3  # saniye
total_frames = fps * duration

# Video writer
fourcc = cv2.VideoWriter_fourcc(*'mp4v')
out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

for i in range(total_frames):
    # Rastgele renkli frame
    frame = np.random.randint(0, 255, (height, width, 3), dtype=np.uint8)
    
    # Birkaç frame'e test görselini koyalım (ilk frame)
    if i == 0:
        try:
            img_path = 'construction safety_dataset/test/images/000005_jpg.rf.96e9379ccae638140c4a90fc4b700a2b.jpg'
            test_img = cv2.imread(img_path)
            if test_img is not None:
                test_img = cv2.resize(test_img, (width, height))
                frame = test_img
        except:
            pass
    
    out.write(frame)

out.release()
print(f'Test videosu oluşturuldu: {output_path}')
print(f'FPS: {fps}, Frame sayısı: {total_frames}, Süre: {duration}s')
