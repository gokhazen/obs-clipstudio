import os
import re
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QComboBox, QLineEdit, QFileDialog, 
                             QProgressBar, QMessageBox, QGroupBox, QFormLayout, 
                             QDoubleSpinBox, QTabWidget, QWidget, QCheckBox, QFrame)
from PySide6.QtCore import Qt, QProcess

class ExportDialog(QDialog):
    def __init__(self, parent=None, video_path="", video_regions=None, audio_regions=None, default_name="", duration=0.0, extend_audio=False):
        super().__init__(parent)
        self.setWindowTitle("Gelişmiş Dışa Aktarma (Multi-Clip)")
        self.setMinimumWidth(550)
        self.video_path = video_path
        self.video_regions = video_regions or [{'start': 0.0, 'end': duration}]
        self.audio_regions = audio_regions or [{'start': 0.0, 'end': duration, 'volume': 1.0}]
        self.duration = duration
        self.default_name = default_name
        self.extend_audio = extend_audio
        self.process = None
        
        self.init_ui()

    def init_ui(self):
        # Ana Layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        self.setStyleSheet("""
            QDialog { background-color: #0b0b0d; color: #E0E0E0; font-family: 'Segoe UI', sans-serif; }
            QLabel { color: #d0d0d5; font-size: 13px; }
            QComboBox, QLineEdit, QDoubleSpinBox { 
                background-color: #141417; border: 1px solid #26262b; 
                border-radius: 4px; padding: 8px; color: #E0E0E0; 
            }
            QComboBox::drop-down { border: none; }
            QComboBox:disabled, QDoubleSpinBox:disabled { background-color: #0f0f11; color: #555; border-color: #1a1a1f; }
            QProgressBar { border: 1px solid #26262b; border-radius: 4px; background-color: #141417; text-align: center; color: white; }
            QProgressBar::chunk { background-color: #2D63FF; border-radius: 3px; }
            QTabWidget::pane { border: 1px solid #1c1c21; border-radius: 6px; background-color: #0f0f11; top: -1px; }
            QTabBar::tab { background-color: #141417; color: #888; border: 1px solid #1c1c21; padding: 8px 16px; margin-right: 2px; border-top-left-radius: 4px; border-top-right-radius: 4px; }
            QTabBar::tab:selected { background-color: #0f0f11; color: #2D63FF; border-bottom: 2px solid #2D63FF; font-weight: bold; }
            QTabBar::tab:hover:!selected { background-color: #1a1a1f; color: #d0d0d5; }
            QGroupBox { font-size: 13px; font-weight: bold; color: #55555d; border: 1px solid #1c1c21; border-radius: 6px; margin-top: 15px; }
            QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top left; padding: 0 5px; left: 10px; color: #a0a0a5; }
            QCheckBox { color: #d0d0d5; font-size: 13px; }
        """)
        
        # Üst Başlık
        header = QLabel("RENDER AYARLARI")
        header.setStyleSheet("font-size: 16px; font-weight: bold; color: #FFFFFF; letter-spacing: 2px;")
        header.setAlignment(Qt.AlignCenter)
        layout.addWidget(header)
        
        # Tab Widget
        self.tabs = QTabWidget()
        
        # -----------------------------------------------------
        # TAB 1: Temel Ayarlar
        # -----------------------------------------------------
        tab_basic = QWidget()
        basic_layout = QVBoxLayout(tab_basic)
        basic_layout.setContentsMargins(20, 20, 20, 20)
        basic_layout.setSpacing(15)
        
        # Dosya Yolu
        basic_layout.addWidget(QLabel("Dışa Aktarım Konumu:"))
        path_layout = QHBoxLayout()
        self.txt_path = QLineEdit(self.default_name)
        self.txt_path.setReadOnly(True)
        path_layout.addWidget(self.txt_path)
        
        btn_browse = QPushButton("Gözat...")
        btn_browse.setStyleSheet("QPushButton { background-color: #1c1c21; border: 1px solid #26262b; border-radius: 4px; color: #a0a0a5; padding: 8px 15px; font-weight: bold; } QPushButton:hover { background-color: #26262b; color: white; }")
        btn_browse.clicked.connect(self.browse_path)
        path_layout.addWidget(btn_browse)
        basic_layout.addLayout(path_layout)
        
        # İşlem Modu
        mode_form = QFormLayout()
        mode_form.setSpacing(15)
        
        self.combo_mode = QComboBox()
        self.combo_mode.addItems([
            "Kayıpsız (Sadece TEK Parça Kesimde Çalışır)",
            "Discord Optimize (8 MB Sınırı)",
            "Özel Hedef Boyut (MB) Sıkıştırma",
            "Yüksek Kalite Sıkıştırma (H.264)",
            "Sadece Ses (MP3, WAV, AAC, FLAC)"
        ])
        self.combo_mode.currentIndexChanged.connect(self._update_ui_state)
        mode_form.addRow("İşlem Modu:", self.combo_mode)
        
        self.spin_target_mb = QDoubleSpinBox()
        self.spin_target_mb.setRange(1.0, 5000.0)
        self.spin_target_mb.setValue(25.0)
        self.spin_target_mb.setSuffix(" MB")
        mode_form.addRow("Hedef Boyut:", self.spin_target_mb)
        
        basic_layout.addLayout(mode_form)
        basic_layout.addStretch()
        self.tabs.addTab(tab_basic, "Temel Ayarlar")
        
        # -----------------------------------------------------
        # TAB 2: Görüntü ve Ses
        # -----------------------------------------------------
        tab_av = QWidget()
        av_layout = QVBoxLayout(tab_av)
        av_layout.setContentsMargins(20, 20, 20, 20)
        av_form = QFormLayout()
        av_form.setSpacing(15)
        
        lbl_v = QLabel("Video Ayarları")
        lbl_v.setStyleSheet("font-weight: bold; color: #2D63FF; margin-top: 5px; margin-bottom: 5px; font-size: 14px;")
        av_form.addRow(lbl_v)
        
        self.combo_res = QComboBox()
        self.combo_res.addItems(["Orijinal", "1080p", "720p", "480p", "360p"])
        av_form.addRow("Çözünürlük:", self.combo_res)
        
        self.combo_fps = QComboBox()
        self.combo_fps.addItems(["Orijinal", "60 FPS", "30 FPS", "24 FPS (Sinematik)"])
        av_form.addRow("Kare Hızı (FPS):", self.combo_fps)
        
        self.combo_encoder = QComboBox()
        self.combo_encoder.addItems([
            "Standart İşlemci (x264 - H.264)", 
            "NVIDIA Ekran Kartı (NVENC - H.264)",
            "Standart İşlemci (x265 - HEVC)",
            "NVIDIA Ekran Kartı (NVENC - HEVC)"
        ])
        av_form.addRow("Donanım Hızlandırma:", self.combo_encoder)
        
        lbl_a = QLabel("Ses Ayarları")
        lbl_a.setStyleSheet("font-weight: bold; color: #2D63FF; margin-top: 15px; margin-bottom: 5px; font-size: 14px;")
        av_form.addRow(lbl_a)
        
        self.combo_audio_fmt = QComboBox()
        self.combo_audio_fmt.addItems(["MP3 (Yüksek Kalite)", "WAV (Kayıpsız)", "AAC", "FLAC"])
        av_form.addRow("Ses Formatı:", self.combo_audio_fmt)
        
        av_layout.addLayout(av_form)
        av_layout.addStretch()
        self.tabs.addTab(tab_av, "Görüntü ve Ses")
        
        # -----------------------------------------------------
        # TAB 3: Efektler & Ekstralar
        # -----------------------------------------------------
        tab_extra = QWidget()
        extra_layout = QVBoxLayout(tab_extra)
        extra_layout.setContentsMargins(20, 20, 20, 20)
        
        wm_group = QGroupBox("Filigran (Watermark) Ayarları")
        wm_form = QFormLayout(wm_group)
        wm_form.setContentsMargins(15, 25, 15, 15)
        wm_form.setSpacing(12)
        
        self.chk_watermark = QCheckBox("Tarih / Saat Filigranı Ekle")
        self.chk_watermark.stateChanged.connect(self._update_ui_state)
        wm_form.addRow("", self.chk_watermark)
        
        self.combo_wm_pos = QComboBox()
        self.combo_wm_pos.addItems(["Sağ Alt", "Sol Alt", "Sağ Üst", "Sol Üst"])
        self.combo_wm_pos.setEnabled(False)
        wm_form.addRow("Filigran Konumu:", self.combo_wm_pos)
        
        extra_layout.addWidget(wm_group)
        extra_layout.addStretch()
        self.tabs.addTab(tab_extra, "Efektler")
        
        # Tab Widget'i Ana Layout'a ekle
        layout.addWidget(self.tabs)
        
        # -----------------------------------------------------
        # Progress ve Durum
        # -----------------------------------------------------
        status_layout = QVBoxLayout()
        status_layout.setSpacing(5)
        
        self.lbl_status = QLabel("Bekliyor...")
        self.lbl_status.setStyleSheet("color: #888891; font-style: italic; font-size: 12px;")
        status_layout.addWidget(self.lbl_status)
        
        self.progress = QProgressBar()
        self.progress.setFixedHeight(10)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        status_layout.addWidget(self.progress)
        
        layout.addLayout(status_layout)
        
        # -----------------------------------------------------
        # Butonlar
        # -----------------------------------------------------
        btn_layout = QHBoxLayout()
        btn_layout.setContentsMargins(0, 10, 0, 0)
        btn_layout.addStretch()
        
        self.btn_cancel = QPushButton("İptal Et")
        self.btn_cancel.setStyleSheet("QPushButton { background-color: transparent; border: 1px solid #26262b; border-radius: 4px; color: #a0a0a5; padding: 10px 25px; font-weight: bold; } QPushButton:hover { background-color: #1c1c21; color: white; }")
        self.btn_cancel.clicked.connect(self.cancel_export)
        btn_layout.addWidget(self.btn_cancel)
        
        self.btn_export = QPushButton("Render Başlat")
        self.btn_export.setStyleSheet("QPushButton { background-color: #2D63FF; color: white; padding: 10px 35px; border-radius: 4px; font-weight: bold; font-size: 14px; border: none; } QPushButton:hover { background-color: #4070FF; } QPushButton:disabled { background-color: #1c1c21; color: #555; }")
        self.btn_export.clicked.connect(self.start_export)
        btn_layout.addWidget(self.btn_export)
        
        layout.addLayout(btn_layout)
        
        # İlk durumu ayarla
        self._update_ui_state()

    def browse_path(self):
        path, _ = QFileDialog.getSaveFileName(self, "Kaydet", self.default_name, "Video Files (*.mp4)")
        if path:
            self.txt_path.setText(path)

    def _update_ui_state(self):
        mode = self.combo_mode.currentIndex()
        is_multi_clip = len(self.video_regions) > 1 or len(self.audio_regions) > 1
        
        if mode == 0: # Kayıpsız
            if is_multi_clip:
                self.lbl_status.setText("UYARI: Çoklu kesimlerde Kayıpsız Mod çalışmaz!")
                self.btn_export.setEnabled(False)
            else:
                self.btn_export.setEnabled(True)
                self.lbl_status.setText("Bekliyor...")
                
            self.combo_res.setEnabled(False)
            self.combo_fps.setEnabled(False)
            self.combo_encoder.setEnabled(False)
            self.combo_audio_fmt.setEnabled(True)
            self.spin_target_mb.setEnabled(False)
            self.chk_watermark.setEnabled(False)
        elif mode == 4: # Sadece Ses
            self.btn_export.setEnabled(True)
            self.combo_res.setEnabled(False)
            self.combo_fps.setEnabled(False)
            self.combo_encoder.setEnabled(False)
            self.combo_audio_fmt.setEnabled(True)
            self.spin_target_mb.setEnabled(False)
            self.chk_watermark.setEnabled(False)
        elif mode == 2: # Özel Hedef Boyut
            self.btn_export.setEnabled(True)
            self.combo_res.setEnabled(True)
            self.combo_fps.setEnabled(True)
            self.combo_encoder.setEnabled(True)
            self.combo_audio_fmt.setEnabled(False)
            self.spin_target_mb.setEnabled(True)
            self.chk_watermark.setEnabled(True)
        else:
            self.btn_export.setEnabled(True)
            self.combo_res.setEnabled(True)
            self.combo_fps.setEnabled(True)
            self.combo_encoder.setEnabled(True)
            self.combo_audio_fmt.setEnabled(False)
            self.spin_target_mb.setEnabled(False)
            self.chk_watermark.setEnabled(True)
            
        self.combo_wm_pos.setEnabled(self.chk_watermark.isChecked() and self.chk_watermark.isEnabled())

    def parse_time(self, time_str):
        parts = time_str.split(':')
        if len(parts) == 3:
            h = float(parts[0])
            m = float(parts[1])
            s = float(parts[2])
            return h * 3600 + m * 60 + s
        return 0.0

    def start_export(self):
        out_path = self.txt_path.text()
        if not out_path: return
            
        mode = self.combo_mode.currentIndex()
        res_text = self.combo_res.currentText()
        fps_text = self.combo_fps.currentText()
        encoder_idx = self.combo_encoder.currentIndex()
        
        if encoder_idx == 0:
            vcodec = "libx264"
        elif encoder_idx == 1:
            vcodec = "h264_nvenc"
        elif encoder_idx == 2:
            vcodec = "libx265"
        elif encoder_idx == 3:
            vcodec = "hevc_nvenc"
        else:
            vcodec = "libx264"
        
        cmd = ["ffmpeg", "-y"]
        
        is_single_clip = len(self.video_regions) == 1 and len(self.audio_regions) == 1
        has_volume_change = any(r.get('volume', 1.0) != 1.0 for r in self.audio_regions)
        
        if mode == 0 and is_single_clip and not has_volume_change:
            cmd.extend([
                "-ss", str(self.video_regions[0]['start']),
                "-i", self.video_path,
                "-t", str(self.video_regions[0]['end'] - self.video_regions[0]['start']),
                "-c:v", "copy", "-c:a", "copy"
            ])
            self.duration = self.video_regions[0]['end'] - self.video_regions[0]['start']
        else:
            cmd.extend(["-i", self.video_path])
            
            filter_complex = []
            
            # Ses volume ayarları global olarak uygulanır
            a_exprs = []
            for ar in self.audio_regions:
                a_exprs.append(f"if(between(t,{ar['start']},{ar['end']}),{ar.get('volume', 1.0)},")
            a_expr = "".join(a_exprs) + "0" + ")" * len(a_exprs) if a_exprs else "0"
            filter_complex.append(f"[0:a]volume='{a_expr}':eval=frame[a_masked]")
            
            if hasattr(self, 'extend_audio') and self.extend_audio:
                # AÇIK (Hibrit Çizelge - İkisinden birinin var olduğu her saniye tutulur)
                intervals_raw = [(r['start'], r['end']) for r in self.video_regions] + [(r['start'], r['end']) for r in self.audio_regions]
                intervals_raw.sort(key=lambda x: x[0])
                intervals = []
                for current in intervals_raw:
                    if not intervals:
                        intervals.append(current)
                    else:
                        last = intervals[-1]
                        if current[0] <= last[1]:
                            intervals[-1] = (last[0], max(last[1], current[1]))
                        else:
                            intervals.append(current)
                            
                v_exprs = [f"between(t,{r['start']},{r['end']})" for r in self.video_regions]
                v_enable = f"1-({'+'.join(v_exprs)})" if v_exprs else "1"
                filter_complex.append(f"[0:v]drawbox=color=black@1.0:t=fill:enable='{v_enable}'[v_masked]")
                v_source = "[v_masked]"
            else:
                # KAPALI (Sıkı Video Çizelgesi - Yalnızca video olan saniyeler tutulur)
                intervals = [(r['start'], r['end']) for r in self.video_regions]
                v_source = "[0:v]"
                
            concat_inputs = []
            for i, (vs, ve) in enumerate(intervals):
                filter_complex.append(f"{v_source}trim=start={vs}:end={ve},setpts=PTS-STARTPTS[v_{i}]")
                filter_complex.append(f"[a_masked]atrim=start={vs}:end={ve},asetpts=PTS-STARTPTS[a_{i}]")
                concat_inputs.append(f"[v_{i}][a_{i}]")
                
            if len(intervals) > 1:
                concat_str = "".join(concat_inputs)
                filter_complex.append(f"{concat_str}concat=n={len(intervals)}:v=1:a=1[vout][aout]")
            elif len(intervals) == 1:
                filter_complex.append(f"[v_0]null[vout]")
                filter_complex.append(f"[a_0]anull[aout]")
                
            self.duration = sum(e - s for s, e in intervals)
            if self.duration <= 0: self.duration = 1
            out_v = "[vout]"
            out_a = "[aout]"
            
            # Mod ayarları
            enc_args = []
            if mode == 1 or mode == 2:
                target_mb = 8.0 if mode == 1 else self.spin_target_mb.value()
                margin = 0.95
                total_bitrate = (target_mb * 8192 * margin) / self.duration
                audio_br = 128
                video_br = max(100, int(total_bitrate - audio_br))
                enc_args.extend(["-c:v", vcodec, "-b:v", f"{video_br}k", "-c:a", "aac", "-b:a", f"{audio_br}k"])
            elif mode == 3:
                enc_args.extend(["-c:v", vcodec, "-c:a", "aac", "-b:a", "192k"])
                if vcodec == "libx264":
                    enc_args.extend(["-crf", "18", "-preset", "slow"])
                else:
                    enc_args.extend(["-preset", "p6", "-tune", "hq", "-cq", "19"])
            elif mode == 4:
                audio_fmt = self.combo_audio_fmt.currentIndex()
                if audio_fmt == 0:
                    enc_args.extend(["-c:a", "libmp3lame", "-q:a", "2"])
                    out_path = os.path.splitext(out_path)[0] + ".mp3"
                elif audio_fmt == 1:
                    enc_args.extend(["-c:a", "pcm_s16le"])
                    out_path = os.path.splitext(out_path)[0] + ".wav"
                elif audio_fmt == 2:
                    enc_args.extend(["-c:a", "aac", "-b:a", "256k"])
                    out_path = os.path.splitext(out_path)[0] + ".aac"
                elif audio_fmt == 3:
                    enc_args.extend(["-c:a", "flac"])
                    out_path = os.path.splitext(out_path)[0] + ".flac"
                    
            # Filigran (Watermark)
            if mode in [1, 2, 3] and self.chk_watermark.isChecked():
                import datetime
                import tempfile
                import os
                
                now_str = datetime.datetime.now().strftime("%d.%m.%Y - %H:%M")
                
                try:
                    orig_time = os.path.getctime(self.video_path)
                    orig_str = datetime.datetime.fromtimestamp(orig_time).strftime("%d.%m.%Y - %H:%M")
                except:
                    orig_str = "Bilinmiyor"
                
                wm_text = f"Orijinal: {orig_str}\nEdit: {now_str}\nmrander Clip Studio"
                
                tf = tempfile.NamedTemporaryFile(delete=False, mode='w', encoding='utf-8', suffix='.txt')
                tf.write(wm_text)
                tf.close()
                self.temp_watermark_file = tf.name
                tf_path = tf.name.replace('\\', '/').replace(':', '\\\\\\:')
                
                pos_idx = self.combo_wm_pos.currentIndex()
                x_pos = "W-tw-20" if pos_idx in [0, 2] else "20"
                y_pos = "H-th-20" if pos_idx in [0, 1] else "20"
                
                font_path = "C\\\\\\:/Windows/Fonts/arial.ttf"
                
                wm_filter = f"drawtext=fontfile={font_path}:textfile={tf_path}:fontcolor=white@0.8:fontsize=24:x={x_pos}:y={y_pos}:box=1:boxcolor=black@0.4:boxborderw=5:line_spacing=8"
                filter_complex.append(f"{out_v}{wm_filter}[vwm]")
                out_v = "[vwm]"
                
            cmd.extend(["-filter_complex", ";".join(filter_complex)])
            
            if mode == 4:
                cmd.extend(["-map", out_a])
            else:
                cmd.extend(["-map", out_v, "-map", out_a])
                    
            cmd.extend(enc_args)

        cmd.append(out_path)
        
        self.btn_export.setEnabled(False)
        self.combo_mode.setEnabled(False)
        self.combo_res.setEnabled(False)
        self.combo_fps.setEnabled(False)
        self.combo_encoder.setEnabled(False)
        self.combo_audio_fmt.setEnabled(False)
        self.spin_target_mb.setEnabled(False)
        self.btn_cancel.setText("İşlemi Durdur (İptal)")
        self.btn_cancel.setStyleSheet("background-color: #d32f2f; color: white;")
        self.lbl_status.setText("İşlem başlatıldı...")
        
        self.process = QProcess(self)
        self.process.readyReadStandardError.connect(self._on_process_output)
        self.process.finished.connect(self._on_process_finished)
        
        self.process.start(cmd[0], cmd[1:])

    def _on_process_output(self):
        output = self.process.readAllStandardError().data().decode(errors='ignore')
        
        match = re.search(r"time=(\d{2}:\d{2}:\d{2}\.\d+)", output)
        if match:
            current_time = self.parse_time(match.group(1))
            progress = int((current_time / self.duration) * 100)
            self.progress.setValue(max(0, min(100, progress)))
            self.lbl_status.setText(f"İşleniyor... %{max(0, min(100, progress))}")

    def _on_process_finished(self, exit_code, exit_status):
        if hasattr(self, 'temp_watermark_file') and os.path.exists(self.temp_watermark_file):
            try:
                os.unlink(self.temp_watermark_file)
            except:
                pass

        if exit_code != 0 and exit_status == QProcess.NormalExit:
            self.lbl_status.setText("Hata oluştu!")
            self.progress.setValue(0)
            err_out = self.process.readAllStandardError().data().decode(errors='ignore')
            QMessageBox.critical(self, "İşlem Başarısız", f"FFmpeg bir hata ile karşılaştı.\n{err_out[-200:]}")
            self.btn_export.setEnabled(True)
            self.combo_mode.setEnabled(True)
            self._update_ui_state()
            self.btn_cancel.setText("İptal")
            self.btn_cancel.setStyleSheet("")
            return

        self.progress.setValue(100)
        self.lbl_status.setText("Tamamlandı!")
        
        out_path = self.txt_path.text()
        
        msg = QMessageBox(self)
        msg.setWindowTitle("Başarılı")
        msg.setText("Video başarıyla dışa aktarıldı!")
        msg.setIcon(QMessageBox.Information)
        
        btn_open = msg.addButton("Klasörde Göster", QMessageBox.ActionRole)
        btn_close = msg.addButton("Kapat", QMessageBox.RejectRole)
        
        msg.exec()
        
        if msg.clickedButton() == btn_open:
            import subprocess
            subprocess.Popen(f'explorer /select,"{os.path.normpath(out_path)}"')
            
        self.accept()

    def cancel_export(self):
        if self.process and self.process.state() == QProcess.Running:
            self.process.kill()
            self.lbl_status.setText("İşlem kullanıcı tarafından durduruldu.")
            QMessageBox.warning(self, "İptal Edildi", "Dışa aktarma işlemi durduruldu.")
        if hasattr(self, 'temp_watermark_file') and os.path.exists(self.temp_watermark_file):
            try:
                os.unlink(self.temp_watermark_file)
            except:
                pass
        self.reject()
