# Void Shot (Python / pygame)

## Kurulum

```
python -m pip install pygame numpy
```

Python 3.12 önerilir (3.13 ve 3.14'te pygame bazen kurulmaz).

## Başlatma

- Exe ile: `VoidShot.exe` dosyasına çift tıkla (bkz. aşağıdaki exe bölümü).
- Kaynak koddan: `py -3.12 main.py`

## Klasörler

```
main.py          giriş noktası, pencere ve olay döngüsü
game.py          oyun mantığı: ekranlar, engeller, çarpışma, ilerleme, kilitler
config.py        sabitler, metinler (2 dil: Türkçe, English), renkler, bölüm ayarları, kayıt
audio.py         ses efektleri
build_exe.bat    Windows için tek dosya exe üretir (dist/VoidShot.exe)
.github/         GitHub Actions ile Windows exe üretimi
LISANS.txt       kullanım ve lisans metni (oyun içinde de okunabilir)
tasarim/         tüm görsel katman
  ui.py          ekranlar, düğmeler, toplar, engeller, arka plan
  fonts/         yazı tipi (Fira Sans) ve OFL.txt lisansı
```

Tasarım klasöründe gösterilen tüm şekiller kodla çizilir, bu yüzden resim dosyası yoktur.

## Kontroller

| İşlem | Fare | Klavye |
|---|---|---|
| Nişan al | Fareyi hareket ettir | Ok tuşları |
| Ateş et | Tıkla ve bırak | Space / Enter |
| Duraklat | II düğmesi | Esc |
| Geri | Ekrandaki düğmeler | Esc |
| Tam ekran aç / kapat | | F11 |

## Notlar

- Bölümler: her bölüm tek bir kısım, bitince yüzde 100 olur. Bölüm ekranında her sayfada iki bölüm var, oklarla geçilir.
- Kendi bölümün: bölüm ekranının sol altındaki düğme.
- Kayıt dosyası: `~/.voidshot_save.json`.


## Oyunu exe olarak almak

Oyuncular için en kolay yol `VoidShot.exe` dosyasıdır. Python kurmaya gerek yoktur, çift tıklamak yeterlidir.

Yöntem 1, GitHub ile otomatik (önerilen): Projeyi GitHub'a yükleyin. `.github/workflows/build-exe.yml` dosyası Windows sunucusunda exe'yi derler. Actions sekmesinden "Build Windows EXE" işini çalıştırın, sonuçta `VoidShot.exe` indirilebilir. `v1.0.0` gibi bir etiket (tag) atarsanız exe Releases bölümüne de eklenir.

Yöntem 2, kendi bilgisayarınızda: Windows'ta `build_exe.bat` dosyasına çift tıklayın. Python 3.12 kurulu olmalıdır. Sonuç `dist/VoidShot.exe` olur.

Windows, imzasız exe dosyalarını ilk açılışta uyarabilir. "Yine de çalıştır" seçeneğiyle açılır.

Geliştirici notu: Kaynak koddan çalıştırmak için `python main.py` yeterlidir (pygame ve numpy gerekir).
