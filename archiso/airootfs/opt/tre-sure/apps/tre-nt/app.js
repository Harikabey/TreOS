const canvas=document.querySelector("#canvas"),ctx=canvas.getContext("2d");let drawing=false;
function resize(){const rect=canvas.getBoundingClientRect(),ratio=window.devicePixelRatio||1;const image=canvas.width&&canvas.height?canvas.toDataURL():"";canvas.width=rect.width*ratio;canvas.height=rect.height*ratio;ctx.setTransform(ratio,0,0,ratio,0,0);ctx.fillStyle="#f8fafc";ctx.fillRect(0,0,rect.width,rect.height);if(image){const old=new Image();old.onload=()=>ctx.drawImage(old,0,0,rect.width,rect.height);old.src=image;}}
function point(event){const rect=canvas.getBoundingClientRect();return{x:event.clientX-rect.left,y:event.clientY-rect.top};}
canvas.addEventListener("pointerdown",event=>{drawing=true;canvas.setPointerCapture(event.pointerId);const p=point(event);ctx.beginPath();ctx.moveTo(p.x,p.y);ctx.lineCap="round";ctx.lineJoin="round";ctx.strokeStyle=document.querySelector("#color").value;ctx.lineWidth=Number(document.querySelector("#size").value);});
canvas.addEventListener("pointermove",event=>{if(!drawing)return;const p=point(event);ctx.lineTo(p.x,p.y);ctx.stroke();});
canvas.addEventListener("pointerup",()=>drawing=false);canvas.addEventListener("pointercancel",()=>drawing=false);
document.querySelector("#clear").addEventListener("click",()=>{ctx.fillStyle="#f8fafc";ctx.fillRect(0,0,canvas.width,canvas.height);});
document.querySelector("#download").addEventListener("click",()=>{const link=document.createElement("a");link.download="tre-nt-cizim.png";link.href=canvas.toDataURL("image/png");link.click();});
new ResizeObserver(resize).observe(canvas);
