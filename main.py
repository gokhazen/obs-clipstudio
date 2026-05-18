import sys
import ctypes
import os
from PySide6.QtWidgets import QApplication, QMainWindow, QStackedWidget
from PySide6.QtGui import QIcon
import qdarktheme

from ui.browser import VideoBrowser
from ui.editor import EditorView
from ui.export_dialog import ExportDialog

class ObsClipStudio(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("OBS Clip Studio - Advanced Video Editor")
        self.resize(1280, 800)
        
        # Icon ayarı
        self.set_app_icon()
        
        # Ana widget olarak QStackedWidget kullanıyoruz
        # 0: Browser (Dosya Seçimi)
        # 1: Editor (Zaman Çizelgesi ve Kesme)
        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)
        
        # Arayüz bileşenlerini oluştur
        self.browser = VideoBrowser()
        self.editor = EditorView()
        
        self.stack.addWidget(self.browser)
        self.stack.addWidget(self.editor)
        
        # Sinyal bağlantıları
        self.browser.video_selected.connect(self.open_editor)
        self.browser.direct_export.connect(self.open_direct_export)
        self.editor.go_back.connect(self.open_browser)
        
        # Başlangıçta browser'ı göster
        self.stack.setCurrentIndex(0)

    def set_app_icon(self):
        # PyInstaller bundled dosya yolu kontrolü
        if hasattr(sys, '_MEIPASS'):
            icon_path = os.path.join(sys._MEIPASS, "icon.png")
        else:
            icon_path = os.path.join(os.path.dirname(__file__), "icon.png")
            
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

    def open_editor(self, path, metadata):
        self.editor.load_video(path, metadata)
        self.stack.setCurrentIndex(1)

    def open_direct_export(self, path, metadata):
        # Varsayılan dosya adı
        base, ext = os.path.splitext(path)
        default_path = f"{base}_Export{ext}"
        dur = metadata.get('duration', 0)
        
        dialog = ExportDialog(self, path, 0.0, dur, default_path)
        dialog.exec()

    def open_browser(self):
        self.stack.setCurrentIndex(0)

if __name__ == "__main__":
    # Windows Taskbar Icon Fix (Python ikonunu değil, uygulama ikonunu gösterir)
    try:
        myappid = 'antigravity.clipstudio.v1'
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
    except Exception:
        pass

    app = QApplication(sys.argv)
    app.setStyleSheet(qdarktheme.load_stylesheet())
    
    # Global ikon ayarı
    if hasattr(sys, '_MEIPASS'):
        icon_path = os.path.join(sys._MEIPASS, "icon.png")
    else:
        icon_path = os.path.join(os.path.dirname(__file__), "icon.png")
        
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))
        
    window = ObsClipStudio()
    window.show()
    sys.exit(app.exec())
