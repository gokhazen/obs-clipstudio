from PySide6.QtWidgets import QWidget
from PySide6.QtCore import Qt, QRect, QPoint, Signal, QRectF
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QFont

class AdvancedTimeline(QWidget):
    playhead_changed = Signal(float)
    clip_selected = Signal(str, dict) # type ('video' or 'audio'), region_data

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(110)
        self.setMouseTracking(True)
        
        self.duration = 0.0
        self.zoom_level = 1.0 
        self.scroll_offset = 0.0 
        self.playhead = 0.0
        
        self.video_regions = []
        self.audio_regions = []
        self.history = []
        
        self.dragging = None 
        self.last_mouse_x = 0

    def set_video(self, video_path, duration):
        self.duration = duration
        self.video_regions = [{'start': 0.0, 'end': duration, 'selected': True}]
        self.audio_regions = [{'start': 0.0, 'end': duration, 'selected': False, 'volume': 1.0}]
        self.history = []
        self.playhead = 0.0
        self.zoom_level = 1.0
        self.scroll_offset = 0.0
        self.update()

    def _save_state(self):
        import copy
        state = {
            'video': copy.deepcopy(self.video_regions),
            'audio': copy.deepcopy(self.audio_regions)
        }
        self.history.append(state)
        if len(self.history) > 20:
            self.history.pop(0)

    def undo(self):
        if not self.history: return
        state = self.history.pop()
        self.video_regions = state['video']
        self.audio_regions = state['audio']
        self.update()

    def split_at_playhead(self):
        self._save_state()
        changed = False
        
        for regions in (self.video_regions, self.audio_regions):
            for i, r in enumerate(regions):
                if r['selected'] and r['start'] < self.playhead < r['end']:
                    new_r1 = r.copy()
                    new_r1['end'] = self.playhead
                    
                    new_r2 = r.copy()
                    new_r2['start'] = self.playhead
                    new_r2['selected'] = False
                    
                    regions[i] = new_r1
                    regions.insert(i + 1, new_r2)
                    changed = True
                    break
                    
        if changed:
            self.update()

    def delete_selected(self):
        self._save_state()
        self.video_regions = [r for r in self.video_regions if not r['selected']]
        self.audio_regions = [r for r in self.audio_regions if not r['selected']]
        self.update()

    def update_playhead(self, time_sec):
        if self.dragging != 'playhead':
            self.playhead = min(self.duration, max(0.0, time_sec))
            self.update()

    def time_to_x(self, time_sec):
        visible_duration = self.duration / self.zoom_level
        if visible_duration <= 0: return 0
        rel_time = time_sec - self.scroll_offset
        return int((rel_time / visible_duration) * self.width())

    def x_to_time(self, x):
        visible_duration = self.duration / self.zoom_level
        rel_time = (x / self.width()) * visible_duration
        return max(0.0, min(self.duration, self.scroll_offset + rel_time))

    def set_volume_for_selected(self, vol):
        for r in self.audio_regions:
            if r.get('selected', False):
                r['volume'] = vol
        self.update()

    def paintEvent(self, event):
        if self.duration <= 0: return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        rect = self.rect()
        width = self.width()
        height = self.height()
        
        ruler_height = 25
        total_track_height = height - ruler_height - 10
        track_height = (total_track_height / 2) - 5
        
        video_y = ruler_height + 5
        audio_y = video_y + track_height + 10
        
        # 1. Arka Plan
        painter.fillRect(rect, QColor("#121212"))
        
        # 2. Time Ruler
        painter.fillRect(0, 0, width, ruler_height, QColor("#1e1e1e"))
        painter.setPen(QColor("#777777"))
        font = QFont("Segoe UI", 8)
        painter.setFont(font)
        
        visible_duration = self.duration / self.zoom_level
        step = max(1, int(visible_duration / 10)) 
        
        start_t = int(self.scroll_offset)
        end_t = int(self.scroll_offset + visible_duration)
        
        for t in range(start_t, end_t + step, step):
            x = self.time_to_x(t)
            if 0 <= x <= width:
                painter.drawLine(x, ruler_height - 6, x, ruler_height)
                mins, secs = divmod(t, 60)
                painter.drawText(x + 3, ruler_height - 8, f"{mins:02d}:{secs:02d}")

        # 3. Video Regions
        for r in self.video_regions:
            x_start = self.time_to_x(r['start'])
            x_end = self.time_to_x(r['end'])
            r_rect = QRectF(x_start, video_y, x_end - x_start, track_height)
            
            if r.get('selected', False):
                painter.setBrush(QColor("#3a5f8a")) 
                painter.setPen(QPen(QColor("#5c9cfa"), 2))
            else:
                painter.setBrush(QColor("#2a2a2a"))
                painter.setPen(QPen(QColor("#444"), 1))
                
            painter.drawRoundedRect(r_rect, 4, 4)
            
            if r.get('selected', False):
                handle_w = 8
                painter.setPen(Qt.NoPen)
                painter.setBrush(QColor("#ffffff"))
                painter.drawRoundedRect(x_start - handle_w/2, video_y + track_height/4, handle_w, track_height/2, 4, 4)
                painter.drawRoundedRect(x_end - handle_w/2, video_y + track_height/4, handle_w, track_height/2, 4, 4)

        # 4. Audio Regions
        import math
        for r in self.audio_regions:
            x_start = self.time_to_x(r['start'])
            x_end = self.time_to_x(r['end'])
            r_rect = QRectF(x_start, audio_y, x_end - x_start, track_height)
            
            if r.get('selected', False):
                painter.setBrush(QColor("#2d6a4f")) 
                painter.setPen(QPen(QColor("#40916c"), 2))
            else:
                painter.setBrush(QColor("#1a1a1a"))
                painter.setPen(QPen(QColor("#333"), 1))
                
            painter.drawRoundedRect(r_rect, 4, 4)
            
            # Gözlemsel Waveform ve Volüm Çizgisi
            vol = r.get('volume', 1.0)
            mid_y = audio_y + track_height/2
            v_y = audio_y + track_height - (track_height * min(1.0, vol / 2.0))
            
            painter.setPen(QPen(QColor("#4CAF50"), 1))
            painter.drawLine(x_start, v_y, x_end, v_y)
            
            # Waveform çizimi
            painter.setPen(QPen(QColor("#2b4a3a"), 1))
            step_x = max(1, int(width / 500))
            for wx in range(int(max(0, x_start)), int(min(width, x_end)), step_x):
                wt = self.x_to_time(wx)
                amp = abs(math.sin(wt * 5) * math.cos(wt * 13) * math.sin(wt * 31)) * (track_height * 0.4)
                amp = max(2.0, amp)
                painter.drawLine(wx, mid_y - amp, wx, mid_y + amp)
                
            if r.get('selected', False):
                handle_w = 8
                painter.setPen(Qt.NoPen)
                painter.setBrush(QColor("#ffffff"))
                painter.drawRoundedRect(x_start - handle_w/2, audio_y + track_height/4, handle_w, track_height/2, 4, 4)
                painter.drawRoundedRect(x_end - handle_w/2, audio_y + track_height/4, handle_w, track_height/2, 4, 4)
            
        # 5. Playhead
        x_play = self.time_to_x(self.playhead)
        painter.setPen(QPen(QColor("#ff3333"), 2))
        painter.drawLine(x_play, 0, x_play, height)
        
        painter.setBrush(QColor("#ff3333"))
        painter.drawPolygon([
            QPoint(x_play - 7, 0),
            QPoint(x_play + 7, 0),
            QPoint(x_play + 7, ruler_height - 10),
            QPoint(x_play, ruler_height),
            QPoint(x_play - 7, ruler_height - 10)
        ])

    def mousePressEvent(self, event):
        x = event.position().x()
        y = event.position().y()
        t = self.x_to_time(x)
        
        x_play = self.time_to_x(self.playhead)
        
        if abs(x - x_play) < 15 and y < 25:
            self.dragging = 'playhead'
            self.playhead = t
            self.playhead_changed.emit(self.playhead)
        elif y < 25:
            self.dragging = 'playhead'
            self.playhead = t
            self.playhead_changed.emit(self.playhead)
        else:
            self.dragging = 'scroll'
            
            # Bölge (Region) Seçimi ve Drag Handles (Tutamaklar)
            ruler_height = 25
            total_track_height = self.height() - ruler_height - 10
            track_height = (total_track_height / 2) - 5
            video_y = ruler_height + 5
            audio_y = video_y + track_height + 10
            
            clicked_handle = False
            if video_y <= y <= video_y + track_height:
                for i, r in enumerate(self.video_regions):
                    if not r.get('selected', False): continue
                    x_start = self.time_to_x(r['start'])
                    x_end = self.time_to_x(r['end'])
                    if abs(x - x_start) < 10:
                        self.dragging = ('resize_start', 'video', i)
                        clicked_handle = True; break
                    elif abs(x - x_end) < 10:
                        self.dragging = ('resize_end', 'video', i)
                        clicked_handle = True; break
                        
            if not clicked_handle and audio_y <= y <= audio_y + track_height:
                for i, r in enumerate(self.audio_regions):
                    if not r.get('selected', False): continue
                    x_start = self.time_to_x(r['start'])
                    x_end = self.time_to_x(r['end'])
                    if abs(x - x_start) < 10:
                        self.dragging = ('resize_start', 'audio', i)
                        clicked_handle = True; break
                    elif abs(x - x_end) < 10:
                        self.dragging = ('resize_end', 'audio', i)
                        clicked_handle = True; break
            
            if not clicked_handle:
                for r in self.video_regions: r['selected'] = False
                for r in self.audio_regions: r['selected'] = False
                
                if video_y <= y <= video_y + track_height:
                    for r in self.video_regions:
                        if r['start'] <= t <= r['end']:
                            r['selected'] = True
                            self.clip_selected.emit('video', r)
                            break
                elif audio_y <= y <= audio_y + track_height:
                    for r in self.audio_regions:
                        if r['start'] <= t <= r['end']:
                            r['selected'] = True
                            self.clip_selected.emit('audio', r)
                            break
            
        self.last_mouse_x = x
        self.update()

    def mouseMoveEvent(self, event):
        x = event.position().x()
        t = self.x_to_time(x)
        
        if event.buttons() & Qt.LeftButton:
            if isinstance(self.dragging, tuple):
                action, clip_type, idx = self.dragging
                regions = self.video_regions if clip_type == 'video' else self.audio_regions
                if 0 <= idx < len(regions):
                    r = regions[idx]
                    if action == 'resize_start':
                        min_t = 0.0 if idx == 0 else regions[idx-1]['end']
                        r['start'] = max(min_t, min(t, r['end'] - 0.1))
                    elif action == 'resize_end':
                        max_t = self.duration if idx == len(regions)-1 else regions[idx+1]['start']
                        r['end'] = min(max_t, max(t, r['start'] + 0.1))
                self.update()
            elif self.dragging == 'playhead':
                self.playhead = t
                self.playhead_changed.emit(self.playhead)
            elif self.dragging == 'scroll':
                dx = self.last_mouse_x - x
                dt = (dx / self.width()) * (self.duration / self.zoom_level)
                visible_duration = self.duration / self.zoom_level
                self.scroll_offset = max(0.0, min(self.duration - visible_duration, self.scroll_offset + dt))
                self.last_mouse_x = x
            self.update()

    def mouseReleaseEvent(self, event):
        self.dragging = None

    def wheelEvent(self, event):
        if event.modifiers() == Qt.ControlModifier:
            delta = event.angleDelta().y()
            if delta > 0:
                self.zoom_level = min(100.0, self.zoom_level * 1.15)
            else:
                self.zoom_level = max(1.0, self.zoom_level / 1.15)
                
            visible_duration = self.duration / self.zoom_level
            if self.scroll_offset + visible_duration > self.duration:
                self.scroll_offset = max(0, self.duration - visible_duration)
        else:
            delta = event.angleDelta().y()
            shift = (self.duration / self.zoom_level) * 0.05
            if delta > 0:
                self.scroll_offset = max(0.0, self.scroll_offset - shift)
            else:
                visible_duration = self.duration / self.zoom_level
                self.scroll_offset = min(self.duration - visible_duration, self.scroll_offset + shift)
                
        self.update()
