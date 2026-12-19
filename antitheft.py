import sys
import cv2
import numpy as np
from PyQt5.QtCore import QThread, pyqtSignal, Qt
from PyQt5.QtWidgets import QApplication, QMainWindow, QLabel, QVBoxLayout, QPushButton, QWidget
from PyQt5.QtGui import QImage, QPixmap

# -------------------------------------------------------------
# STAGE 1: High-Performance Camera Polling Engine (Worker Thread)
# -------------------------------------------------------------
class CameraPollingWorker(QThread):
    frame_captured = pyqtSignal(object)

    def __init__(self):
        super().__init__()
        self.active = True

    def run(self):
        cap = cv2.VideoCapture(0)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
        while self.active:
            ret, frame = cap.read()
            if ret:
                self.frame_captured.emit(frame)
            self.msleep(30)
            
        cap.release()

    def stop(self):
        self.active = False
        self.wait()

# -------------------------------------------------------------
# STAGE 2: Advanced Background Subtraction Engine (MOG2)
# -------------------------------------------------------------
# Initialize MOG2 background subtractor outside the loop so it learns the static background
background_subtractor = cv2.createBackgroundSubtractorMOG2(history=100, varThreshold=50, detectShadows=False)

def execute_threat_analytics(frame):
    flipped = cv2.flip(frame, 1)
    
    # Apply Background Subtractor to isolate moving pixels
    fg_mask = background_subtractor.apply(flipped)
    
    # Clean up minor noise using morphological operations
    kernel = np.ones((5, 5), np.uint8)
    fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel)
    fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_DILATE, kernel)
    
    # Find contours of the extracted moving mask
    contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    annotated_frame = flipped.copy()
    cv2.putText(annotated_frame, "MOG2 MOTION ENGINE: ACTIVE", (20, 35), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 165, 255), 2, cv2.LINE_AA)

    threat_detected = False
    # Lowered contour threshold to 800 for high sensitivity
    for contour in contours:
        if cv2.contourArea(contour) > 5000: 
            threat_detected = True
            x, y, w, h = cv2.boundingRect(contour)
            cv2.rectangle(annotated_frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            cv2.putText(annotated_frame, "MOVEMENT DETECTED", (x, y - 10), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2, cv2.LINE_AA)

    if threat_detected:
        cv2.putText(annotated_frame, "STATUS: ACTIVITY TRACKED", (20, 70), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2, cv2.LINE_AA)
    else:
        cv2.putText(annotated_frame, "STATUS: WAITING FOR MOTION...", (20, 70), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)

    return annotated_frame

# -------------------------------------------------------------
# STAGE 3: Main Graphical User Interface Window
# -------------------------------------------------------------
class TacticalAnalyticsWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Camster AI - Advanced Motion Suite")
        self.setFixedSize(900, 700)
        self.setStyleSheet("background-color: #1e1e1e; color: #ffffff;")

        # UI Components
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        
        self.video_screen = QLabel(self)
        self.video_screen.setFixedSize(860, 550)
        self.video_screen.setAlignment(Qt.AlignCenter)
        self.video_screen.setStyleSheet("border: 2px solid #333333; background-color: #000000;")
        self.video_screen.setText("SYSTEM STANDBY\nClick 'Start Camster Detection' to initialize.")

        self.btn_start = QPushButton("Start Camster Detection")
        self.btn_start.setStyleSheet("background-color: #2e7d32; padding: 12px; font-weight: bold; border-radius: 5px;")
        self.btn_start.clicked.connect(self.start_feed)

        self.btn_stop = QPushButton("Stop Camster Detection")
        self.btn_stop.setStyleSheet("background-color: #c62828; padding: 12px; font-weight: bold; border-radius: 5px;")
        self.btn_stop.clicked.connect(self.stop_feed)

        # Layout
        layout = QVBoxLayout()
        layout.addWidget(self.video_screen, alignment=Qt.AlignCenter)
        layout.addWidget(self.btn_start)
        layout.addWidget(self.btn_stop)
        self.central_widget.setLayout(layout)

        self.worker_thread = None

    def start_feed(self):
        if not self.worker_thread:
            self.worker_thread = CameraPollingWorker()
            self.worker_thread.frame_captured.connect(self.process_and_render)
            self.worker_thread.start()
            self.btn_start.setEnabled(False)
            self.video_screen.setText("Calibrating Background Subtractor...")

    def stop_feed(self):
        if self.worker_thread:
            self.worker_thread.stop()
            self.worker_thread = None
            self.btn_start.setEnabled(True)
            self.video_screen.setText("SYSTEM STANDBY\nClick 'Start Camster Detection' to initialize.")

    def process_and_render(self, raw_frame):
        processed_frame = execute_threat_analytics(raw_frame)
        
        h, w, ch = processed_frame.shape
        bytes_per_line = ch * w
        qt_image = QImage(processed_frame.data, w, h, bytes_per_line, QImage.Format_RGB888).rgbSwapped()
        
        self.video_screen.setPixmap(QPixmap.fromImage(qt_image).scaled(
            self.video_screen.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
        ))

    def closeEvent(self, event):
        self.stop_feed()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = TacticalAnalyticsWindow()
    window.show()
    sys.exit(app.exec_())


