const input=document.querySelector("#url");
function address(){const url=new URL(input.value);if(!["http:","https:"].includes(url.protocol))throw Error("Yalnızca HTTP ve HTTPS adresleri desteklenir.");return url.href;}
document.querySelector("#form").addEventListener("submit",event=>{event.preventDefault();try{const url=address();document.querySelector("#frame").src=url;document.querySelector("#message").textContent="Bazı siteler güvenlik ayarları nedeniyle gömülü görüntülemeyi engelleyebilir.";}catch(error){document.querySelector("#message").textContent=error.message;}});
document.querySelector("#external").addEventListener("click",()=>{try{window.open(address(),"_blank","noopener,noreferrer");}catch(error){document.querySelector("#message").textContent=error.message;}});
