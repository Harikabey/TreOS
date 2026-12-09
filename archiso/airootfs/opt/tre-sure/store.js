const apps = [
  ["tre-not-defteri", "Tre Not Defteri", "✎", "Yazılarını oluştur, kaydet ve daha sonra aç.", "Yazı"],
  ["tre-takvim", "Tre Takvim", "▦", "Etkinliklerini ekle ve programına göz at.", "Planlama"],
  ["tre-hesap-makinesi", "Tre Hesap Makinesi", "＋", "Günlük hesaplamalar için pratik araç.", "Araçlar"],
  ["tre-dosya-yoneticisi", "Tre Dosya Yöneticisi", "▤", "Çalışma alanındaki dosyaları düzenle.", "Dosyalar"],
  ["tre-terminal", "Tre Terminal", ">_", "Çalışma alanında basit komutlar çalıştır.", "Geliştirici"],
  ["tre-tarayici", "Tre Tarayıcı", "◎", "Web adreslerini aç veya tarayıcıda görüntüle.", "İnternet"],
  ["tre-akademi", "Tre Akademi", "⌂", "Kurs kataloğuna göz at.", "Öğrenme"],
  ["trejen", "Trejen", "♫", "Müzik koleksiyonunu keşfet.", "Eğlence"],
  ["tre-nt", "Tre-nt", "✿", "Çizim tuvaliyle fikirlerini karala.", "Yaratıcılık"],
  ["tre-forge", "Tre-Forge", "⚒", "AI eğitimi için arayüz ve örnek ayarlar.", "Geliştirici"],
  ["tre-fik", "Tre-fik", "▥", "Örnek veri görselleştirmelerine göz at.", "Veri"]
];
const grid = document.querySelector("#apps");
const search = document.querySelector("#search");
function render() {
  const query = search.value.trim().toLocaleLowerCase("tr");
  const visible = apps.filter(([, name, , description, category]) =>
    `${name} ${description} ${category}`.toLocaleLowerCase("tr").includes(query));
  document.querySelector("#count").textContent = `${visible.length} uygulama`;
  grid.innerHTML = visible.length ? visible.map(([id, name, icon, description, category]) =>
    `<a class="card" href="apps/${id}/index.html"><div class="card-head"><span class="app-icon" aria-hidden="true">${icon}</span><div><h3>${name}</h3><span class="name">${category}</span></div></div><p>${description}</p></a>`
  ).join("") : '<p class="empty">Aramana uygun uygulama bulunamadı.</p>';
}
search.addEventListener("input", render);
render();
