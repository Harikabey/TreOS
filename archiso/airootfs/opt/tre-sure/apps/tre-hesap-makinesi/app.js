const input = document.querySelector("#expression");
const result = document.querySelector("#result");
const keys = ["7","8","9","÷","4","5","6","×","1","2","3","−","C","0",".","+","(",")","⌫","="];
document.querySelector("#keys").innerHTML = keys.map(key => `<button class="${["C","⌫","(",")","="].includes(key) ? "secondary" : ""}" data-key="${key}">${key}</button>`).join("");
function calculate(source) {
  const tokens = source.replace(/[×x]/g,"*").replace(/[÷]/g,"/").replace(/[−]/g,"-").match(/\d+(?:\.\d+)?|[()+*/-]/g);
  if (!tokens || tokens.join("") !== source.replace(/\s+/g,"").replace(/[×x]/g,"*").replace(/[÷]/g,"/").replace(/[−]/g,"-")) throw Error("Geçersiz işlem");
  let pos = 0;
  function expression() { let n = term(); while(tokens[pos] === "+" || tokens[pos] === "-") { const op=tokens[pos++]; const r=term(); n=op==="+"?n+r:n-r; } return n; }
  function term() { let n = factor(); while(tokens[pos] === "*" || tokens[pos] === "/") { const op=tokens[pos++]; const r=factor(); if(op==="/"&&r===0) throw Error("Sıfıra bölünemez"); n=op==="*"?n*r:n/r; } return n; }
  function factor() { if(tokens[pos]==="-"){pos++;return -factor();} if(tokens[pos]==="+"){pos++;return factor();} if(tokens[pos]==="("){pos++;const n=expression();if(tokens[pos++]!==")")throw Error("Parantezleri kontrol et");return n;} const n=Number(tokens[pos++]);if(!Number.isFinite(n))throw Error("Geçersiz işlem");return n; }
  const answer=expression(); if(pos!==tokens.length||!Number.isFinite(answer))throw Error("Geçersiz işlem");return Number(answer.toPrecision(12));
}
document.querySelector("#keys").addEventListener("click", event => {
  const key=event.target.dataset.key;if(!key)return;
  if(key==="C"){input.value="";result.textContent="Sonuç burada görünür.";return;}
  if(key==="⌫"){input.value=input.value.slice(0,-1);return;}
  if(key==="="){try{result.textContent=String(calculate(input.value));}catch(error){result.textContent=error.message;}return;}
  input.value+=key;
});
input.addEventListener("keydown",event=>{if(event.key==="Enter"){event.preventDefault();try{result.textContent=String(calculate(input.value));}catch(error){result.textContent=error.message;}}});
