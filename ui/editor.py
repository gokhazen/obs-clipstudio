import os
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QLabel, QFrame, QComboBox, QMessageBox, QFileDialog)
from PySide6.QtCore import Qt, Signal, QUrl
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget

from ui.timeline import AdvancedTimeline
from core.video_engine import VideoEngine
from ui.export_dialog import ExportDialog

class EditorView(QWidget):
    go_back = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.video_path = None
        self.metadata = None
        self.is_playing = False
        
        self.init_ui()

    def init_ui(self):
        # Ana Layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(15, 15, 15, 15)
        main_layout.setSpacing(12)
        self.setStyleSheet("background-color: #0b0b0d; color: #E0E0E0; font-family: 'Segoe UI', sans-serif;")
        
        # Üst Bar
        top_bar = QHBoxLayout()
        self.btn_back = QPushButton("← Medya Havuzu")
        self.btn_back.setStyleSheet("QPushButton { padding: 8px 16px; background-color: #141417; border: 1px solid #26262b; border-radius: 4px; color: #a0a0a5; font-weight: bold; } QPushButton:hover { background-color: #1a1a1f; color: white; }")
        self.btn_back.clicked.connect(self.go_back.emit)
        top_bar.addWidget(self.btn_back)
        
        self.lbl_title = QLabel("Proje Yüklenmedi")
        self.lbl_title.setStyleSheet("font-size: 16px; font-weight: bold; margin-left: 15px; color: #e0e0e0; letter-spacing: 1px;")
        top_bar.addWidget(self.lbl_title)
        top_bar.addStretch()
        main_layout.addLayout(top_bar)
        
        # Orta Kısım: Video Player (Sol) ve Inspector (Sağ)
        middle_area = QHBoxLayout()
        middle_area.setSpacing(15)
        
        # Sol: Video Alanı
        video_layout = QVBoxLayout()
        video_layout.setSpacing(8)
        
        self.video_widget = QVideoWidget()
        self.video_widget.setStyleSheet("background-color: #000000; border: 1px solid #141417; border-radius: 6px;")
        video_layout.addWidget(self.video_widget, 1)
        
        # Video Altı Kontrolleri (Play, Forward, Time)
        control_bar = QHBoxLayout()
        control_bar.setContentsMargins(5, 5, 5, 5)
        
        self.lbl_current_time = QLabel("00:00:00.000 / 00:00:00.000")
        self.lbl_current_time.setStyleSheet("font-family: 'Consolas', monospace; font-size: 14px; color: #a0a0a5; background-color: #141417; padding: 6px 12px; border-radius: 4px; border: 1px solid #26262b;")
        control_bar.addWidget(self.lbl_current_time)
        
        control_bar.addStretch()
        
        self.btn_back_10 = QPushButton("↺ 10s")
        self.btn_back_10.setFixedSize(65, 36)
        self.btn_back_10.setStyleSheet("QPushButton { background-color: #141417; border: 1px solid #26262b; border-radius: 4px; color: #a0a0a5; font-weight: bold; } QPushButton:hover { background-color: #1a1a1f; color: white; }")
        self.btn_back_10.clicked.connect(self.skip_backward)
        
        self.btn_play = QPushButton("▶ Oynat")
        self.btn_play.setFixedSize(110, 36)
        self.btn_play.setStyleSheet("QPushButton { background-color: #2D63FF; color: white; border-radius: 4px; font-weight: bold; font-size: 13px; border: none; } QPushButton:hover { background-color: #4070FF; }")
        self.btn_play.clicked.connect(self.toggle_play)
        
        self.btn_fwd_10 = QPushButton("10s ↻")
        self.btn_fwd_10.setFixedSize(65, 36)
        self.btn_fwd_10.setStyleSheet("QPushButton { background-color: #141417; border: 1px solid #26262b; border-radius: 4px; color: #a0a0a5; font-weight: bold; } QPushButton:hover { background-color: #1a1a1f; color: white; }")
        self.btn_fwd_10.clicked.connect(self.skip_forward)
        
        control_bar.addWidget(self.btn_back_10)
        control_bar.addWidget(self.btn_play)
        control_bar.addWidget(self.btn_fwd_10)
        
        control_bar.addStretch()
        
        # NLE Araçları (Kes, Sil) video altına alındı
        btn_style = "QPushButton { background-color: #141417; color: #a0a0a5; border: 1px solid #26262b; border-radius: 4px; padding: 0 15px; height: 34px; font-size: 12px; font-weight: bold; } QPushButton:hover { background-color: #1a1a1f; color: white; }"
        
        self.btn_split = QPushButton("✂ Kes (S)")
        self.btn_split.setStyleSheet(btn_style.replace("#141417", "rgba(45, 99, 255, 0.1)").replace("color: #a0a0a5", "color: #5c8aff").replace("#26262b", "rgba(45, 99, 255, 0.25)"))
        
        self.btn_delete = QPushButton("🗑 Sil (Del)")
        self.btn_delete.setStyleSheet(btn_style.replace("#141417", "rgba(211, 47, 47, 0.1)").replace("color: #a0a0a5", "color: #ff5252").replace("#26262b", "rgba(211, 47, 47, 0.25)"))
        
        self.btn_undo = QPushButton("↶ Geri (Ctrl+Z)")
        self.btn_undo.setStyleSheet(btn_style)
        
        control_bar.addWidget(self.btn_split)
        control_bar.addWidget(self.btn_delete)
        control_bar.addWidget(self.btn_undo)
        
        video_layout.addLayout(control_bar)
        middle_area.addLayout(video_layout, 7)
        
        # Sağ: Inspector
        self.inspector_panel = QFrame()
        self.inspector_panel.setStyleSheet("QFrame { background-color: #0f0f11; border: 1px solid #1c1c21; border-radius: 6px; } QLabel { border: none; }")
        self.inspector_panel.setFixedWidth(300)
        
        inspector_layout = QVBoxLayout(self.inspector_panel)
        inspector_layout.setContentsMargins(25, 25, 25, 25)
        inspector_layout.setSpacing(15)
        
        lbl_insp_title = QLabel("INSPECTOR")
        lbl_insp_title.setStyleSheet("font-size: 11px; font-weight: bold; color: #55555d; letter-spacing: 2px;")
        lbl_insp_title.setAlignment(Qt.AlignCenter)
        inspector_layout.addWidget(lbl_insp_title)
        
        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet("border: none; background-color: #1c1c21; max-height: 1px;")
        inspector_layout.addWidget(sep)
        
        self.lbl_props_content = QLabel("-")
        self.lbl_props_content.setStyleSheet("color: #8a8a93; font-size: 13px; line-height: 1.6;")
        self.lbl_props_content.setWordWrap(True)
        inspector_layout.addWidget(self.lbl_props_content)
        
        inspector_layout.addSpacing(15)
        
        # Ses Kontrolü
        self.lbl_volume = QLabel("Ses Seviyesi: %100")
        self.lbl_volume.setStyleSheet("color: #E0E0E0; font-size: 13px; font-weight: bold;")
        self.lbl_volume.setVisible(False)
        inspector_layout.addWidget(self.lbl_volume)
        
        from PySide6.QtWidgets import QSlider
        self.slider_volume = QSlider(Qt.Horizontal)
        self.slider_volume.setRange(0, 200)
        self.slider_volume.setValue(100)
        self.slider_volume.setVisible(False)
        self.slider_volume.setStyleSheet("""
            QSlider::groove:horizontal { border-radius: 2px; height: 4px; background: #26262b; }
            QSlider::handle:horizontal { background: #2D63FF; width: 14px; height: 14px; margin: -5px 0; border-radius: 7px; }
            QSlider::sub-page:horizontal { background: #2D63FF; border-radius: 2px; }
        """)
        self.slider_volume.valueChanged.connect(self._on_volume_changed)
        inspector_layout.addWidget(self.slider_volume)
        
        from PySide6.QtWidgets import QCheckBox
        self.chk_black_screen = QCheckBox("Sesi Siyah Ekranla Uzat")
        self.chk_black_screen.setStyleSheet("QCheckBox { color: #d0d0d5; font-size: 12px; margin-top: 10px; }")
        self.chk_black_screen.setChecked(True)
        inspector_layout.addWidget(self.chk_black_screen)
        
        inspector_layout.addStretch()
        
        self.btn_open_export = QPushButton("RENDER")
        self.btn_open_export.setMinimumHeight(48)
        self.btn_open_export.setStyleSheet("QPushButton { background-color: #2D63FF; color: white; border-radius: 6px; font-weight: bold; font-size: 14px; letter-spacing: 1px; border: none; } QPushButton:hover { background-color: #4070FF; }")
        self.btn_open_export.clicked.connect(self._action_export)
        inspector_layout.addWidget(self.btn_open_export)
        
        middle_area.addWidget(self.inspector_panel)
        main_layout.addLayout(middle_area, 6)
        
        # Alt: Timeline
        self.timeline = AdvancedTimeline()
        self.timeline.setStyleSheet("background-color: #0f0f11; border: 1px solid #1c1c21; border-radius: 6px;")
        self.timeline.playhead_changed.connect(self.set_playhead)
        self.timeline.clip_selected.connect(self._on_clip_selected)
        
        # Timeline oluşturulduktan sonra butonları bağla
        self.btn_split.clicked.connect(self.timeline.split_at_playhead)
        self.btn_delete.clicked.connect(self.timeline.delete_selected)
        self.btn_undo.clicked.connect(self.timeline.undo)
        
        main_layout.addWidget(self.timeline, 2)
        
        # Media Player Init
        self.media_player = QMediaPlayer()
        self.audio_output = QAudioOutput()
        self.media_player.setAudioOutput(self.audio_output)
        self.media_player.setVideoOutput(self.video_widget)
        self.media_player.positionChanged.connect(self._on_player_position_changed)

    def _action_export(self):
        default_path = self._get_auto_filename()
        extend_audio = self.chk_black_screen.isChecked()
        dialog = ExportDialog(self, self.video_path, self.timeline.video_regions, self.timeline.audio_regions, default_path, self.duration, extend_audio)
        dialog.exec()

    def keyPressEvent(self, event):
        # Kısayol Tuşları
        if event.key() == Qt.Key_S:
            self.timeline.split_at_playhead()
        elif event.key() == Qt.Key_Delete:
            self.timeline.delete_selected()
        elif event.key() == Qt.Key_Z and event.modifiers() == Qt.ControlModifier:
            self.timeline.undo()
        elif event.key() == Qt.Key_Space:
            self.toggle_play()
        else:
            super().keyPressEvent(event)

    def load_video(self, path, meta):
        self.video_path = path
        self.metadata = meta
        self.duration = meta['duration']
        self.lbl_title.setText(os.path.basename(path))
        
        size_mb = meta.get('size', 0) / (1024 * 1024)
        details = (
            f"<b>Format:</b> {meta.get('format_name', 'Bilinmiyor')}<br><br>"
            f"<b>Boyut:</b> {size_mb:.2f} MB<br><br>"
            f"<b>Çözünürlük:</b> {meta.get('width', 0)}x{meta.get('height', 0)}<br><br>"
            f"<b>Video Codec:</b> {meta.get('vcodec', 'Yok')}<br><br>"
            f"<b>Ses Codec:</b> {meta.get('acodec', 'Yok')}"
        )
        self.lbl_props_content.setText(details)
        
        self.setFocusPolicy(Qt.StrongFocus)
        self.setFocus()
        
        self.media_player.setSource(QUrl.fromLocalFile(path))
        self.media_player.pause()
        self.is_playing = False
        self.btn_play.setText("▶ Oynat")
        
        self.timeline.set_video(path, meta['duration'])

    def toggle_play(self):
        if self.is_playing:
            self.media_player.pause()
            self.btn_play.setText("▶ Oynat")
        else:
            self.media_player.play()
            self.btn_play.setText("⏸ Duraklat")
        self.is_playing = not self.is_playing

    def skip_forward(self):
        pos = self.media_player.position() + 10000 
        self.set_playhead(pos / 1000.0)

    def skip_backward(self):
        pos = max(0, self.media_player.position() - 10000)
        self.set_playhead(pos / 1000.0)

    def _on_player_position_changed(self, position_ms):
        time_sec = position_ms / 1000.0
        
        # 1. Playback Gap-Skipping ve Siyah Ekran Mantığı
        if self.is_playing:
            in_video = False
            next_start = float('inf')
            
            for r in self.timeline.video_regions:
                if r['start'] <= time_sec <= r['end']:
                    in_video = True
                    break
                elif r['start'] > time_sec and r['start'] < next_start:
                    next_start = r['start']
                    
            in_audio = False
            next_start_a = float('inf')
            for r in self.timeline.audio_regions:
                if r['start'] <= time_sec <= r['end']:
                    in_audio = True
                    break
                elif r['start'] > time_sec and r['start'] < next_start_a:
                    next_start_a = r['start']
                    
            if self.chk_black_screen.isChecked():
                # AÇIK (Hibrit Zaman Çizelgesi): İkisi de yoksa zıpla!
                if not in_video and not in_audio:
                    next_hybrid = min(next_start, next_start_a)
                    if next_hybrid != float('inf'):
                        self.set_playhead(next_hybrid)
                        return
                    else:
                        self.toggle_play()
                        self.set_playhead(0)
                        return
                elif not in_video:
                    self.video_widget.setVisible(False)
                else:
                    self.video_widget.setVisible(True)
            else:
                # KAPALI (Kliplere Sıkı Sıkıya Bağlı): Sadece video yoksa zıpla!
                self.video_widget.setVisible(True)
                if not in_video:
                    if next_start != float('inf'):
                        self.set_playhead(next_start)
                        return
                    else:
                        self.toggle_play()
                        self.set_playhead(self.timeline.video_regions[0]['start'] if self.timeline.video_regions else 0)
                        return
                    
        # 2. Dynamic Audio Volume Tracking
        current_vol = 0.0 # Sessiz (boşlukta ses çıkmaz)
        for r in self.timeline.audio_regions:
            if r['start'] <= time_sec <= r['end']:
                current_vol = r.get('volume', 1.0)
                break
                
        self.audio_output.setVolume(current_vol)

        self.timeline.update_playhead(time_sec)
        self.lbl_current_time.setText(f"{self._format_time(time_sec)} / {self._format_time(self.duration)}")

    def set_playhead(self, time_sec):
        self.media_player.setPosition(int(time_sec * 1000))
        self.timeline.update_playhead(time_sec)

    def _on_clip_selected(self, clip_type, region_data):
        if clip_type == 'audio':
            self.slider_volume.setVisible(True)
            self.lbl_volume.setVisible(True)
            self.slider_volume.blockSignals(True)
            vol_percent = int(region_data.get('volume', 1.0) * 100)
            self.slider_volume.setValue(vol_percent)
            self.lbl_volume.setText(f"Ses: %{vol_percent}")
            self.slider_volume.blockSignals(False)
        else:
            self.slider_volume.setVisible(False)
            self.lbl_volume.setVisible(False)

    def _on_volume_changed(self, val):
        self.lbl_volume.setText(f"Ses: %{val}")
        self.timeline.set_volume_for_selected(val / 100.0)

    def _format_time(self, seconds):
        m, s = divmod(int(seconds), 60)
        ms = int((seconds - int(seconds)) * 1000)
        return f"{m:02d}:{s:02d}.{ms:03d}"

    def _get_auto_filename(self, suffix=""):
        base, ext = os.path.splitext(self.video_path)
        return f"{base}_edited{suffix}{ext}"
