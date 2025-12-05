# app.py
import streamlit as st
import cv2
import tempfile
import time
import datetime
import pandas as pd # Logları tablo olarak göstermek için
from detector import FireDetector
from alerter import send_telegram_alert
import config
import os

# --- Sayfa Yapılandırması (En başta olmalı) ---
st.set_page_config(
    page_title="Yangın Güvenlik Paneli",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- CSS ile Arayüzü Güzelleştirme ---
st.markdown("""
    <style>
        .stMetric {
            background-color: #f0f2f6;
            padding: 10px;
            border-radius: 10px;
        }
        div[data-testid="stSidebar"] {
            background-color: #1e1e1e;
        }
    </style>
""", unsafe_allow_html=True)

# --- Yardımcı Fonksiyonlar ---
@st.cache_resource
def load_detector():
    return FireDetector()

def init_session_state():
    """Oturum değişkenlerini başlatır."""
    if 'last_alert_time' not in st.session_state:
        st.session_state['last_alert_time'] = 0
    if 'log_history' not in st.session_state:
        # Logları DataFrame (Tablo) uyumlu tutalım
        st.session_state['log_history'] = [] 
    if 'total_alerts' not in st.session_state:
        st.session_state['total_alerts'] = 0

def render_sidebar():
    """Yan menüyü oluşturur."""
    st.sidebar.image("https://cdn-icons-png.flaticon.com/512/785/785116.png", width=100)
    st.sidebar.title("🔥 Kontrol Paneli")
    st.sidebar.markdown("---")
    
    # Dosya Yükleme
    st.sidebar.subheader("📂 Kaynak Seçimi")
    uploaded_file = st.sidebar.file_uploader("Video Yükle", type=['mp4', 'avi', 'mov'])
    
    st.sidebar.markdown("---")
    
    # Ayarlar
    st.sidebar.subheader("⚙️ Algılama Ayarları")
    # Hassasiyeti buradan değiştirelim
    conf_val = st.sidebar.slider("Güven Eşiği (Confidence)", 0.20, 1.0, config.CONF_THRESHOLD)
    
    st.sidebar.markdown("---")
    stop_btn = st.sidebar.button("⏹️ Analizi Durdur", type="primary", use_container_width=True)
    
    return uploaded_file, conf_val, stop_btn

def render_metrics():
    """Üst kısımdaki metrik kutucuklarını oluşturur."""
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        status_text = st.empty()
        status_text.metric("Sistem Durumu", "Beklemede", "⚪")
        
    with col2:
        alert_count = st.empty()
        alert_count.metric("Toplam Alarm", f"{st.session_state['total_alerts']}", "🚨")
        
    with col3:
        last_time = st.empty()
        last_time.metric("Son Tespit", "-", "🕒")
        
    with col4:
        fps_display = st.empty()
        fps_display.metric("FPS", "0", "⚡")
        
    return status_text, alert_count, last_time, fps_display

import os # En tepeye import os eklemeyi unutma!

def process_video(uploaded_file, conf_threshold, stop_button, metrics_placeholders):
    """Videonun işlendiği ana döngü - PRO VERSİYON"""
    status_text, alert_count_ph, last_time_ph, fps_ph = metrics_placeholders
    
    # --- ADIM 1: Dosyayı Güvenli Kaydetme (mkstemp Yöntemi) ---
    # Bu yöntem Windows'ta dosya yolu hatası vermez.
    try:
        tfile, tpath = tempfile.mkstemp(suffix='.mp4')
        with os.fdopen(tfile, 'wb') as f:
            f.write(uploaded_file.read())
        # Not: tpath artık dosyanın TAM YOLUDUR (C:\Users\...\Temp\tmpxyz.mp4)
    except Exception as e:
        st.error(f"Dosya oluşturma hatası: {e}")
        return

    # --- ADIM 2: Modeli Yükleme ---
    try:
        detector = load_detector()
    except Exception as e:
        st.error(f"Model yüklenemedi: {e}")
        return

    # --- ADIM 3: Videoyu Açma ---
    cap = cv2.VideoCapture(tpath)
    
    # Arayüzü Hazırla
    col_video, col_logs = st.columns([3, 1])
    with col_video:
        st.subheader("📡 Canlı İzleme")
        video_placeholder = st.empty()
    with col_logs:
        st.subheader("📋 Olay Günlüğü")
        log_placeholder = st.empty()

    if not cap.isOpened():
        st.error(f"HATA: OpenCV videoyu açamadı.\nDosya Yolu: {tpath}")
        # Geçici dosyayı temizle
        os.remove(tpath)
        return

    # --- ADIM 4: Analiz Başlıyor ---
    status_text.metric("Sistem Durumu", "Analiz Ediliyor", "🟢 Aktif")
    prev_time = 0
    frame_counter = 0
    
    while cap.isOpened() and not stop_button:
        success, frame = cap.read()
        if not success:
            status_text.metric("Sistem Durumu", "Tamamlandı", "🏁 Bitti")
            break

        frame_counter += 1
        
        # FPS'i her karede değil, 5 karede bir güncelle (Performans için)
        if frame_counter % 5 == 0:
            curr_time = time.time()
            fps = 1 / (curr_time - prev_time) if prev_time > 0 else 0
            prev_time = curr_time
            fps_ph.metric("FPS", f"{int(fps)}")

        # 1. Ayarları Güncelle
        config.CONF_THRESHOLD = conf_threshold

        # 2. İşleme (Hata yakalamalı)
        try:
            processed_frame, detected_alarms = detector.process_frame(frame)
        except Exception as e:
            st.error(f"Model hatası: {e}")
            break

        # 3. Görselleştirme
        frame_rgb = cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB)
        video_placeholder.image(frame_rgb, channels="RGB", use_column_width=True)

        # 4. Alarm Mantığı
        if detected_alarms:
            now_str = datetime.datetime.now().strftime("%H:%M:%S")
            curr_metric_time = time.time() # Döngü içi zaman
            
            for alarm_class in detected_alarms:
                # Metrikleri artır
                st.session_state['total_alerts'] += 1
                alert_count_ph.metric("Toplam Alarm", f"{st.session_state['total_alerts']}", delta=1, delta_color="inverse")
                last_time_ph.metric("Son Tespit", now_str)
                
                # Log Ekle
                new_log = {"Saat": now_str, "Tür": alarm_class, "Durum": "⚠️ TESPİT EDİLDİ"}
                st.session_state['log_history'].insert(0, new_log)

                # Telegram Gönderimi (Hata olsa bile programı durdurma)
                if curr_metric_time - st.session_state['last_alert_time'] > config.ALERT_COOLDOWN:
                    st.toast(f"ALARM: {alarm_class} için Telegram gönderiliyor...", icon="🔥")
                    try:
                        send_telegram_alert(frame, alarm_class)
                    except Exception as e:
                        print(f"Telegram hatası (Göz ardı edildi): {e}")
                    
                    st.session_state['last_alert_time'] = curr_metric_time

            # Log Tablosunu Güncelle
            if st.session_state['log_history']:
                df = pd.DataFrame(st.session_state['log_history'])
                log_placeholder.dataframe(df.head(15), use_container_width=True, hide_index=True)
        else:
             # Alarm yoksa sadece tabloyu sabit tut
            if st.session_state['log_history']:
                df = pd.DataFrame(st.session_state['log_history'])
                log_placeholder.dataframe(df.head(15), use_container_width=True, hide_index=True)

    cap.release()
    try:
        os.remove(tpath) # İş bitince dosyayı temizle
    except:
        pass
# --- Ana Çalışma Bloğu ---
def main():
    init_session_state()
    
    # 1. Yan Menü
    uploaded_file, conf_val, stop_btn = render_sidebar()
    
    st.title("🛡️ Akıllı Yangın Güvenlik Sistemi")
    st.markdown("Yapay zeka destekli otonom izleme ve erken uyarı paneli.")
    st.divider()

    # 2. Üst Metrikler (Placeholder olarak oluşturulur)
    metrics_placeholders = render_metrics()
    
    st.divider()

    # 3. Ana İşlem
    if uploaded_file is not None:
        process_video(uploaded_file, conf_val, stop_btn, metrics_placeholders)
    else:
        st.info("👈 Lütfen başlamak için sol menüden bir video yükleyin.")
        st.image("https://media.istockphoto.com/id/1339130768/vector/cctv-camera-line-icon-security-system-linear-concept-vector-illustration.jpg?s=612x612&w=0&k=20&c=XpXJ9d3A3lS1T9f9e8aH6z4b_7g1J5f_8u8v8w8t8s8=", width=400)

if __name__ == "__main__":
    main()