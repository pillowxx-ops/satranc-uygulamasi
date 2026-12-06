# ♞ Satranç Bulmaca Widget'ı

Ekranın köşesinde duran, her zaman üstte kalan küçük bir satranç bulmaca uygulaması.
Her gün bir bulmaca çözerek **Duolingo tarzı seri** tutarsın; istersen Lichess veya Chess.com
maçlarını **Stockfish** ile analiz edersin.

<p align="center"><img src="docs/ekran-tilki.png" alt="Tilki (piksel) temasında bulmaca ekranı" width="300"></p>

## Özellikler
- **Günlük bulmaca ve temalı bulmacalar:** Lichess'in açık bulmaca veritabanından seçilmiş, puana göre
  zorlaşan bulmacalar; çatal, açmaz, "2 hamlede mat" gibi temalara göre çalışma
- **Seri sistemi:** haftalık şerit, aylık takvim, kutlama kartı ve konfeti; seri tehlikedeyse akşam 20:00'de
  sistem tepsisinden hatırlatma
- **Maç analizi:** Lichess / Chess.com kullanıcı adınla son maçlarını çeker, Stockfish ile hamleleri
  sınıflandırır (hata, kaçırılan fırsat vb.)
- **Temalar:** Lichess, Chess.com tarzı ve 🦊 **Tilki**: elle çizilmiş 16×16 piksel taşlar
  (at = tilki kafası), ahşap tabela butonlar, saate göre şafak/gündüz/akşam/gece olan piksel sahne
- **Sesler:** uygulamanın kendi ürettiği efektler ya da Lichess'in özgür lisanslı ses setleri
- İstatistik ve ayarlar paneli, tek kopya çalışma, sistem tepsisi simgesi

## Kurulum (Windows)
```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe setup_data.py     # Stockfish, taş görselleri, bulmacalar, sesler (bir kez)
Satranc.bat                                 # uygulamayı başlatır
```
`setup_data.py` bağlantı koparsa kaldığı yerden devam eder. Bulmaca veritabanının ilk indirmesi
yaklaşık 280 MB'tır; içinden seçilen bulmacalar ~27 MB'lık yerel bir SQLite veritabanına yazılır.

## Proje yapısı
| Dosya | Görevi |
|---|---|
| `main.py` | Giriş noktası, sistem tepsisi, akşam hatırlatıcısı |
| `widget.py` | Her zaman üstte duran ana pencere |
| `board.py` | Satranç tahtası çizimi ve hamle girişi |
| `puzzles_ui.py`, `puzzle_themes.py` | Bulmaca ekranı ve tema listesi |
| `streak_ui.py` | Seri, takvim ve kutlama ekranları |
| `analysis_ui.py`, `engine.py`, `fetchers.py` | Maç çekme ve Stockfish analizi |
| `store.py` | SQLite: bulmacalar (salt okunur) ve kullanıcı ilerlemesi |
| `themes.py`, `wood.py`, `scene.py`, `pixel_pieces.py`, `icons.py` | Temalar ve Tilki piksel görselleri |
| `sounds.py`, `confetti.py` | Ses efektleri ve konfeti |
| `setup_data.py` | Dış kaynakları indirip hazırlar |

## Üçüncü taraf kaynaklar
Bu depoda yalnızca bu projenin kendi kodu ve görselleri bulunur. Aşağıdakiler `setup_data.py`
tarafından resmi kaynaklarından indirilir ve depoya eklenmez:

| Kaynak | Lisans |
|---|---|
| [Stockfish](https://github.com/official-stockfish/Stockfish) satranç motoru | GPLv3 |
| [Lichess bulmaca veritabanı](https://database.lichess.org/#puzzles) | CC0 |
| Lichess taş setleri: cburnett, merida, pixel, pirouetti, chessnut | GPLv2+ / AGPLv3+ / Apache 2.0 ([ayrıntılar](https://github.com/lichess-org/lila/blob/master/COPYING.md)) |
| Lichess ses setleri: SFX, Piyano, NES, Fütüristik | AGPLv3+ ([ayrıntılar](https://github.com/lichess-org/lila/blob/master/COPYING.md)) |
| [Monocraft](https://github.com/IdreesInc/Monocraft) yazı tipi (`assets/fonts`) | SIL OFL 1.1 |

"Chess.com tarzı" yalnızca bir renk temasıdır; Chess.com'a ait görsel kullanılmaz.
Maç çekme işlemi Lichess ve Chess.com'un herkese açık API'leri üzerinden yapılır.
