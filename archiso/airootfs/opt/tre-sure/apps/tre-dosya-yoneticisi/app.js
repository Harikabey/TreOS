const key="tre-sure-files";
function load(){return JSON.parse(localStorage.getItem(key)||"[]");}
function save(files){localStorage.setItem(key,JSON.stringify(files));}
function escapeHtml(text){return text.replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
function render(){
  const files=load();
  document.querySelector("#files").innerHTML=files.length?files.map(file=>`<article class="item"><div class="item-main"><h3>${escapeHtml(file.name)}</h3><p>${escapeHtml(file.content.slice(0,200)||"(Boş dosya)")}</p></div><div class="row"><button class="secondary copy" data-id="${file.id}">Kopyala</button><button class="danger delete" data-id="${file.id}">Sil</button></div></article>`).join(""):'<p class="muted">Çalışma alanı boş.</p>';
  document.querySelectorAll(".delete").forEach(button=>button.addEventListener("click",()=>{save(load().filter(file=>file.id!==button.dataset.id));render();}));
  document.querySelectorAll(".copy").forEach(button=>button.addEventListener("click",()=>{const files=load(),original=files.find(file=>file.id===button.dataset.id);if(original){files.push({...original,id:crypto.randomUUID(),name:`${original.name} - kopya`});save(files);render();}}));
}
document.querySelector("#form").addEventListener("submit",event=>{event.preventDefault();const name=document.querySelector("#name").value.trim();const files=load();if(files.some(file=>file.name===name)){document.querySelector("#status").textContent="Bu isimde bir dosya zaten var.";return;}files.push({id:crypto.randomUUID(),name,content:document.querySelector("#content").value});save(files);event.target.reset();document.querySelector("#status").textContent="Dosya çalışma alanına eklendi.";render();});
render();
