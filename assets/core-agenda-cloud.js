/* NEXUS | Agenda compartilhada. A chave publicável não confere autorização;
   autenticação e políticas RLS do Supabase controlam todas as operações. */
(()=>{"use strict";
const URL="https://dzowpbrllezualukgjle.supabase.co";
const KEY="sb_publishable_1AVnTk6UWWX2ZDEDdv-f0w_x8D0YIrG";
const TABLE="nexus_horizonte_edicoes",COLS="id,operacao,dados,atualizado_em,atualizado_por";
let pending;
function client(){
  if(!pending)pending=new Promise((resolve,reject)=>{
    const init=()=>{try{resolve(window.supabase.createClient(URL,KEY,{auth:{persistSession:true,autoRefreshToken:true,detectSessionInUrl:false,storageKey:"nexus-agenda-auth-v1"}}));}catch(e){reject(e);}};
    if(window.supabase?.createClient){init();return;}
    const script=document.createElement("script");script.src="https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.121.0";script.async=true;
    const fail=()=>{clearTimeout(timer);script.remove();reject(Error("Biblioteca de conexão indisponível. Tente novamente."));};
    const timer=setTimeout(fail,12000);script.onload=()=>{clearTimeout(timer);init();};script.onerror=fail;document.head.append(script);
  }).catch(e=>{pending=null;throw e;});
  return pending;
}
function fail(error){if(error)throw Error(error.message||"Falha na conexão com o banco.");}
async function access(){const c=await client(),{data,error}=await c.auth.getSession();fail(error);if(!data.session)return null;const user=data.session.user;
  const res=await c.from("nexus_membros").select("papel").eq("user_id",user.id).maybeSingle();fail(res.error);
  if(!["editor","leitor"].includes(res.data?.papel))throw Error("Conta sem permissão para a agenda compartilhada.");
  return {id:user.id,papel:res.data.papel};
}
async function login(email,password){const c=await client();const {error}=await c.auth.signInWithPassword({email,password});fail(error);try{const a=await access();if(!a)throw Error("Sessão não iniciada.");return a;}catch(e){await c.auth.signOut({scope:"local"}).catch(()=>{});throw e;}}
async function logout(){const c=await client();const {error}=await c.auth.signOut({scope:"local"});fail(error);}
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
window.NexusAgenda={access,login,logout,rows,write};
})();
