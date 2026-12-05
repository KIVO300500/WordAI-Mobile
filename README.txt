WORD AI MOBILE — Android / iOS

Bu paket kaynak koddur; APK veya IPA değildir. Orijinal kelime verisi değiştirilmemiştir.

Windows masaüstü testi: Python 3.11 veya 3.12 ortamında `python -m pip install kivy certifi` ve `python main.py`.
Android: Linux veya WSL2 Ubuntu üzerinde Buildozer ve Android derleme bağımlılıklarını kurun (https://buildozer.readthedocs.io/en/latest/installation.html). Projeyi Linux ev dizinine kopyalayın. Proje dizininde `buildozer android debug` çalıştırın. APK bin/ altında oluşur. Telefona aktararak güvenilir kaynaktan yükleme izniyle kurun. Mağaza yayını için release imzası ve güncel hedef SDK gereklidir.
iOS: macOS, Xcode ve kivy-ios gereklidir. https://kivy.org/doc/stable/guide/packaging-ios.html adresindeki bağımlılıkları kurun. Ayrı Python ortamında kivy-ios kurduktan sonra `toolchain build python3 kivy` ve `toolchain create WordAI /tam/yol/WordAI_Mobile` çalıştırın. Oluşan Xcode projesini açın, Signing & Capabilities bölümünde kendi Team ve benzersiz bundle identifier seçin. Fiziksel iPhone seçip Run ile kurun. TestFlight/App Store için Apple Developer üyeliği ve dağıtım imzası gerekir. Araç sürümlerine göre ek bağımlılıklar gerekebilir.

Claude anahtarı yalnızca oturum belleğinde tutulur. API modeli orijinal koddaki değerdir, bağlantı doğrulanmadı. AI başarısız olursa yerel sözlük kullanılır. İngilizce tanımlar internet gerektirebilir. Arayüz İngilizcedir, kelimeler Türkçe veya İngilizce seçilebilir. Masaüstündeki flip/shake animasyonları bu sürümde yoktur. İstatistikler cihazda saklanır.

Doğrulama: Python sözdizimi, sözlük yükleme, kelime uzunlukları ve tekrarlı harf puanlama kontrol edildi. Kivy arayüzü ve mobil derleme fiziksel cihazda test edilmedi.
