/* IRIS: shared editor authorization; UI gate only, not a data security boundary. */
(()=>{"use strict";
const api=window.IrisAgenda;
if(!api)throw new Error("IrisAgenda must load before IrisAuth");
async function access(){const user=await api.access();return user?.papel==="editor"?user:null;}
async function login(email,password,remember){const user=await api.login(email,password,remember);if(user?.papel!=="editor"){await api.logout();throw Error("Conta sem autorização de editor.");}return user;}
window.IrisAuth=Object.freeze({access,login,logout:()=>api.logout()});
})();

(()=>{"use strict";
if(!document.documentElement.hasAttribute("data-iris-restricted"))return;
const root=document.documentElement;
const base=new URL("../",document.currentScript.src);
let gate,checking=false;
const style=document.createElement("style");style.textContent=`html[data-iris-restricted]:not(.iris-authorized) body{background:#061a36!important}html #iris-login-gate{position:fixed!important;inset:0!important;z-index:2147483647!important;background:radial-gradient(ellipse at top,#14324d,#091c30 65%,#061a36)!important;color:#eaf5ff!important}html #iris-login-gate form{background:#14324d!important;color:#eaf5ff!important;border:1px solid #42617d!important;border-top:3px solid #d78b43!important}html #iris-login-gate input:not([type=checkbox]){background:#091c30!important;color:#eaf5ff!important}html #iris-login-gate button{background:#d78b43!important;color:#091c30!important}html.iris-authorized .iris-lock,html.iris-authorized .iris-lock-label{display:none!important}`;document.head.append(style);
function show(){root.classList.remove("iris-authorized");document.getElementById("iris-global-logout")?.remove();if(gate)return;gate=document.createElement("section");gate.id="iris-login-gate";gate.innerHTML='<form><div class="iris-login-brand"><img alt="CORE" src="https://corediamante.github.io/radar-core-diamante/assets/core-white.png"><strong>IRIS</strong></div><small>Inteligência Regulatória e Informação Setorial</small><h1>Acesso restrito</h1><p>Entre com sua conta de editor.</p><label>E-mail<input type="email" required autocomplete="username"></label><label>Senha<input type="password" required autocomplete="current-password"></label><label class="remember"><input type="checkbox" checked> Lembrar de mim</label><button type="submit">Entrar</button><p role="alert"></p><a>Voltar ao Radar</a></form>';document.body.append(gate);gate.querySelector("a").href=new URL("index.html",base);const form=gate.querySelector("form");form.onsubmit=async e=>{e.preventDefault();const [email,password,remember]=form.querySelectorAll("input");const button=form.querySelector("button");button.disabled=true;try{await IrisAuth.login(email.value.trim(),password.value,remember.checked);location.reload();}catch(err){form.querySelector("[role=alert]").textContent=err.message||"Falha no acesso.";}finally{password.value="";button.disabled=false;}};}
function unlock(){gate?.remove();gate=null;root.classList.add("iris-authorized");if(document.getElementById("iris-global-logout"))return;const b=document.createElement("button");b.id="iris-global-logout";b.textContent="Sair do IRIS";b.onclick=async()=>{b.disabled=true;try{await IrisAuth.logout();location.href=new URL("index.html",base);}catch(e){b.disabled=false;alert(e.message);}};document.body.append(b);}
async function init(){if(checking)return;checking=true;try{if(await IrisAuth.access())unlock();else show();}catch{show();}finally{checking=false;}}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init,{once:true});else init();
window.addEventListener("pageshow",init);window.addEventListener("focus",init);document.addEventListener("visibilitychange",()=>{if(!document.hidden)init();});window.addEventListener("storage",e=>{if(e.key===null||e.key.startsWith("nexus-agenda-auth"))init();});setInterval(()=>{if(!document.hidden)init();},30000);
})();
