/* NEXUS: shared editor authorization; UI gate only, not a data security boundary. */
(()=>{"use strict";
const api=window.NexusAgenda;
if(!api)throw new Error("NexusAgenda must load before NexusAuth");
async function access(){const user=await api.access();return user?.papel==="editor"?user:null;}
async function login(email,password,remember){const user=await api.login(email,password,remember);if(user?.papel!=="editor"){await api.logout();throw Error("Conta sem autorização de editor.");}return user;}
window.NexusAuth=Object.freeze({access,login,logout:()=>api.logout()});
})();

(()=>{"use strict";
if(!document.documentElement.hasAttribute("data-nexus-restricted"))return;
const root=document.documentElement;
const base=new URL("../",document.currentScript.src);
let gate;
function show(){if(gate)return;root.classList.remove("nexus-authorized");gate=document.createElement("section");gate.id="nexus-login-gate";gate.innerHTML='<form><small>CORE | NEXUS</small><h1>Acesso restrito</h1><p>Entre com sua conta de editor.</p><label>E-mail<input type="email" required autocomplete="username"></label><label>Senha<input type="password" required autocomplete="current-password"></label><label class="remember"><input type="checkbox" checked> Lembrar de mim</label><button type="submit">Entrar</button><p role="alert"></p><a>Voltar ao Radar</a></form>';document.body.append(gate);gate.querySelector("a").href=new URL("index.html",base);const form=gate.querySelector("form");form.onsubmit=async e=>{e.preventDefault();const [email,password,remember]=form.querySelectorAll("input");const button=form.querySelector("button");button.disabled=true;try{await NexusAuth.login(email.value.trim(),password.value,remember.checked);location.reload();}catch(err){form.querySelector("[role=alert]").textContent=err.message||"Falha no acesso.";}finally{password.value="";button.disabled=false;}};}
function unlock(){gate?.remove();gate=null;root.classList.add("nexus-authorized");const b=document.createElement("button");b.id="nexus-global-logout";b.textContent="Sair do NEXUS";b.onclick=async()=>{b.disabled=true;try{await NexusAuth.logout();location.href=new URL("index.html",base);}catch(e){b.disabled=false;alert(e.message);}};document.body.append(b);}
async function init(){try{if(await NexusAuth.access())unlock();else show();}catch{show();}}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init,{once:true});else init();
window.addEventListener("pageshow",async e=>{if(e.persisted){try{if(!await NexusAuth.access())location.reload();}catch{location.reload();}}});
window.addEventListener("storage",e=>{if(e.key==="nexus-agenda-auth-v1"&&!e.newValue)location.reload();});
})();
