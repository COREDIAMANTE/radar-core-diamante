/* IRIS | Agenda compartilhada. A chave publicável não confere autorização;
   autenticação e políticas RLS do Supabase controlam todas as operações. */
(()=>{"use strict";
const URL="https://dzowpbrllezualukgjle.supabase.co";
const KEY="sb_publishable_1AVnTk6UWWX2ZDEDdv-f0w_x8D0YIrG";
// Nomes persistentes do Supabase e das sessões existentes: conservar para não perder dados nem logins.
const TABLE="nexus_horizonte_edicoes",COLS="id,operacao,dados,atualizado_em,atualizado_por";
// Use a different session key for each persistence mode. The legacy key
// is retained to preserve previously signed-in users.
const AUTH_KEYS={persistent:"nexus-agenda-auth-v1",session:"nexus-agenda-auth-session-v1"};
const storageFor=m=>m==="session"?window.sessionStorage:window.localStorage;
function hasStoredSession(m){try{return !!storageFor(m).getItem(AUTH_KEYS[m]);}catch{return false;}}
let mode=hasStoredSession("session")?"session":"persistent",sdkPending;
const clients=new Map();
function sdk(){
  if(!sdkPending)sdkPending=new Promise((resolve,reject)=>{
    const init=()=>{if(window.supabase?.createClient)resolve(window.supabase);else reject(Error("Biblioteca de conexão indisponível."));};
    if(window.supabase?.createClient){init();return;}
    const script=document.createElement("script");script.src="https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.121.0";script.async=true;
    const fail=()=>{clearTimeout(timer);script.remove();reject(Error("Biblioteca de conexão indisponível. Tente novamente."));};
    const timer=setTimeout(fail,12000);script.onload=()=>{clearTimeout(timer);init();};script.onerror=fail;document.head.append(script);
  }).catch(e=>{sdkPending=null;throw e;});
  return sdkPending;
}
function client(m=mode){
  if(!clients.has(m))clients.set(m,sdk().then(lib=>lib.createClient(URL,KEY,{auth:{persistSession:true,autoRefreshToken:true,detectSessionInUrl:false,storage:storageFor(m),storageKey:AUTH_KEYS[m]}})).catch(e=>{clients.delete(m);throw e;}));
  return clients.get(m);
}
async function clearMode(m){
  const exists=clients.has(m)||hasStoredSession(m);
  if(exists){try{const c=await client(m);await c.auth.signOut({scope:"local"});await c.auth.stopAutoRefresh();}catch{}}
  try{storageFor(m).removeItem(AUTH_KEYS[m]);}catch{}
}
function fail(error){if(error)throw Error(error.message||"Falha na conexão com o banco.");}
async function access(){const c=await client(),{data,error}=await c.auth.getSession();fail(error);if(!data.session)return null;const user=data.session.user;
  const res=await c.from("nexus_membros").select("papel").eq("user_id",user.id).maybeSingle();fail(res.error);
  if(!["editor","leitor"].includes(res.data?.papel))throw Error("Conta sem permissão para a agenda compartilhada.");
  return {id:user.id,email:user.email,papel:res.data.papel};
}
async function login(email,password,remember=false){
  const next=remember?"persistent":"session",previous=mode,c=await client(next);
  // A previously used client may have had token refresh stopped on logout.
  await c.auth.startAutoRefresh();
  const {error}=await c.auth.signInWithPassword({email,password});fail(error);
  mode=next;
  try{
    const a=await access();if(!a)throw Error("Sessão não iniciada.");
    if(previous!==next)await clearMode(previous);
    // Session-only login must not leave a remembered session behind.
    if(next==="session"&&previous!=="persistent")await clearMode("persistent");
    return a;
  }catch(e){await clearMode(next);mode=previous;throw e;}
}
async function logout(){const c=await client();const {error}=await c.auth.signOut({scope:"local"});fail(error);await c.auth.stopAutoRefresh();await clearMode(mode==="session"?"persistent":"session");}
async function rows(){const c=await client(),all=[];for(let start=0;;start+=250){const res=await c.from(TABLE).select(COLS).order("id").range(start,start+249);fail(res.error);all.push(...res.data);if(res.data.length<250)return all;}}
async function write(id,record,expected,user){const c=await client();let request;
  if(expected){
    if(record)request=c.from(TABLE).update({...record,atualizado_em:new Date().toISOString(),atualizado_por:user.id}).eq("id",id).eq("atualizado_em",expected.atualizado_em);
    else request=c.from(TABLE).delete().eq("id",id).eq("atualizado_em",expected.atualizado_em);
  }else{
    if(!record)return null;
    request=c.from(TABLE).insert({...record,id,atualizado_em:new Date().toISOString(),atualizado_por:user.id});
  }
  const res=await request.select(COLS).maybeSingle();
  if(res.error?.code==="23505"||(!res.error&&!res.data))throw Error("Outro colaborador alterou este compromisso. Feche o editor, atualize a agenda e tente novamente.");
  fail(res.error);return record?res.data:null;
}
window.IrisAgenda={access,login,logout,rows,write};
})();
