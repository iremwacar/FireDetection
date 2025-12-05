# --- Telegram Ayarları ---
# DİKKAT: Bu dosyayı başkalarıyla paylaşırken tokenları gizle!
TELEGRAM_TOKEN = "8503886768:AAH5U5SqFGoR9X_djfkiEb5Ak5dPx53-HOg"
CHAT_ID = "8140423286"

# --- Sistem Ayarları ---
MODEL_PATH = 'best.pt'     # Model dosyasının adı
CONF_THRESHOLD = 0.50      # Güven eşiği (%50 altını görmezden gel)
ALERT_COOLDOWN = 15        # İki alarm arası bekleme süresi (saniye)

# Hangi sınıflar için alarm çalınsın?
# Modelindeki sınıf isimleriyle birebir aynı olmalı (örn: 'Fire', 'Smoke')
ALARM_CLASSES = ['Fire', 'Smoke']