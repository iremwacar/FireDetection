import os
import uuid
import time
import datetime
import pandas as pd

# --- 1. SİSTEM AYARLARI ---
# GPU çakışmalarını ve donmaları önlemek için kritik
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

import streamlit as st
import cv2
from detector import FireDetector
from alerter import send_telegram_alert
import config

# --- 2. SAYFA AYARLARI ---
st.set_page_config(page_title="Yangın Güvenlik Paneli", page_icon="🛡️", layout="wide")

# CSS: Sadece gerekli minimal stil
st.markdown("""
    <style>
        div[data-testid="stSidebar"] {background-color: #1e1e1e;}
    </style>
""", unsafe_allow_html=True)

# --- 3. YARDIMCI FONKSİYONLAR ---
@st.cache_resource
def load_detector():
    return FireDetector()

def save_uploaded_file(uploaded_file):
    """Videoyu 'temp_videos' klasörüne benzersiz isimle kaydeder."""
    if not os.path.exists("temp_videos"):
        os.makedirs("temp_videos")
    ext = uploaded_file.name.split('.')[-1]
    unique_name = f"temp_videos/video_{uuid.uuid4().hex}.{ext}"
    with open(unique_name, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return unique_name

def process_video(video_path, conf_val, stop_btn):
    # Model Yükleme
    try:
        detector = load_detector()
    except Exception as e:
        st.error(f"❌ Model Hatası: {e}")
        return

    # Video Açma
    cap = cv2.VideoCapture(video_path)
    
    # ARAYÜZ YERLEŞİMİ: Sadece Video ve Loglar (Üst panel silindi)
    col_vid, col_log = st.columns([3, 1])
    with col_vid: 
        st.subheader("📡 Canlı İzleme")
        video_spot = st.empty()
    with col_log: 
        st.subheader("📋 Olay Günlüğü")
        log_spot = st.empty()

    if not cap.isOpened():
        st.error(f"❌ Video açılamadı: {video_path}")
        return

    # --- ANALİZ DÖNGÜSÜ ---
    try:
        while cap.isOpened() and not stop_btn:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Ayarı anlık güncelle
            config.CONF_THRESHOLD = conf_val

            # Görüntü İşleme
            try:
                processed_frame, alarms = detector.process_frame(frame)
            except:
                continue

            # Ekrana Bas (BGR -> RGB)
            video_spot.image(cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB), channels="RGB", use_column_width=True)

            # --- ALARM MANTIĞI ---
            if alarms:
                now_str = datetime.datetime.now().strftime("%H:%M:%S")
                detected_type = str(alarms[0])
                
                # Log Ekle
                new_entry = {
                    "Saat": now_str, 
                    "Tür": detected_type, 
                    "Durum": "⚠️ TESPİT"
                }
                st.session_state['logs'].insert(0, new_entry)
                
                # Telegram
                if time.time() - st.session_state['last_alert'] > config.ALERT_COOLDOWN:
                    try:
                        send_telegram_alert(processed_frame, detected_type)
                        st.toast(f"🚨 {detected_type} bildirimi gönderildi!", icon="📨")
                    except: pass
                    st.session_state['last_alert'] = time.time()
                
                # Tabloyu güncelle
                display_df = pd.DataFrame(st.session_state['logs'])
                if not display_df.empty:
                    log_spot.dataframe(display_df[['Saat', 'Tür', 'Durum']].head(15), hide_index=True)

            else:
                # Alarm yoksa tablo sabit kalsın
                if st.session_state['logs']:
                    display_df = pd.DataFrame(st.session_state['logs'])
                    if not display_df.empty:
                        log_spot.dataframe(display_df[['Saat', 'Tür', 'Durum']].head(15), hide_index=True)

    except Exception as e:
        st.error(f"⚠️ Hata: {e}")
    
    finally:
        cap.release()
        try:
            if os.path.exists(video_path): os.remove(video_path)
        except: pass

# --- ANA PROGRAM ---
def main():
    # Hafıza Başlatma
    if 'logs' not in st.session_state: st.session_state['logs'] = []
    if 'last_alert' not in st.session_state: st.session_state['last_alert'] = 0

    # Temizlik (Eski hatalı logları siler)
    if st.session_state['logs'] and 'Durum' not in st.session_state['logs'][0]:
        st.session_state['logs'] = []

    # --- YAN MENÜ ---
    st.sidebar.title("🔥 Kontrol Paneli")
    uploaded = st.sidebar.file_uploader("Video Seç", type=['mp4', 'avi'])
    
    # İYİLEŞTİRME: Varsayılan hassasiyeti 0.25 yaptık (Daha iyi tespit için)
    # 0.25 değeri daha küçük dumanları ve uzak ateşleri yakalamanı sağlar.
    conf = st.sidebar.slider("Hassasiyet", 0.1, 1.0, 0.25)
    
    stop = st.sidebar.button("⏹️ Durdur", type="primary", use_container_width=True)

    # --- ANA EKRAN ---
    st.title("🛡️ Akıllı Yangın Sistemi")
    st.divider()
    
    # Not: Üstteki metrik panelleri tamamen kaldırıldı.

    if uploaded:
        try:
            video_path = save_uploaded_file(uploaded)
            process_video(video_path, conf, stop)
        except Exception as e:
            st.error(f"Başlangıç Hatası: {e}")
    else:
        st.info("👈 Başlamak için sol menüden video yükleyin.")

if __name__ == "__main__":
    main()