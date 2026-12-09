const tracks=[
  {title:"Gece Işıkları",artist:"Trejen · Sakin",base:0},
  {title:"Yeni Bir Gün",artist:"Trejen · Neşeli",base:4},
  {title:"Yörünge",artist:"Trejen · Elektronik",base:7}
];
let currentUrl=null;
function makeTrack(seed){
  const sampleRate=22050,seconds=8,frames=sampleRate*seconds,buffer=new ArrayBuffer(44+frames*2),view=new DataView(buffer);
  const write=(offset,text)=>[...text].forEach((char,index)=>view.setUint8(offset+index,char.charCodeAt(0)));
  write(0,"RIFF");view.setUint32(4,36+frames*2,true);write(8,"WAVE");write(12,"fmt ");view.setUint32(16,16,true);view.setUint16(20,1,true);view.setUint16(22,1,true);view.setUint32(24,sampleRate,true);view.setUint32(28,sampleRate*2,true);view.setUint16(32,2,true);view.setUint16(34,16,true);write(36,"data");view.setUint32(40,frames*2,true);
  const scale=[0,2,4,7,9,7,4,2,0,2,4,7,11,9,7,4];
  for(let i=0;i<frames;i++){const t=i/sampleRate,step=Math.floor(t*2)%scale.length,within=(t*2)%1,frequency=220*Math.pow(2,(scale[(step+seed)%scale.length]+seed)/12),envelope=Math.min(1,within*10,(1-within)*5);const wave=Math.sin(2*Math.PI*frequency*t)+.25*Math.sin(4*Math.PI*frequency*t);view.setInt16(44+i*2,Math.round(wave*envelope*3800),true);}
  return new Blob([buffer],{type:"audio/wav"});
}
document.querySelector("#tracks").innerHTML=tracks.map((track,index)=>`<button class="track" data-index="${index}"><span>♫</span><span>${track.title}<br><small class="muted">${track.artist}</small></span></button>`).join("");
document.querySelectorAll(".track").forEach(button=>button.addEventListener("click",()=>{const track=tracks[Number(button.dataset.index)],audio=document.querySelector("#audio");document.querySelector("#title").textContent=track.title;document.querySelector("#artist").textContent=track.artist;document.querySelectorAll(".track").forEach(item=>item.setAttribute("aria-current",String(item===button)));if(currentUrl)URL.revokeObjectURL(currentUrl);currentUrl=URL.createObjectURL(makeTrack(track.base));audio.src=currentUrl;audio.play();}));
