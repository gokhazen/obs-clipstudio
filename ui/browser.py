import os
import datetime
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QFileDialog, QListWidget, 
                             QListWidgetItem, QLabel, QProgressBar, QComboBox, QFrame)
from PySide6.QtCore import Qt, Signal, QSize, QObject, QThread, Slot, QSettings
from PySide6.QtGui import QIcon, QPixmap
import tempfile

from core.video_engine import VideoEngine

import json
from concurrent.futures import ThreadPoolExecutor

class MetadataCache:
    def __init__(self):
        self.cache_file = os.path.join(tempfile.gettempdir(), "obs_clip_studio_metadata_cache.json")
        self.data = self._load()

    def _load(self):
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return {}
        return {}

    def get(self, file_path):
        mtime = os.path.getmtime(file_path)
        size = os.path.getsize(file_path)
        key = f"{file_path}_{mtime}_{size}"
        return self.data.get(key)

    def set(self, file_path, meta):
        mtime = os.path.getmtime(file_path)
        size = os.path.getsize(file_path)
        key = f"{file_path}_{mtime}_{size}"
        self.data[key] = meta
        self._save()

    def _save(self):
        try:
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(self.data, f)
        except:
            pass

class FolderLoadThread(QThread):
    progress = Signal(int)
    item_ready = Signal(str, str, str, str, str, dict)
    
    def __init__(self, folder, files, thumb_dir, parent=None):
        super().__init__(parent)
        self.folder = folder
        self.files = files
        self.thumb_dir = thumb_dir
        self.cache = MetadataCache()

    def run(self):
        # Maksimum 4 paralel işlem (IO ve CPU dengesi için)
        with ThreadPoolExecutor(max_workers=4) as executor:
            list(executor.map(self.process_file, self.files))

    def process_file(self, filename):
        if self.isInterruptionRequested():
            return
            
        full_path = os.path.join(self.folder, filename)
        ext = os.path.splitext(filename)[1].lower()
        is_audio = ext in ['.mp3', '.wav', '.m4a', '.flac', '.ogg']
        
        # 1. Önbellekten (Cache) kontrol et
        meta = self.cache.get(full_path)
        
        if not meta:
            meta = VideoEngine.get_metadata(full_path)
            if meta:
                self.cache.set(full_path, meta)
        
        if meta:
            # Thumb yolu belirle (path bazlı hash)
            import hashlib
            path_hash = hashlib.md5(full_path.encode()).hexdigest()
            thumb_path = os.path.join(self.thumb_dir, f"{path_hash}.jpg")
            
            if is_audio:
                thumb_path = "" 
            else:
                if not os.path.exists(thumb_path):
                    target_time = meta.get('duration', 0) * 0.1
                    VideoEngine.extract_thumbnail(full_path, target_time, thumb_path, width=320)
            
            duration_val = meta.get('duration', 0)
            duration_str = str(datetime.timedelta(seconds=int(duration_val))).split('.')[0]
            if duration_val >= 3600:
                pass # Zaten format düzgün
            else:
                # 0:05:10 formatını 05:10 yapalım eğer saat yoksa
                parts = duration_str.split(':')
                if len(parts) == 3 and parts[0] == '0':
                    duration_str = f"{parts[1]}:{parts[2]}"

            creation_time = meta.get('creation_time', os.path.getctime(full_path))
            date_str = datetime.datetime.fromtimestamp(creation_time).strftime('%d %b %Y')
            
            size_bytes = meta.get('size', 0)
            if size_bytes > 1024 * 1024 * 1024:
                size_str = f"{size_bytes / (1024**3):.2f} GB"
            else:
                size_str = f"{size_bytes / (1024**2):.1f} MB"
            
            self.item_ready.emit(filename, thumb_path, duration_str, date_str, size_str, meta)
        
        self.progress.emit(1)

class VideoBrowser(QWidget):
    video_selected = Signal(str, dict)
    direct_export = Signal(str, dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.settings = QSettings("OBSClipStudio", "Browser")
        self.folder_path = ""
        self.thumb_dir = os.path.join(tempfile.gettempdir(), "obs_clip_studio_browser_thumbs")
        os.makedirs(self.thumb_dir, exist_ok=True)
        self.total_files = 0
        self.processed_files = 0
        self.loaded_items = []
        
        self.init_ui()
        
        last_folder = self.settings.value("last_folder", "")
        if last_folder and os.path.exists(last_folder):
            self.load_folder(last_folder)
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        
        # Üst Panel
        top_layout = QHBoxLayout()
        self.btn_open = QPushButton("Klasör Seç")
        self.btn_open.setStyleSheet("padding: 6px 12px; border-radius: 4px; background-color: #333333; color: white;")
        self.btn_open.clicked.connect(self.select_folder)
        top_layout.addWidget(self.btn_open)
        
        self.lbl_path = QLabel("Lütfen bir klasör seçin...")
        self.lbl_path.setStyleSheet("color: #777; margin-left: 10px;")
        top_layout.addWidget(self.lbl_path)
        
        top_layout.addStretch()
        
        # Arama Kutusu
        from PySide6.QtWidgets import QLineEdit
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Ara...")
        self.search_input.setStyleSheet("padding: 6px; border-radius: 4px; background-color: #1e1e1e; border: 1px solid #333; width: 150px;")
        self.search_input.textChanged.connect(self._apply_sorting)
        top_layout.addWidget(self.search_input)
        
        # Sıralama Kutusu
        top_layout.addWidget(QLabel("Sırala:"))
        self.combo_sort = QComboBox()
        self.combo_sort.addItems([
            "İsim (A-Z)", 
            "İsim (Z-A)",
            "Tarih (Yeni -> Eski)", 
            "Tarih (Eski -> Yeni)", 
            "Süre (Uzun -> Kısa)", 
            "Süre (Kısa -> Uzun)",
            "Boyut (Büyük -> Küçük)",
            "Boyut (Küçük -> Büyük)"
        ])
        self.combo_sort.setStyleSheet("padding: 6px; border-radius: 4px; background-color: #1e1e1e; border: 1px solid #333;")
        self.combo_sort.currentIndexChanged.connect(self._apply_sorting)
        top_layout.addWidget(self.combo_sort)
        
        layout.addLayout(top_layout)
        
        # Grid View
        self.list_widget = QListWidget()
        self.list_widget.setViewMode(QListWidget.IconMode)
        self.list_widget.setIconSize(QSize(250, 140))
        self.list_widget.setResizeMode(QListWidget.Adjust)
        self.list_widget.setSpacing(10)
        self.list_widget.setStyleSheet("QListWidget { background-color: transparent; border: none; } QListWidget::item { padding: 5px; background-color: transparent; border-radius: 6px; margin: 5px; } QListWidget::item:hover { background-color: #2a2a2a; } QListWidget::item:selected { background-color: #333333; }")
        self.list_widget.itemSelectionChanged.connect(self._on_selection_changed)
        layout.addWidget(self.list_widget)
        
        # Seçim Aksiyon Paneli (Gizli Başlar)
        self.action_panel = QFrame()
        self.action_panel.setStyleSheet("background-color: #1a1a1a; border-radius: 6px; border: 1px solid #2a2a2a;")
        self.action_panel.setVisible(False)
        action_layout = QHBoxLayout(self.action_panel)
        action_layout.setContentsMargins(15, 10, 15, 10)
        
        self.lbl_selected_video = QLabel("Seçilen: -")
        self.lbl_selected_video.setStyleSheet("font-weight: bold; color: #ddd;")
        action_layout.addWidget(self.lbl_selected_video)
        action_layout.addStretch()
        
        btn_cut = QPushButton("✂ Kırp ve Düzenle")
        btn_cut.setStyleSheet("padding: 8px 20px; background-color: #2D8CFF; color: white; border-radius: 4px; font-weight: bold;")
        btn_cut.clicked.connect(self._action_cut)
        action_layout.addWidget(btn_cut)
        
        btn_export = QPushButton("🚀 Hızlı Dışa Aktar")
        btn_export.setStyleSheet("padding: 8px 20px; background-color: #333333; color: white; border-radius: 4px;")
        btn_export.clicked.connect(self._action_export)
        action_layout.addWidget(btn_export)
        
        layout.addWidget(self.action_panel)
        
        # Durum çubuğu
        self.progress = QProgressBar()
        self.progress.setVisible(False)
        layout.addWidget(self.progress)

    def select_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "OBS Klasörünü Seç")
        if folder:
            self.load_folder(folder)

    def load_folder(self, folder):
        self.settings.setValue("last_folder", folder)
        self.folder_path = folder
        self.lbl_path.setText(folder)
        self.list_widget.clear()
        self.loaded_items.clear()
        
        extensions = ('.mp4', '.mkv', '.mov', '.avi', '.mp3', '.wav', '.m4a')
        files = [f for f in os.listdir(folder) if f.lower().endswith(extensions)]
        
        if not files: return
        
        self.total_files = len(files)
        self.processed_files = 0
        self.progress.setVisible(True)
        self.progress.setMaximum(self.total_files)
        self.progress.setValue(0)
        
        if hasattr(self, 'load_thread') and self.load_thread.isRunning():
            self.load_thread.requestInterruption()
            self.load_thread.wait()
            
        self.load_thread = FolderLoadThread(folder, files, self.thumb_dir, self)
        self.load_thread.item_ready.connect(self._on_item_ready)
        self.load_thread.progress.connect(self._on_progress)
        self.load_thread.start()

    @Slot(int)
    def _on_progress(self, val):
        self.processed_files += val
        self.progress.setValue(self.processed_files)
        if self.processed_files >= self.total_files:
            self.progress.setVisible(False)

    @Slot(str, str, str, str, str, dict)
    def _on_item_ready(self, filename, thumb_path, duration_str, date_str, size_str, meta):
        item_data = {
            'filename': filename,
            'thumb_path': thumb_path,
            'duration_str': duration_str,
            'date_str': date_str,
            'size_str': size_str,
            'meta': meta,
            'full_path': os.path.join(self.folder_path, filename)
        }
        self.loaded_items.append(item_data)
        
        # Son dosya da yüklendiyse otomatik olarak sırala ve göster
        if len(self.loaded_items) == self.total_files:
            self._apply_sorting()

    def _apply_sorting(self):
        if not self.loaded_items: return
        
        search_query = self.search_input.text().lower()
        filtered_items = [item for item in self.loaded_items if search_query in item['filename'].lower()]
        
        sort_mode = self.combo_sort.currentText()
        
        if sort_mode == "İsim (A-Z)":
            filtered_items.sort(key=lambda x: x['filename'].lower())
        elif sort_mode == "İsim (Z-A)":
            filtered_items.sort(key=lambda x: x['filename'].lower(), reverse=True)
        elif sort_mode == "Tarih (Yeni -> Eski)":
            filtered_items.sort(key=lambda x: x['meta']['creation_time'], reverse=True)
        elif sort_mode == "Tarih (Eski -> Yeni)":
            filtered_items.sort(key=lambda x: x['meta']['creation_time'])
        elif sort_mode == "Süre (Uzun -> Kısa)":
            filtered_items.sort(key=lambda x: x['meta']['duration'], reverse=True)
        elif sort_mode == "Süre (Kısa -> Uzun)":
            filtered_items.sort(key=lambda x: x['meta']['duration'])
        elif sort_mode == "Boyut (Büyük -> Küçük)":
            filtered_items.sort(key=lambda x: x['meta'].get('size', 0), reverse=True)
        elif sort_mode == "Boyut (Küçük -> Büyük)":
            filtered_items.sort(key=lambda x: x['meta'].get('size', 0))
            
        # UI'ı güncelle
        self.list_widget.clear()
        for data in filtered_items:
            item = QListWidgetItem()
            
            ext = os.path.splitext(data['filename'])[1].lower()
            is_audio = ext in ['.mp3', '.wav', '.m4a', '.flac', '.ogg']
            
            item.setText(f"{data['filename']}\n{data['duration_str']} | {data['date_str']}\nBoyut: {data['size_str']}")
            
            if is_audio:
                # Ses dosyası için ikon (Metin bazlı veya görsel)
                # Geçici olarak hiçbir şey atamazsak listwidget metni ortaya koyar
                pass
            elif data['thumb_path'] and os.path.exists(data['thumb_path']):
                item.setIcon(QIcon(data['thumb_path']))
            
            item.setData(Qt.UserRole, data['full_path'])
            item.setData(Qt.UserRole + 1, data['meta'])
            
            self.list_widget.addItem(item)

    def _on_selection_changed(self):
        items = self.list_widget.selectedItems()
        if items:
            item = items[0]
            path = item.data(Qt.UserRole)
            filename = os.path.basename(path)
            self.lbl_selected_video.setText(f"Seçilen Video: {filename}")
            self.action_panel.setVisible(True)
        else:
            self.action_panel.setVisible(False)

    def _action_cut(self):
        items = self.list_widget.selectedItems()
        if items:
            path = items[0].data(Qt.UserRole)
            meta = items[0].data(Qt.UserRole + 1)
            self.video_selected.emit(path, meta)

    def _action_export(self):
        items = self.list_widget.selectedItems()
        if items:
            path = items[0].data(Qt.UserRole)
            meta = items[0].data(Qt.UserRole + 1)
            self.direct_export.emit(path, meta)

    def _on_item_double_clicked(self, item):
        self._action_cut()
