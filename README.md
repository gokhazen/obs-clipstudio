# OBS Clip Studio

[![Python Version](https://img.shields.io/badge/python-3.9%20%7C%203.10%20%7C%203.11-blue?logo=python&logoColor=white)](https://www.python.org/)
[![GUI Framework](https://img.shields.io/badge/UI-PySide6-2D63FF?logo=qt&logoColor=white)](https://doc.qt.io/qtforpython-6/)
[![Media Engine](https://img.shields.io/badge/Engine-FFmpeg-007800?logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![Platform](https://img.shields.io/badge/platform-Windows-0078d7?logo=windows&logoColor=white)](https://www.microsoft.com/windows)
[![Theme](https://img.shields.io/badge/Theme-Dark-141417)](https://github.com/5ucos/PyQt-Dark-Theme)

**OBS Clip Studio**, yayıncılar ve içerik üreticileri için özel olarak tasarlanmış, **PySide6 (Qt)** tabanlı arayüzü ve gücünü **FFmpeg**'den alan modern, hafif ve yüksek performanslı bir **Non-Linear (Doğrusal Olmayan) Video Düzenleme ve Sıkıştırma programıdır**.

Özellikle OBS Studio ile kaydedilen ham yayın veya oyun videolarını hızlıca taramak, hassas kesimler yapmak, klipleri birleştirmek, dosya boyutunu hedeflenen sınırlara göre (örneğin Discord 8MB limiti) optimize etmek ve donanım hızlandırma (NVIDIA GPU) kullanarak çıktı almak için geliştirilmiştir.

---

## Öne Çıkan Özellikler

### 1. Gelişmiş Medya Havuzu ve Hızlı Tarayıcı
* **Çoklu Format Desteği:** MP4, MKV, MOV, AVI gibi popüler video formatlarının yanı sıra MP3, WAV, AAC, FLAC ses dosyalarını da destekler.
* **Akıllı Önbellek (Metadata Cache):** Klasördeki tüm dosyaların çözünürlük, süre, boyut ve oluşturulma tarihi gibi teknik bilgilerini FFprobe ile anlık okur ve JSON önbelleği sayesinde bir sonraki açılışta milisaniyeler içinde listeler.
* **Gelişmiş Sıralama & Arama:** Dosyaları isim (A-Z / Z-A), oluşturulma tarihi (Yeni/Eski), video süresi veya dosya boyutuna göre anında filtreleyip sıralayabilirsiniz.
* **Hızlı Dışa Aktarım (Direct Export):** Seçilen videoyu düzenleyiciye aktarmadan doğrudan Render penceresine gönderebilirsiniz.

### 2. Profesyonel Zaman Çizelgesi (Timeline) ve NLE Editor
* **Çoklu Parça (Multi-Clip) Desteği:** Bir video içerisinden dilediğiniz kadar farklı bölgeyi kesip bağımsız klipler haline getirebilir, bunları otomatik olarak birleştirebilirsiniz.
* **Hibrit Zaman Çizelgesi (Hybrid Timeline):** Video ve Ses kliplerinin senkronize veya bağımsız çalıştığı gelişmiş visual timeline yapısı. 
* **Boşluk Yönetimi (Black Screen Padding):** Videonun olmadığı ama sesin devam ettiği aralıklarda otomatik siyah ekran doldurma veya sadece video olan saniyeleri sıkı sıkıya kesme modları.
* **Klip Bazlı Ses Kontrolü:** Timeline üzerindeki ses parçalarının ses seviyesini bağımsız olarak (0% ile 200% arasında) ayarlayabilme ve dinamik ses izleme.
* **Geri Al (Undo - Ctrl+Z):** Yapılan yanlış kesme ve silme işlemlerini adım adım geri alabilme özgürlüğü.

### 3. Akıllı Render (Dışa Aktarma) Motoru
* **Çift Modlu Kesim:**
  1. **Kayıpsız Mod (Lossless Cut):** Videoyu yeniden kodlamadan (Stream Copy), orijinal kalitesini bozmadan sadece milisaniyeler içerisinde anında keser.
  2. **Akıllı Sıkıştırma Modu (Re-encoding):** Kaliteden minimum taviz vererek videoyu hedeflenen dosya boyutuna tam uyacak şekilde kodlar.
* **Discord Optimizasyonu:** Tek tıkla çıktı boyutunu tam **8 MB** sınırına göre ölçeklendirerek Discord üzerinde doğrudan paylaşılabilir hale getirir.
* **Özel Boyut (MB) Sıkıştırma:** Çıktı dosyasının tam olarak kaç MB olmasını istediğinizi siz belirlersiniz, FFmpeg bit oranını (bitrate) otomatik hesaplar.
* **Donanım Hızlandırma (NVIDIA NVENC GPU):** 
  * CPU tabanlı kodlama (`libx264`, `libx265`)
  * NVIDIA Ekran Kartları için donanım hızlandırmalı kodlama (`h264_nvenc`, `hevc_nvenc` - HEVC/H.265 preset desteği)
* **Kişiselleştirilebilir Akıllı Filigran (Watermark):**
  * Orijinal dosyanın oluşturulma tarihi ile render tarih/saatini dinamik olarak birleştirir.
  * Özelleştirilebilir marka yazısı ekler.
  * Filigran konumu seçilebilir (Sağ Alt, Sol Alt, Sağ Üst, Sol Üst) ve şeffaf siyah arka plan kutusu ile mükemmel okunabilirlik sağlar.

---

## Klavye Kısayolları

Düzenleme sürecinizi hızlandırmak için tasarlanmış NLE klavye kısayolları:

| Kısayol | İşlem | Açıklama |
|:---:|:---|:---|
| <kbd>Space</kbd> | **Oynat / Duraklat** | Videoyu duraklatır veya kaldığı yerden oynatır. |
| <kbd>S</kbd> | **Klibi Kes (Split)** | Zaman çizgisi imlecinin (Playhead) bulunduğu noktadan klibi ikiye böler. |
| <kbd>Delete</kbd> | **Seçileni Sil** | Seçili olan video veya ses klibini timeline'dan kaldırır. |
| <kbd>Ctrl</kbd> + <kbd>Z</kbd> | **Geri Al (Undo)** | Son yaptığınız kesme veya silme işlemini geri alır. |

---

## Sistem Mimarisi

Programın modüler yapısı ve bileşenlerin birbiriyle olan etkileşimi aşağıda şematize edilmiştir:

```mermaid
graph TD
    A[main.py: App Entry] --> B[ui/browser.py: VideoBrowser]
    A --> C[ui/editor.py: EditorView]
    
    B -->|Seçilen Medya & Metadata| C
    B -->|Hızlı Render| D[ui/export_dialog.py: ExportDialog]
    
    C -->|Zaman Çizelgesi Verisi| E[ui/timeline.py: AdvancedTimeline]
    C -->|Render Başlat| D
    
    D -->|FFmpeg / FFprobe Komutları| F[core/video_engine.py: VideoEngine]
    F -->|Çıktı & Hata Sinyalleri| D
    
    style A fill:#2D63FF,stroke:#000,stroke-width:2px,color:#fff
    style D fill:#d32f2f,stroke:#000,stroke-width:2px,color:#fff
    style F fill:#007800,stroke:#000,stroke-width:2px,color:#fff
```

---

## Kurulum ve Çalıştırma

### Gereksinimler
1. **Python 3.9 veya üzeri** sürüm kurulu olmalıdır.
2. **FFmpeg ve FFprobe** sisteminizde kurulu olmalı ve `PATH` ortam değişkenlerine eklenmiş olmalıdır.
   * *Windows için:* FFmpeg binary dosyalarını indirip `C:\ffmpeg\bin` gibi bir klasöre yerleştirin ve bu yolu Sistem PATH değişkenine ekleyin. Terminalde `ffmpeg -version` ve `ffprobe -version` komutlarının çalıştığından emin olun.

### 1. Kütüphanelerin Kurulumu
Gerekli Python paketlerini kurmak için terminalinizde aşağıdaki komutu çalıştırın:
```bash
pip install PySide6 pyqtdarktheme
```

### 2. Uygulamayı Başlatma
Proje dizininde terminali açıp aşağıdaki komutu çalıştırarak uygulamayı anında başlatabilirsiniz:
```bash
python main.py
```

---

## PyInstaller ile EXE Haline Getirme (Paketleme)

Uygulamayı harici bağımlılıklar olmadan tek bir çalıştırılabilir `.exe` dosyası haline getirmek için PyInstaller kullanabilirsiniz. Proje kök dizininde hazır bulunan `ClipStudio.spec` dosyası ile bu işlem oldukça basittir.

1. **PyInstaller Yükleyin:**
   ```bash
   pip install pyinstaller
   ```

2. **Derlemeyi Başlatın:**
   ```bash
   pyinstaller ClipStudio.spec
   ```

3. İşlem tamamlandığında tek parça çalıştırılabilir uygulamanız **`dist/`** klasörü altında yer alacaktır.

---

## Arayüz Tasarımı

OBS Clip Studio, modern video düzenleme yazılımlarının (DaVinci Resolve, Premiere Pro vb.) karanlık stüdyo temalarından ilham almıştır:
* **Dark Mode:** `pyqtdarktheme` ile gözü yormayan premium antrasit ve gece mavisi renk paleti.
* **Responsive Layout:** Farklı ekran çözünürlüklerine tam uyum sağlayan ve yeniden boyutlandırılabilen pencere düzeni.
* **Modern Tipografi:** Temiz, okunaklı ve monospaced zaman göstergeleri ile profesyonel görünüm.

---

## Lisans

Bu proje kişisel kullanım ve açık kaynaklı geliştirme amacıyla hazırlanmıştır. Detaylar ve kullanım şartları için lisans bilgilerini inceleyebilirsiniz.

---

*Geliştiren ve Katkıda Bulunan:* **mrander**  
*Keyifli düzenlemeler dileriz!*
