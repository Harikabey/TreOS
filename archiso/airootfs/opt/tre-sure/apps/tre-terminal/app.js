const key="tre-sure-files";
const output=document.querySelector("#output");
function files(){return JSON.parse(localStorage.getItem(key)||"[]");}
function run(command){
  const [name,...args]=command.trim().split(/\s+/);
  switch(name){
    case "": return "";
    case "help": return "help, clear, date, pwd, ls, cat <dosya>, touch <dosya>, echo <metin> > <dosya>, cp <kaynak> <hedef>, rm <dosya>";
    case "clear": output.textContent="";return "";
    case "date": return new Date().toLocaleString("tr-TR");
    case "pwd": return "/workspace";
    case "ls": return files().map(file=>file.name).join("  ")||"(çalışma alanı boş)";
    case "cat": {const file=files().find(item=>item.name===args[0]);return file?file.content:"Dosya bulunamadı.";}
    case "touch": {if(!args[0])return "Kullanım: touch <dosya>";const list=files();if(list.some(f=>f.name===args[0]))return "Dosya zaten var.";list.push({id:crypto.randomUUID(),name:args[0],content:""});localStorage.setItem(key,JSON.stringify(list));return "Dosya oluşturuldu.";}
    case "echo": {const match=command.match(/^echo\s+(.*?)\s*>\s*(\S+)$/);if(!match)return args.join(" ");const list=files(),found=list.find(file=>file.name===match[2]);if(found)found.content=match[1];else list.push({id:crypto.randomUUID(),name:match[2],content:match[1]});localStorage.setItem(key,JSON.stringify(list));return "Dosyaya yazıldı.";}
    case "cp": {if(args.length!==2)return "Kullanım: cp <kaynak> <hedef>";const list=files(),source=list.find(file=>file.name===args[0]);if(!source)return "Kaynak dosya bulunamadı.";if(list.some(file=>file.name===args[1]))return "Hedef dosya zaten var.";list.push({id:crypto.randomUUID(),name:args[1],content:source.content});localStorage.setItem(key,JSON.stringify(list));return "Dosya kopyalandı.";}
    case "rm": {if(!args[0])return "Kullanım: rm <dosya>";const list=files();if(!list.some(file=>file.name===args[0]))return "Dosya bulunamadı.";localStorage.setItem(key,JSON.stringify(list.filter(file=>file.name!==args[0])));return "Dosya silindi.";}
    default:return `Bilinmeyen komut: ${name}. Yardım için help yaz.`;
  }
}
document.querySelector("#form").addEventListener("submit",event=>{event.preventDefault();const input=document.querySelector("#command"),command=input.value;const result=run(command);if(command.trim()!=="clear")output.textContent+=`\n$ ${command}${result?`\n${result}`:""}`;input.value="";output.scrollTop=output.scrollHeight;});
