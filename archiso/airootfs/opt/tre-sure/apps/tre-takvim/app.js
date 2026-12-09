const key = "tre-sure-calendar";
function load() { return JSON.parse(localStorage.getItem(key) || "[]"); }
function render() {
  const events = load().sort((a,b) => a.date.localeCompare(b.date));
  document.querySelector("#events").innerHTML = events.length ? events.map(event =>
    `<article class="item"><div class="item-main"><span class="date">${new Date(event.date).toLocaleString("tr-TR")}</span><h3>${escapeHtml(event.name)}</h3><p>${escapeHtml(event.description || "")}</p></div><button class="danger delete" data-id="${event.id}" aria-label="${escapeHtml(event.name)} etkinliğini sil">Sil</button></article>`
  ).join("") : '<p class="muted">Henüz etkinlik yok. İlk planını ekle.</p>';
  document.querySelectorAll(".delete").forEach(button => button.addEventListener("click", () => {
    localStorage.setItem(key, JSON.stringify(load().filter(event => event.id !== button.dataset.id))); render();
  }));
}
function escapeHtml(text) { return text.replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }
document.querySelector("#form").addEventListener("submit", event => {
  event.preventDefault();
  const events = load();
  events.push({id: crypto.randomUUID(), name: document.querySelector("#name").value.trim(), date: document.querySelector("#date").value, description: document.querySelector("#description").value.trim()});
  localStorage.setItem(key, JSON.stringify(events)); event.target.reset(); document.querySelector("#status").textContent = "Etkinlik eklendi."; render();
});
render();
