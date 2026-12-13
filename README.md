# TreOS

TreOS, Arch Linux tabanlı bir masaüstü ISO'sudur. ISO, GitHub Actions tarafında
üretilir; bilgisayarınızda derleme yapmanız gerekmez.

## ISO'yu GitHub'dan indirme

1. Depoya GitHub üzerinden bir commit/push yapın. Her push otomatik olarak derlemeyi
   başlatır. İsterseniz depodaki **Actions** sekmesinden **Build TreOS ISO** iş
   akışını seçip **Run workflow** ile de başlatabilirsiniz.
2. Actions sekmesinde en üstteki çalışmayı açın ve **Build ISO in Arch Linux**
   adımının bitmesini bekleyin.
3. Çalışma başarılı olduğunda sayfanın **Artifacts** bölümündeki **TreOS.iso**
   dosyasını indirin. Artifact ZIP olarak iner; ZIP'i açıp içindeki `TreOS.iso`
   dosyasını kullanın.
4. Çalışma başarısız olursa aynı sayfadaki **TreOS-build-logs** artifact'ini indirin.
   Son derleme çıktıları ayrıca **Build ISO in Arch Linux** adımının loglarında
   görünür.

## ISO profili

- Taban ve paket kaynakları Arch Linux'un resmi `core` ve `extra` depolarıdır.
- Masaüstü `plasma-meta`; çekirdek şimdilik Arch Linux'un resmi `linux` paketidir.
- Arch'ın güncel resmi depolarında `xf86-video-vmware` bulunmadığından VMware
  grafikleri çekirdeğin `vmwgfx` sürücüsü ve Xorg'un modesetting sürücüsüyle
  kullanılabilir; `xf86-video-vesa` yedek olarak listelenir. Plasma'nın güncel
  `plasma-workspace` paketi X11 ve Wayland oturumlarını birlikte sağlar; ayrı
  `plasma-wayland-session` paketi yoktur. Türkçe locale etkinleştirilir; KDE
  çevirileri için ayrıca `kde-l10n-tr` paketi resmi depolarda bulunmaz.
- Masaüstü varsayılan olarak Türkçe dil ayarları ve TreOS'un açık renk KDE temasıyla
  açılır; canlı oturum `treos` kullanıcısıyla otomatik giriş yapar. İlk girişte
  TreOS ilk kurulum sihirbazı açılır. Duvar kağıdındaki metalik tire TreOS'un görsel
  kimliğidir.
- Wine ve Waydroid paketleri ISO'ya eklenir. Waydroid'in Android ortamını ilk kez
  kullanmadan önce Waydroid'in kendi kurulum/ilklendirme adımları gerekir.
- Herhangi bir CachyOS deposu veya sunucusu kullanılmaz. `linux-cachyos` ancak
  TreOS'un sahip olduğu bir paket deposu ve doğrulanmış paketler hazır olduğunda
  eklenmelidir.
- Derleme, Arch Linux container'ında `archiso` ile yapılır. Workflow, resmi
  `releng` profilindeki boot dosyalarını temel alıp bu depodaki paket ve profil
  ayarlarını uygular.
- ISO yalnızca UEFI ile önyüklenir. VirtualBox sanal makinesinde **System > Motherboard > Enable EFI** seçeneğini etkinleştirin.

## Tre-sure masaüstü uygulama mağazası

Tre-sure, PyQt5 ile hazırlanmış sade bir masaüstü uygulamasıdır. Uygulama
mağazasındaki **Yükle** düğmeleri, seçilen uygulamanın Python dosyasını
`Harikabey/Tre-sure` deposundan indirir; yönetici onayından sonra
`/usr/local/bin` altına kurar ve masaüstü kısayolu oluşturur.
Tre Tarayıcı kurulurken izin politikası dosyası da betiğin yanına kurulur.

## Tre AI masaüstü ve yerel sistem ajanı

Tre AI web uygulaması `/opt/tre-ai` altına derlenir ve bir Electron masaüstü
uygulaması `/usr/local/bin/tre-ai` olarak sunulur. `Tre AI` masaüstü kısayolu ve
KDE'deki **Meta+T** kısayolu uygulamayı açar. İlk giriş sihirbazı kullanıcı adını
ve ilgi alanlarını yerel `user_memories` kuyruğuna kaydeder; Tre AI hesabında
oturum açıldığında bu kayıtlar hesaptaki `user_memories` tablosuna aktarılır.

`tre-ai-agent.service`, Tre AI'nin yerel sistem işlemleri için yalnızca loopback
üzerinde çalışan, komut listesi kısıtlı bir ajan başlatır. Dosya değişiklikleri ve
paket kurulumları kullanıcı onayı gerektirir; dosya işlemleri ev diziniyle
sınırlandırılmıştır. Tre Dosya Yöneticisi, dosya listeleme/kopyalama/taşıma/silme
işlevlerine ve İndirilenler klasörünü dosya türüne göre düzenleme eylemine sahiptir.
Tre AI paneli masaüstü oturumunda ajan durumunu gösterir.

## `.tre` uygulama paketi oluşturma ve çalıştırma

Bir `.tre` dosyası ZIP arşividir. `manifest.json` arşivin kökünde, uygulama dosyası
ise manifestte belirtilen yolda bulunmalıdır. Örnek:

```text
ornek.tre
|-- manifest.json
`-- app.exe
```

`manifest.json` örnek içeriği:

```json
{
  "type": "exe",
  "file": "app.exe"
}
```

Android APK için `"type": "apk"` ve `"file": "uygulama.apk"` kullanın. Bu iki dosyayı
ZIP'e ekleyip arşivin uzantısını `.tre` olarak değiştirin. Linux'ta uygulama
başlatıcısı:

```bash
tre /dosyanin/yolu/ornek.tre
```

Başlatıcı `manifest.json`'u doğrular, arşivden sadece belirtilen uygulama dosyasını
geçici bir dizine çıkartır ve `exe` için Wine'ı, `apk` için Waydroid'i çağırır.
Arşiv içindeki yolların arşiv dışına çıkmasına izin verilmez. Manifest en fazla
1 MB, arşivdeki her dosya en fazla 1 GB ve toplam dosya boyutu en fazla 2 GB
olabilir. Manifest'e isteğe bağlı olarak payload dosyasının SHA-256 değerini
ekleyebilirsiniz:

```json
{
  "type": "exe",
  "file": "app.exe",
  "sha256": "<64 karakterlik SHA-256 özeti>"
}
```

APK'lar önce Waydroid'e kurulur, ardından başlatılır. APK çalıştırmak için
Waydroid'in kurulu ve başlatılmış olması gerekir.

## Depodaki ana dosyalar

- `.github/workflows/build-iso.yml`: Her push'ta ISO derler ve artifact yükler.
- `archiso/`: ISO adı, paket kaynakları ve kurulacak paketler.
- `tre_launcher.py`: `.tre` paketlerini çalıştıran betik; ISO'da `tre` komutu olarak
  kurulur.
- `manifest.json`: `.tre` arşivleri için örnek şablon.
