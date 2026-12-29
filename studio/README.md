Fırsat video stüdyosu (The Ilham Files)
- Çalıştırma: cd studio && python3 deal.py <anahtar> [stills: 4.0,9.0]
- deal.py içindeki DEALS sözlüğüne o günün 3 ürününü yaz (img: deals/<ad>.png, h≈400-500).
- Çıktı: deals/firsat_<ad>.mp4 (1080x1920, 12,5 sn, müzik içinde). Yayın için ../v/ klasörüne kopyala, push et.
- Bağımlılık: numpy, opencv (cv2), Pillow, ffmpeg; fontlar Anton + Inter (sistem yolları gen3.py başında).
