const key = "tre-sure-notes";
const title = document.querySelector("#title");
const body = document.querySelector("#body");
const status = document.querySelector("#status");
let activeId = null;
function readNotes() { return JSON.parse(localStorage.getItem(key) || "[]"); }
function render() {
  const notes = readNotes();
  document.querySelector("#notes").innerHTML = notes.length ? notes.map(note =>
    `<button class="item note" data-id="${note.id}"><span class="item-main"><strong>${escapeHtml(note.title || "Başlıksız not")}</strong><br><span class="muted">${escapeHtml(note.body.slice(0, 90))}</span></span></button>`
  ).join("") : '<p class="muted">Henüz kaydedilmiş not yok.</p>';
  document.querySelectorAll(".note").forEach(button => button.addEventListener("click", () => {
    const note = readNotes().find(item => item.id === button.dataset.id);
    if (!note) return;
    activeId = note.id; title.value = note.title; body.value = note.body; status.textContent = "Not açıldı.";
  }));
}
function escapeHtml(text) { return text.replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }
document.querySelector("#save").addEventListener("click", () => {
  const notes = readNotes();
  const note = {id: activeId || crypto.randomUUID(), title: title.value.trim(), body: body.value, updated: Date.now()};
  const index = notes.findIndex(item => item.id === note.id);
  if (index < 0) notes.unshift(note); else notes[index] = note;
  localStorage.setItem(key, JSON.stringify(notes)); activeId = note.id; status.textContent = "Not kaydedildi."; render();
});
document.querySelector("#new").addEventListener("click", () => {activeId = null; title.value = ""; body.value = ""; status.textContent = "Yeni not hazır.";});
render();
