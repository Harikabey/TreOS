const courses=[
  {title:"Web geliştirmeye giriş",category:"Yazılım",level:"Başlangıç",description:"HTML, CSS ve JavaScript ile ilk web sayfanı hazırla."},
  {title:"Python ile programlama",category:"Yazılım",level:"Başlangıç",description:"Değişkenlerden fonksiyonlara temel Python kavramları."},
  {title:"Arayüz tasarımının temelleri",category:"Tasarım",level:"Başlangıç",description:"Renk, tipografi ve düzen ilkeleriyle tanış."},
  {title:"Veri görselleştirmeye giriş",category:"Veri",level:"Orta",description:"Grafikleri seç, verideki örüntüleri görünür kıl."},
  {title:"Git ile sürüm kontrolü",category:"Yazılım",level:"Orta",description:"Projelerindeki değişiklikleri düzenli takip et."},
  {title:"Erişilebilir tasarım",category:"Tasarım",level:"Orta",description:"Herkes için kapsayıcı dijital deneyimler tasarla."}
];
function render(){const category=document.querySelector("#category").value;const filtered=courses.filter(course=>!category||course.category===category);document.querySelector("#courses").innerHTML=filtered.map(course=>`<article class="panel course"><span class="tag">${course.category} · ${course.level}</span><h2>${course.title}</h2><p>${course.description}</p></article>`).join("")||'<p class="muted">Bu kategoride kurs bulunamadı.</p>';}
document.querySelector("#category").addEventListener("change",render);render();
