# 🔥 Derin Öğrenme Destekli Gerçek Zamanlı Yangın ve Duman Tespit Sistemi

Bu proje, YOLOv8 derin öğrenme mimarisini kullanarak video kaynaklarından gerçek zamanlı yangın ve duman tespiti yapar. Tespit anında kullanıcıya görsel arayüz üzerinden log sunar ve Telegram API aracılığıyla anlık, fotoğraflı mobil bildirim gönderir.

## 🚀 Özellikler

- **Gerçek Zamanlı Tespit:** YOLOv8n modeli ile yüksek FPS değerlerinde yangın ve duman ayrımı.
- **Akıllı Uyarı Sistemi:** Yangın veya duman tespit edildiğinde Telegram üzerinden anlık fotoğraf gönderimi.
- **Modüler Web Arayüzü:** Streamlit tabanlı, kullanıcı dostu kontrol paneli.
- **Canlı Metrikler:** Toplam alarm sayısı, FPS ve son tespit zamanı takibi.
- **Soğuma (Cooldown) Mekanizması:** Bildirim spamını önlemek için akıllı zamanlayıcı.

## 🛠️ Kullanılan Teknolojiler

- **Dil:** Python 3.9+
- **Yapay Zeka:** Ultralytics YOLOv8
- **Görüntü İşleme:** OpenCV
- **Arayüz:** Streamlit
- **Haberleşme:** Telegram Bot API
- **Veri Seti:** D-Fire Dataset

## 📂 Proje Yapısı

```bash
YanginTespitSistemi/
├── app.py           # Ana uygulama (Web Arayüzü)
├── detector.py      # Görüntü işleme ve YOLO motoru
├── alerter.py       # Telegram bildirim modülü
├── config.py        # Sistem ayarları ve tokenlar
├── requirements.txt # Kütüphane bağımlılıkları
└── best.pt          # Eğitilmiş Model Dosyası