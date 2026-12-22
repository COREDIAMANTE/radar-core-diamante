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
let gate,checking=false;
const style=document.createElement("style");style.textContent=`html[data-nexus-restricted]:not(.nexus-authorized) body{background:#061a36!important}html #nexus-login-gate{position:fixed!important;inset:0!important;z-index:2147483647!important;background:radial-gradient(ellipse at top,#14324d,#091c30 65%,#061a36)!important;color:#eaf5ff!important}html #nexus-login-gate form{background:#14324d!important;color:#eaf5ff!important;border:1px solid #42617d!important;border-top:3px solid #d78b43!important}html #nexus-login-gate input:not([type=checkbox]){background:#091c30!important;color:#eaf5ff!important}html #nexus-login-gate button{background:#d78b43!important;color:#091c30!important}html.nexus-authorized .nexus-lock,html.nexus-authorized .nexus-lock-label{display:none!important}`;document.head.append(style);
function show(){root.classList.remove("nexus-authorized");document.getElementById("nexus-global-logout")?.remove();if(gate)return;gate=document.createElement("section");gate.id="nexus-login-gate";gate.innerHTML='<form><div class="nexus-login-brand"><img alt="CORE" src="https://corediamante.github.io/radar-core-diamante/assets/core-white.png"><strong>NEXUS</strong></div><small>Plataforma Integrada de Inteligência Regulatória</small><h1>Acesso restrito</h1><p>Entre com sua conta de editor.</p><label>E-mail<input type="email" required autocomplete="username"></label><label>Senha<input type="password" required autocomplete="current-password"></label><label class="remember"><input type="checkbox" checked> Lembrar de mim</label><button type="submit">Entrar</button><p role="alert"></p><a>Voltar ao Radar</a></form>';document.body.append(gate);gate.querySelector("a").href=new URL("index.html",base);const form=gate.querySelector("form");form.onsubmit=async e=>{e.preventDefault();const [email,password,remember]=form.querySelectorAll("input");const button=form.querySelector("button");button.disabled=true;try{await NexusAuth.login(email.value.trim(),password.value,remember.checked);location.reload();}catch(err){form.querySelector("[role=alert]").textContent=err.message||"Falha no acesso.";}finally{password.value="";button.disabled=false;}};}
function unlock(){gate?.remove();gate=null;root.classList.add("nexus-authorized");if(document.getElementById("nexus-global-logout"))return;const b=document.createElement("button");b.id="nexus-global-logout";b.textContent="Sair do NEXUS";b.onclick=async()=>{b.disabled=true;try{await NexusAuth.logout();location.href=new URL("index.html",base);}catch(e){b.disabled=false;alert(e.message);}};document.body.append(b);}
async function init(){if(checking)return;checking=true;try{if(await NexusAuth.access())unlock();else show();}catch{show();}finally{checking=false;}}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init,{once:true});else init();
window.addEventListener("pageshow",init);window.addEventListener("focus",init);document.addEventListener("visibilitychange",()=>{if(!document.hidden)init();});window.addEventListener("storage",e=>{if(e.key===null||e.key.startsWith("nexus-agenda-auth"))init();});setInterval(()=>{if(!document.hidden)init();},30000);
})();
