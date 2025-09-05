import cv2
import numpy as np
import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
from datetime import datetime

class SuperFastPersonCounter:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Super Fast Person Counter - Movement Detection")
        self.root.geometry("1200x800")
        self.root.configure(bg='#2c3e50')
        
        # Video stream variables
        self.cap = None
        self.is_running = False
        self.video_url = "http://192.168.1.105:4747/video"
        
        # Movement detection
        self.background_subtractor = cv2.createBackgroundSubtractorMOG2(detectShadows=True)
        self.previous_frame = None
        
        # Counting variables
        self.total_count = 0
        self.current_count = 0
        self.counting_line = None
        self.tracking_objects = {}
        self.next_id = 0
        self.direction_counts = {'in': 0, 'out': 0}
        self.net_count = 0  # Net sayı (giren - çıkan)
        self.people_inside = 0  # İçerideki kişi sayısı
        self.counted_people = set()  # Sayılan kişileri hafızada tut
        self.last_count_time = time.time()  # Son sayım zamanı
        
        # Performance variables - Maksimum hız
        self.frame_skip = 1  # Her frame'de işle
        self.frame_count = 0
        self.last_detection_time = 0
        self.detection_interval = 0.03  # 30ms - çok hızlı tespit
        self.resized_width = 320  # Çok küçük
        self.resized_height = 240
        
        # FPS variables
        self.fps_counter = 0
        self.fps_start_time = time.time()
        self.current_fps = 0
        
        # UI variables
        self.setup_ui()
        
    def setup_ui(self):
        """Kullanıcı arayüzünü oluştur"""
        # Ana frame
        main_frame = tk.Frame(self.root, bg='#2c3e50')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Sol panel - Kontroller
        left_panel = tk.Frame(main_frame, bg='#34495e', width=300)
        left_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        left_panel.pack_propagate(False)
        
        # Başlık
        title_label = tk.Label(left_panel, text="Professional Person Counter", 
                              font=('Arial', 18, 'bold'), fg='#3498db', bg='#34495e')
        title_label.pack(pady=20)
        
        # Alt başlık
        subtitle_label = tk.Label(left_panel, text="Real-time Detection & Counting", 
                                 font=('Arial', 10), fg='#95a5a6', bg='#34495e')
        subtitle_label.pack(pady=(0, 20))
        
        # Video URL
        tk.Label(left_panel, text="Video URL:", font=('Arial', 10, 'bold'), 
                fg='white', bg='#34495e').pack(anchor='w', padx=10)
        self.url_entry = tk.Entry(left_panel, width=35, font=('Arial', 9))
        self.url_entry.pack(pady=(0, 10), padx=10)
        self.url_entry.insert(0, self.video_url)
        
        # Butonlar
        button_frame = tk.Frame(left_panel, bg='#34495e')
        button_frame.pack(pady=10)
        
        self.start_button = tk.Button(button_frame, text="Başlat", command=self.start_detection,
                                     bg='#27ae60', fg='white', font=('Arial', 10, 'bold'),
                                     width=10, height=2)
        self.start_button.pack(side=tk.LEFT, padx=5)
        
        self.stop_button = tk.Button(button_frame, text="Durdur", command=self.stop_detection,
                                    bg='#e74c3c', fg='white', font=('Arial', 10, 'bold'),
                                    width=10, height=2, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=5)
        
        self.reset_button = tk.Button(button_frame, text="Sıfırla", command=self.reset_counters,
                                     bg='#f39c12', fg='white', font=('Arial', 10, 'bold'),
                                     width=10, height=2)
        self.reset_button.pack(side=tk.LEFT, padx=5)
        
        # İstatistikler
        stats_frame = tk.Frame(left_panel, bg='#2c3e50', relief=tk.RAISED, bd=2)
        stats_frame.pack(pady=20, padx=10, fill=tk.X)
        
        tk.Label(stats_frame, text="📊 İSTATİSTİKLER", font=('Arial', 14, 'bold'), 
                fg='#ecf0f1', bg='#2c3e50').pack(pady=10)
        
        # Toplam geçiş
        total_frame = tk.Frame(stats_frame, bg='#2c3e50')
        total_frame.pack(fill=tk.X, padx=10, pady=5)
        tk.Label(total_frame, text="🔄 Toplam Geçiş:", font=('Arial', 11, 'bold'), 
                fg='#3498db', bg='#2c3e50').pack(side=tk.LEFT)
        self.total_label = tk.Label(total_frame, text="0", font=('Arial', 12, 'bold'), 
                                   fg='#3498db', bg='#2c3e50')
        self.total_label.pack(side=tk.RIGHT)
        
        # Giriş
        in_frame = tk.Frame(stats_frame, bg='#2c3e50')
        in_frame.pack(fill=tk.X, padx=10, pady=5)
        tk.Label(in_frame, text="⬆️ Giriş:", font=('Arial', 11, 'bold'), 
                fg='#27ae60', bg='#2c3e50').pack(side=tk.LEFT)
        self.in_label = tk.Label(in_frame, text="0", font=('Arial', 12, 'bold'), 
                                fg='#27ae60', bg='#2c3e50')
        self.in_label.pack(side=tk.RIGHT)
        
        # Çıkış
        out_frame = tk.Frame(stats_frame, bg='#2c3e50')
        out_frame.pack(fill=tk.X, padx=10, pady=5)
        tk.Label(out_frame, text="⬇️ Çıkış:", font=('Arial', 11, 'bold'), 
                fg='#e74c3c', bg='#2c3e50').pack(side=tk.LEFT)
        self.out_label = tk.Label(out_frame, text="0", font=('Arial', 12, 'bold'), 
                                 fg='#e74c3c', bg='#2c3e50')
        self.out_label.pack(side=tk.RIGHT)
        
        # Net sayı
        net_frame = tk.Frame(stats_frame, bg='#2c3e50')
        net_frame.pack(fill=tk.X, padx=10, pady=5)
        tk.Label(net_frame, text="📈 Net Sayı:", font=('Arial', 11, 'bold'), 
                fg='#9b59b6', bg='#2c3e50').pack(side=tk.LEFT)
        self.net_label = tk.Label(net_frame, text="0", font=('Arial', 12, 'bold'), 
                                 fg='#9b59b6', bg='#2c3e50')
        self.net_label.pack(side=tk.RIGHT)
        
        # İçerideki kişi
        inside_frame = tk.Frame(stats_frame, bg='#2c3e50')
        inside_frame.pack(fill=tk.X, padx=10, pady=5)
        tk.Label(inside_frame, text="👥 İçeride:", font=('Arial', 11, 'bold'), 
                fg='#e67e22', bg='#2c3e50').pack(side=tk.LEFT)
        self.inside_label = tk.Label(inside_frame, text="0", font=('Arial', 12, 'bold'), 
                                    fg='#e67e22', bg='#2c3e50')
        self.inside_label.pack(side=tk.RIGHT)
        
        # Şu anki kişi
        current_frame = tk.Frame(stats_frame, bg='#2c3e50')
        current_frame.pack(fill=tk.X, padx=10, pady=5)
        tk.Label(current_frame, text="👁️ Şu An:", font=('Arial', 11, 'bold'), 
                fg='#f39c12', bg='#2c3e50').pack(side=tk.LEFT)
        self.current_label = tk.Label(current_frame, text="0", font=('Arial', 12, 'bold'), 
                                     fg='#f39c12', bg='#2c3e50')
        self.current_label.pack(side=tk.RIGHT)
        
        # FPS
        fps_frame = tk.Frame(stats_frame, bg='#2c3e50')
        fps_frame.pack(fill=tk.X, padx=10, pady=5)
        tk.Label(fps_frame, text="⚡ FPS:", font=('Arial', 11, 'bold'), 
                fg='#1abc9c', bg='#2c3e50').pack(side=tk.LEFT)
        self.fps_label = tk.Label(fps_frame, text="0", font=('Arial', 12, 'bold'), 
                                 fg='#1abc9c', bg='#2c3e50')
        self.fps_label.pack(side=tk.RIGHT)
        
        # Debug
        debug_frame = tk.Frame(stats_frame, bg='#2c3e50')
        debug_frame.pack(fill=tk.X, padx=10, pady=5)
        tk.Label(debug_frame, text="🔍 Durum:", font=('Arial', 10, 'bold'), 
                fg='#95a5a6', bg='#2c3e50').pack(side=tk.LEFT)
        self.debug_label = tk.Label(debug_frame, text="Başlatılıyor...", 
                                   font=('Arial', 9), fg='#95a5a6', bg='#2c3e50')
        self.debug_label.pack(side=tk.RIGHT)
        
        # Sağ panel - Video
        right_panel = tk.Frame(main_frame, bg='#2c3e50')
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # Video label
        self.video_label = tk.Label(right_panel, text="Video başlatılıyor...", 
                                   font=('Arial', 14), fg='white', bg='#2c3e50')
        self.video_label.pack(expand=True)
        
    def start_detection(self):
        """Tespiti başlat"""
        if self.is_running:
            return
            
        self.video_url = self.url_entry.get().strip()
        if not self.video_url:
            messagebox.showerror("Hata", "Lütfen video URL'sini girin!")
            return
            
        try:
            self.cap = cv2.VideoCapture(self.video_url)
            if not self.cap.isOpened():
                messagebox.showerror("Hata", "Video akışı açılamadı!")
                return
                
            self.is_running = True
            self.start_button.config(state=tk.DISABLED)
            self.stop_button.config(state=tk.NORMAL)
            
            # Video thread'i başlat
            self.video_thread = threading.Thread(target=self.video_loop, daemon=True)
            self.video_thread.start()
            
            self.debug_label.config(text="Video başlatıldı")
            
        except Exception as e:
            messagebox.showerror("Hata", f"Video başlatılamadı: {str(e)}")
            
    def stop_detection(self):
        """Tespiti durdur"""
        self.is_running = False
        if self.cap:
            self.cap.release()
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        self.debug_label.config(text="Video durduruldu")
        
    def reset_counters(self):
        """Sayaçları sıfırla"""
        self.total_count = 0
        self.current_count = 0
        self.direction_counts = {'in': 0, 'out': 0}
        self.net_count = 0
        self.people_inside = 0
        self.counted_people = set()
        self.tracking_objects = {}
        self.next_id = 0
        self.counting_line = None
        self.update_statistics()
        self.debug_label.config(text="Sayaçlar sıfırlandı")
        
    def update_statistics(self):
        """İstatistikleri güncelle"""
        self.net_count = self.direction_counts['in'] - self.direction_counts['out']
        self.people_inside = max(0, self.net_count)  # Negatif olamaz
        self.total_label.config(text=f"Toplam: {self.total_count}")
        self.current_label.config(text=f"Şu an: {self.current_count}")
        self.in_label.config(text=f"Giriş: {self.direction_counts['in']}")
        self.out_label.config(text=f"Çıkış: {self.direction_counts['out']}")
        self.net_label.config(text=f"Net: {self.net_count}")
        self.inside_label.config(text=f"İçeride: {self.people_inside}")
        self.fps_label.config(text=f"FPS: {self.current_fps:.1f}")
        
    def detect_movement(self, frame):
        """Hareket tespiti - çok hızlı"""
        current_time = time.time()
        
        # Tespit aralığını kontrol et
        if current_time - self.last_detection_time < self.detection_interval:
            return []
            
        self.last_detection_time = current_time
        
        # Frame'i küçült - çok hızlı
        small_frame = cv2.resize(frame, (160, 120))
        gray = cv2.cvtColor(small_frame, cv2.COLOR_BGR2GRAY)
        
        # Background subtraction
        fg_mask = self.background_subtractor.apply(gray)
        
        # Gürültüyü temizle - daha az agresif
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2, 2))
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel)
        
        # Konturları bul
        contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        detections = []
        for contour in contours:
            area = cv2.contourArea(contour)
            if area > 300:  # Daha düşük minimum alan - hızlı geçişler için
                x, y, w, h = cv2.boundingRect(contour)
                if w > 15 and h > 25:  # Daha düşük minimum boyut
                    # Koordinatları orijinal frame'e çevir
                    scale_x = self.resized_width / 160
                    scale_y = self.resized_height / 120
                    
                    x1 = int(x * scale_x)
                    y1 = int(y * scale_y)
                    x2 = int((x + w) * scale_x)
                    y2 = int((y + h) * scale_y)
                    
                    center_x = (x1 + x2) // 2
                    center_y = (y1 + y2) // 2
                    
                    detections.append({
                        'center': (center_x, center_y),
                        'bbox': (x1, y1, x2, y2),
                        'confidence': 0.9
                    })
        
        return detections
        
    def track_objects(self, detections, frame):
        """Nesneleri takip et ve say"""
        if self.counting_line is None:
            self.counting_line = frame.shape[1] // 2
            
        # Mevcut nesneleri takip et
        for detection in detections:
            center = detection['center']
            
            # En yakın takip edilen nesneyi bul
            closest_id = None
            min_distance = float('inf')
            
            for obj_id, obj in self.tracking_objects.items():
                if obj['active']:
                    distance = np.sqrt((center[0] - obj['center'][0])**2 + 
                                     (center[1] - obj['center'][1])**2)
                    if distance < min_distance and distance < 80:
                        min_distance = distance
                        closest_id = obj_id
            
            if closest_id is not None:
                # Mevcut nesneyi güncelle
                old_center = self.tracking_objects[closest_id]['center']
                self.tracking_objects[closest_id]['center'] = center
                self.tracking_objects[closest_id]['last_seen'] = time.time()
                
                # Sayma algoritması
                old_x = old_center[0]
                new_x = center[0]
                
                # Giriş: Soldan sağa (daha hassas)
                if old_x < self.counting_line - 10 and new_x > self.counting_line + 10:
                    # Aynı kişiyi tekrar sayma
                    if closest_id not in self.counted_people:
                        self.direction_counts['in'] += 1
                        self.total_count += 1
                        self.people_inside += 1  # İçerideki kişi sayısını artır
                        self.counted_people.add(closest_id)
                        self.last_count_time = time.time()
                        self.debug_label.config(text=f"GİRİŞ: {self.direction_counts['in']} | İçeride: {self.people_inside}")
                    
                # Çıkış: Sağdan sola (daha hassas)
                elif old_x > self.counting_line + 10 and new_x < self.counting_line - 10:
                    # Aynı kişiyi tekrar sayma
                    if closest_id not in self.counted_people:
                        self.direction_counts['out'] += 1
                        self.total_count += 1
                        self.people_inside = max(0, self.people_inside - 1)  # İçerideki kişi sayısını azalt
                        self.counted_people.add(closest_id)
                        self.last_count_time = time.time()
                        self.debug_label.config(text=f"ÇIKIŞ: {self.direction_counts['out']} | İçeride: {self.people_inside}")
            else:
                # Yeni nesne ekle
                self.tracking_objects[self.next_id] = {
                    'center': center,
                    'active': True,
                    'last_seen': time.time()
                }
                self.next_id += 1
        
        # Eski nesneleri temizle ve kaybolanları say
        current_time = time.time()
        inactive_objects = []
        for obj_id, obj in self.tracking_objects.items():
            if current_time - obj['last_seen'] > 2.0:  # 2 saniye - daha hızlı
                inactive_objects.append(obj_id)
                # Kaybolan kişiyi say
                if obj_id not in self.counted_people:
                    center = obj['center']
                    if center[0] < self.counting_line - 10:  # Solda kayboldu = Giriş (daha hassas)
                        self.direction_counts['in'] += 1
                        self.total_count += 1
                        self.people_inside += 1
                        self.counted_people.add(obj_id)
                        self.debug_label.config(text=f"GİRİŞ (Kayboldu): {self.direction_counts['in']} | İçeride: {self.people_inside}")
                    elif center[0] > self.counting_line + 10:  # Sağda kayboldu = Çıkış (daha hassas)
                        self.direction_counts['out'] += 1
                        self.total_count += 1
                        self.people_inside = max(0, self.people_inside - 1)
                        self.counted_people.add(obj_id)
                        self.debug_label.config(text=f"ÇIKIŞ (Kayboldu): {self.direction_counts['out']} | İçeride: {self.people_inside}")
        
        for obj_id in inactive_objects:
            del self.tracking_objects[obj_id]
            
        # Mevcut sayıyı güncelle
        self.current_count = len([obj for obj in self.tracking_objects.values() if obj['active']])
        
    def draw_on_frame(self, frame, detections):
        """Frame'e çizimler ekle"""
        result = frame.copy()
        
        # Professional sayma çizgisi
        if self.counting_line:
            # Ana sayma çizgisi
            cv2.line(result, (self.counting_line, 0), (self.counting_line, frame.shape[0]), 
                    (0, 255, 255), 4)
            
            # Başlık
            cv2.putText(result, "COUNTING LINE", (self.counting_line - 80, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
            
            # Tolerans bölgesi (daha hassas)
            cv2.line(result, (self.counting_line - 10, 0), (self.counting_line - 10, frame.shape[0]), 
                    (255, 255, 0), 2)
            cv2.line(result, (self.counting_line + 10, 0), (self.counting_line + 10, frame.shape[0]), 
                    (255, 255, 0), 2)
            
            # Yön etiketleri
            cv2.putText(result, "ENTER", (self.counting_line - 80, frame.shape[0] - 20),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            cv2.putText(result, "EXIT", (self.counting_line + 20, frame.shape[0] - 20),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        
        # Tespit edilen nesneleri çiz
        for detection in detections:
            bbox = detection['bbox']
            center = detection['center']
            
            # Bounding box
            cv2.rectangle(result, (bbox[0], bbox[1]), (bbox[2], bbox[3]), (0, 255, 0), 3)
            
            # Merkez nokta
            cv2.circle(result, center, 8, (0, 0, 255), -1)
            
            # Güven skoru
            cv2.putText(result, f"{detection['confidence']:.2f}", 
                       (bbox[0], bbox[1] - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        # Professional bilgi paneli - Şeffaf ve güzel
        panel_width = 350
        panel_height = 200
        
        # Şeffaf arka plan (yarı saydam)
        overlay = result.copy()
        cv2.rectangle(overlay, (10, 10), (panel_width, panel_height), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.3, result, 0.7, 0, result)
        
        # Güzel çerçeve
        cv2.rectangle(result, (10, 10), (panel_width, panel_height), (255, 255, 255), 2)
        cv2.rectangle(result, (12, 12), (panel_width-2, panel_height-2), (0, 255, 255), 1)
        
        # Başlık - gölgeli
        cv2.putText(result, "LIVE STATISTICS", (22, 37),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 3)
        cv2.putText(result, "LIVE STATISTICS", (20, 35),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
        
        # İstatistikler - gölgeli yazılar
        y_pos = 65
        cv2.putText(result, f"Total Passages: {self.total_count}", (22, y_pos+2),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 3)
        cv2.putText(result, f"Total Passages: {self.total_count}", (20, y_pos),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        y_pos += 25
        
        cv2.putText(result, f"Entered: {self.direction_counts['in']}", (22, y_pos+2),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 3)
        cv2.putText(result, f"Entered: {self.direction_counts['in']}", (20, y_pos),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        y_pos += 25
        
        cv2.putText(result, f"Exited: {self.direction_counts['out']}", (22, y_pos+2),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 3)
        cv2.putText(result, f"Exited: {self.direction_counts['out']}", (20, y_pos),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        y_pos += 25
        
        cv2.putText(result, f"Inside: {self.people_inside}", (22, y_pos+2),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 3)
        cv2.putText(result, f"Inside: {self.people_inside}", (20, y_pos),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 165, 0), 2)
        y_pos += 25
        
        cv2.putText(result, f"Current: {self.current_count}", (22, y_pos+2),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 3)
        cv2.putText(result, f"Current: {self.current_count}", (20, y_pos),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
        y_pos += 25
        
        cv2.putText(result, f"FPS: {self.current_fps:.1f}", (22, y_pos+2),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 3)
        cv2.putText(result, f"FPS: {self.current_fps:.1f}", (20, y_pos),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        
        return result
        
    def video_loop(self):
        """Video döngüsü"""
        while self.is_running and self.cap:
            ret, frame = self.cap.read()
            if not ret:
                continue
                
            # Frame skip
            self.frame_count += 1
            if self.frame_count % self.frame_skip != 0:
                continue
                
            # Frame'i boyutlandır
            frame = cv2.resize(frame, (self.resized_width, self.resized_height))
            
            # Hareket tespiti
            detections = self.detect_movement(frame)
            
            # Nesne takibi ve sayma
            self.track_objects(detections, frame)
            
            # Frame'e çizimler ekle
            result = self.draw_on_frame(frame, detections)
            
            # FPS hesapla
            self.fps_counter += 1
            if self.fps_counter % 30 == 0:
                current_time = time.time()
                self.current_fps = 30.0 / (current_time - self.fps_start_time)
                self.fps_start_time = current_time
            
            # UI'yi güncelle
            if self.frame_count % 2 == 0:  # Her 2 frame'de bir UI güncelle
                self.root.after(0, self.update_statistics)
                
                # Video'yu göster
                rgb_frame = cv2.cvtColor(result, cv2.COLOR_BGR2RGB)
                rgb_frame = cv2.resize(rgb_frame, (800, 600))
                
                # PIL Image'e çevir
                from PIL import Image, ImageTk
                image = Image.fromarray(rgb_frame)
                photo = ImageTk.PhotoImage(image)
                
                self.video_label.config(image=photo)
                self.video_label.image = photo
            
            time.sleep(0.001)  # Çok küçük gecikme - maksimum hız
            
    def run(self):
        """Uygulamayı çalıştır"""
        self.root.mainloop()

if __name__ == "__main__":
    app = SuperFastPersonCounter()
    app.run()
