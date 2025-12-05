# detector.py
from ultralytics import YOLO
import cv2
import config

class FireDetector:
    def __init__(self):
        """Modeli başlatır."""
        print("[DETECTOR] YOLO modeli yükleniyor...")
        self.model = YOLO(config.MODEL_PATH)
        print("[DETECTOR] Model hazır.")

    def process_frame(self, frame):
        """
        Bir görüntü karesini alır, analiz eder, çizimleri yapar ve
        tespit edilen önemli sınıfları döndürür.
        """
        # 1. Tahmin Yap
        results = self.model(frame, verbose=False, conf=config.CONF_THRESHOLD)
        result = results[0]

        detected_alarms = [] # Bu karede alarm verilecek ne bulundu?

        # 2. Sonuçları İşle ve Çiz
        for box in result.boxes:
            confidence = float(box.conf[0])
            cls_id = int(box.cls[0])
            class_name = self.model.names[cls_id]

            # Çizim renklerini belirle (Yangın kırmızı, diğerleri sarı)
            # Renk Ayarları (BGR formatında: Blue, Green, Red)
            if class_name == 'Fire':
                color = (0, 0, 255)      # Kırmızı (Ateş)
            elif class_name == 'Smoke':
                color = (200, 200, 200)  # Gri/Beyazımsı (Duman)
            else:
                color = (0, 255, 255)    # Sarı (Bilinmeyen)
            # -------------------------

            # Kutu koordinatları
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            
            # Kare üzerine çiz
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 3)
            label = f"{class_name} {confidence:.2f}"
            
            # Etiket arka planı (daha okunaklı olması için)
            t_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0]
            cv2.rectangle(frame, (x1, y1), (x1 + t_size[0], y1 - t_size[1] - 5), color, -1)
            cv2.putText(frame, label, (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,255,255), 2)

            # Alarm listesine ekle (Eğer config'de alarm sınıfı olarak tanımlıysa)
            if class_name in config.ALARM_CLASSES and class_name not in detected_alarms:
                detected_alarms.append(class_name)

        return frame, detected_alarms