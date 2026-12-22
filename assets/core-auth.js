/* NEXUS: shared editor authorization; UI gate only, not a data security boundary. */
(()=>{"use strict";
const api=window.NexusAgenda;
if(!api)throw new Error("NexusAgenda must load before NexusAuth");
async function access(){const user=await api.access();return user?.papel==="editor"?user:null;}
async function login(email,password,remember){const user=await api.login(email,password,remember);if(user?.papel!=="editor"){await api.logout();throw Error("Conta sem autorização de editor.");}return user;}
window.NexusAuth=Object.freeze({access,login,logout:()=>api.logout()});
})();
