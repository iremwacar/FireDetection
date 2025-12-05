# alerter.py
import requests
import cv2
import os
import config # Ayarları içe aktar

def send_telegram_alert(frame, detection_type):
    """
    Belirtilen tespit türü için Telegram'a fotoğraflı uyarı gönderir.
    frame: Gönderilecek görüntü karesi (OpenCV formatında)
    detection_type: Tespit edilen nesne (örn: 'Yangın')
    """
    print(f"[ALARM] {detection_type} için Telegram gönderiliyor...")
    temp_img_name = "temp_alert_frame.jpg"

    try:
        # 1. Metin Mesajı Gönder
        message = f"🚨 ACİL DURUM! Video analizinde {detection_type.upper()} tespit edildi! 🚨"
        url_msg = f"https://api.telegram.org/bot{config.TELEGRAM_TOKEN}/sendMessage"
        params = {'chat_id': config.CHAT_ID, 'text': message}
        requests.get(url_msg, params=params)

        # 2. Fotoğraf Gönder
        # Kareyi geçici olarak diske kaydet
        cv2.imwrite(temp_img_name, frame)
        
        # Dosyayı okuyup API'ye gönder
        url_photo = f"https://api.telegram.org/bot{config.TELEGRAM_TOKEN}/sendPhoto"
        with open(temp_img_name, "rb") as photo_file:
            files = {'photo': photo_file}
            data = {'chat_id': config.CHAT_ID}
            requests.post(url_photo, files=files, data=data)
        
        print("[ALARM] ✅ Telegram bildirimi başarıyla gönderildi.")

    except Exception as e:
        print(f"[ALARM] ❌ Hata oluştu: {e}")
    
    finally:
        # Geçici dosyayı temizle
        if os.path.exists(temp_img_name):
            os.remove(temp_img_name)