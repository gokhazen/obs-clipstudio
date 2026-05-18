from PySide6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QLabel, QFrame
from PySide6.QtCore import Qt
import datetime

class VideoListItem(QWidget):
    def __init__(self, filename, metadata):
        super().__init__()
        layout = QHBoxLayout(self)
        
        info_layout = QVBoxLayout()
        
        # Dosya adı
        self.name_label = QLabel(filename)
        self.name_label.setStyleSheet("font-weight: bold; font-size: 13px;")
        info_layout.addWidget(self.name_label)
        
        # Meta veriler (Süre ve Tarih)
        duration_str = str(datetime.timedelta(seconds=int(metadata['duration'])))
        date_str = datetime.datetime.fromtimestamp(metadata['creation_time']).strftime('%Y-%m-%d %H:%M')
        
        meta_label = QLabel(f"{duration_str} | {date_str} | {metadata['width']}x{metadata['height']}")
        meta_label.setStyleSheet("color: #888; font-size: 11px;")
        info_layout.addWidget(meta_label)
        
        layout.addLayout(info_layout)
        layout.addStretch()
        
        # Sağ tarafa bir ok veya ikon eklenebilir
        arrow_label = QLabel("→")
        arrow_label.setStyleSheet("color: #555;")
        layout.addWidget(arrow_label)

class RangeSlider(QFrame):
    # Basit bir çiftli sürgü mantığı (Şimdilik standart slider üzerinden gidelim, 
    # v2'de daha gelişmişini yaparız)
    pass
