# app.py
import streamlit as st
import cv2
import tempfile
import time
import datetime
from detector import FireDetector
from alerter import send_telegram_alert
import config

# --- Sayfa Ayarları ---
st.set_page_config(page_title="Yangın Tespit Sistemi", page_icon="🔥", layout="wide")

st.title("🔥 Modüler Yangın ve Duman Tespit Sistemi")
st.write("YOLOv8 destekli gerçek zamanlı video analiz ve uyarı sistemi.")

# --- Kenar Çubuğu (Sidebar) ---
st.sidebar.header("Ayarlar ve Kontrol")
stop_button = st.sidebar.button("Analizi Durdur", type="primary")
st.sidebar.info(f"Alarm Soğuma Süresi: {config.ALERT_COOLDOWN} saniye")

# --- Modeli Yükle (Önbellekleme ile hızlandır) ---
@st.cache_resource
def load_detector():
    return FireDetector()

detector = load_detector()

# --- Durum Değişkenleri (Session State) ---
if 'last_alert_time' not in st.session_state:
    st.session_state['last_alert_time'] = 0
if 'log_history' not in st.session_state:
    st.session_state['log_history'] = [] # Logları tutacak liste

# --- Ana Arayüz Düzeni ---
col1, col2 = st.columns([2, 1]) # Sol taraf video, sağ taraf loglar

with col1:
    st.subheader("📹 Video Analizi")
    uploaded_file = st.file_uploader("Analiz edilecek bir video dosyası yükleyin (mp4, avi, mov)", type=['mp4', 'avi', 'mov'])
    video_placeholder = st.empty() # Videonun gösterileceği alan

with col2:
    st.subheader("📋 Canlı Tespit Günlüğü")
    log_placeholder = st.empty() # Logların gösterileceği alan

# --- Video İşleme Döngüsü ---
if uploaded_file is not None:
    # Streamlit yüklenen dosyayı bellekte tutar, OpenCV disıtan okumak ister.
    # Bu yüzden geçici bir dosyaya kaydediyoruz.
    tfile = tempfile.NamedTemporaryFile(delete=False)
    tfile.write(uploaded_file.read())
    video_path = tfile.name

    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        st.error("Hata: Video dosyası açılamadı.")
    else:
        st.toast("Video yüklendi, analiz başlıyor...", icon="🚀")
        
        while cap.isOpened() and not stop_button:
            success, frame = cap.read()
            if not success:
                st.info("Video analizi tamamlandı.")
                break

            # 1. Kareyi İşle (Detector modülü)
            processed_frame, detected_alarms = detector.process_frame(frame)

            # 2. Web Arayüzünde Göster
            # OpenCV BGR kullanır, Streamlit RGB ister. Renkleri düzeltiyoruz.
            frame_rgb = cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB)
            video_placeholder.image(frame_rgb, channels="RGB", use_column_width=True)

            # 3. Alarm ve Log Mantığı
            current_time = time.time()
            for alarm_class in detected_alarms:
                # Log mesajı oluştur
                now = datetime.datetime.now().strftime("%H:%M:%S")
                log_message = f"⏰ {now} | ⚠️ Tespit Edildi: **{alarm_class}**"
                
                # Logu geçmişe ekle (En yenisi en üstte)
                st.session_state['log_history'].insert(0, log_message)
                
                # Soğuma süresi kontrolü (Cooldown)
                if current_time - st.session_state['last_alert_time'] > config.ALERT_COOLDOWN:
                    st.toast(f"ALARM: {alarm_class} tespit edildi! Telegram gönderiliyor.", icon="🔥")
                    
                    # Telegram gönder (Alerter modülü)
                    send_telegram_alert(frame, alarm_class)
                    
                    st.session_state['last_alert_time'] = current_time
            
            # Logları ekrana bas (İlk 20 logu göster)
            log_text = "\n\n".join(st.session_state['log_history'][:20])
            log_placeholder.markdown(log_text)
            
            # Videoyu çok hızlı oynatmamak için küçük bir bekleme (isteğe bağlı)
            # time.sleep(0.01) 

        cap.release()
        tfile.close() # Geçici dosyayı kapat
else:
    video_placeholder.info("Lütfen başlamak için bir video yükleyin.")