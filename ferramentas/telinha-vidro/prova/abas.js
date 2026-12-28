// GUARDAR A CONVERSA. Cada mensagem tem um id fixo; 'viu' diz ao servidor o que esta janela ja conheceu, para ele nao apagar o que outra janela gravou.
// Grava ao enviar e no fim. 'aba' numa mensagem quer dizer: esta sendo respondida nesta janela. Uma janela viva segura uma trava com o nome dela
var indo=false,ultId,ABA,VIU,TIROU,GR,FIM,saiu,parada,CANAL; // var: a base ja usa antes de chegar aqui
function novoId(){return String(ultId=Math.max((ultId||0)+1,Date.now()*1000+Math.floor(Math.random()*1000)))}
function poeCid(v){cid=v;gr('ey-cid',v);try{sessionStorage.setItem('ey-cid',v)}catch{}}
var OPROG; // 'o Elefante Y' ou 'o Anacoreta', dentro de frase
function leCid(){OPROG='o '+NOME.replace(/^O /,'');ABA=novoId();VIU=new Set;TIROU=[];GR=Promise.resolve();FIM=Promise.resolve();saiu=false;parada='';let s=null;try{s=sessionStorage.getItem('ey-cid')}catch{}cid=s??lg('ey-cid','');const de=lg('ey-cvid',null);CV=de===null||de===cid?lg('ey-cv',[]):[];if(MODO==='guardador'){cid='';CV=[]}}
const alheia=m=>m.aba&&m.aba!==ABA; // pendente em outra janela: nao mando a minha copia, que esta atrasada
function limpo(){return CV.filter(m=>!alheia(m)).map(({imgs,nova1,tic,...m})=>({...m,ni:imgs?.length||m.ni||0}))}
function gravaAqui(){const L=limpo();gr('ey-cvid',cid);for(const n of[20,6,2,1])try{localStorage.setItem('ey-cv',JSON.stringify(L.slice(-n)));break}catch{}return L}
// o aviso aparece na gaveta das conversas; com ela fechada, embaixo da pergunta
var NG=false;const avisaC=(t,...b)=>{diz(t,...b);if(document.documentElement.dataset.gav!=='1')$('pt').textContent=t};
function naoGuardou(t){NG=true;avisaC('A conversa não foi guardada. '+(t||'O programa não respondeu.'),'Tentar de novo',()=>{diz();grava()})}
function grava(){if(!CV.length)return;if(!cid)poeCid(String(Date.now()));const id=cid,L=gravaAqui(),tirou=TIROU,fora=new Set(CV.filter(alheia).map(m=>m.id));TIROU=[];if(!L.length)return;const o={id,msgs:L,viu:[...new Set([...VIU,...CV.map(m=>m.id).filter(Boolean)])].filter(x=>!fora.has(x))};
GR=GR.then(()=>manda('/conversa',o)).then(r=>{if(!r.ok)return naoGuardou(r.aviso);if(NG){NG=false;diz()}if(r.aviso)avisaC(r.aviso);if(r.juntou&&id===cid)encaixa(r.msgs);CANAL?.postMessage({cid:id,tirou});return verConversas()}).catch(()=>{if(!indo)naoGuardou()})}
// conversa antiga, sem id: a posicao serve, e da o mesmo nas duas janelas
const comId=L=>{L.forEach((m,i)=>{m.id=String(m.id||i+1);m.F||=[];m.P||=[];m.avisos||=[];m.r||='';m.q||=''});return L};
const vivas=async()=>{try{return new Set((await navigator.locks.query()).held.map(x=>x.name))}catch{return new Set}};
try{navigator.locks.request('ey-aba-'+ABA,()=>new Promise(()=>{})).catch(()=>{})}catch{}
// pergunta sem resposta: ou outra janela esta respondendo, ou foi interrompida
async function julga(L){const V=await vivas();for(const m of L){if(m.fim||m.prob||m.parou||m===enviando&&ocup)continue;if(alheia(m)&&V.has('ey-aba-'+m.aba)){vigia(m.aba);continue}if(m.aba||!m.avisos.length&&!m.r){delete m.aba;m.prob={...PRB.interrompida}}}return L}
const VIG=new Set;function vigia(a){if(VIG.has(a))return;VIG.add(a);navigator.locks.request('ey-aba-'+a,()=>{}).then(()=>{VIG.delete(a);sincroniza()}).catch(()=>{})}
function desenhaM(m){const[r,z]=bolha(m);citas(r,m);pe(m,z);if(alheia(m))z.prepend(el('p','av outra','Esta pergunta está sendo respondida em outra janela.'))}
async function mostra(L){const id=cid,n=CV.length;await julga(comId(L));if(id!==cid)return;if(ocup||CV.length!==n)return encaixa(L); // perguntou enquanto carregava
CV=L;VIU=new Set(L.map(m=>m.id));$('cl').append(la);la.hidden=true;$('pr').replaceChildren();CV.forEach(desenhaM);gravaAqui();CV.length&&painel({...CV.at(-1),fim:1});await pegaFila();fundo(1)}
// chegou coisa de outra janela: entra no lugar certo, sem mexer na resposta em andamento
function poe(m){let i=CV.findIndex(x=>+x.id>+m.id);if(i<0)i=CV.length;const antes=CV[i]&&ONDE.get(CV[i].P);CV.splice(i,0,m);VIU.add(m.id);desenhaM(m);if(antes)antes.before(ONDE.get(m.P));fundo()}
function encaixa(L){const id=cid;return julga(comId(L)).then(()=>{if(id!==cid)return;for(const m of L){const v=CV.find(x=>x.id===m.id);if(!v){if(!VIU.has(m.id))poe(m)}else if(v!==enviando&&alheia(v)&&(!alheia(m)||m.r.length>v.r.length)){const t=TIROU;tira(v);TIROU=t.filter(x=>x!==m.id);poe(m)}}gravaAqui()})}
async function sincroniza(tirou=[]){const id=cid;if(!id)return;let v;try{v=await J('/conversa?id='+id)}catch{return}if(id!==cid)return;for(const x of tirou){const m=CV.find(m=>m.id===x);if(m&&m!==enviando&&m!==ESPERA?.m){tira(m);TIROU=TIROU.filter(y=>y!==x)}}return encaixa(v.msgs)}
if(MODO!=='guardador')try{CANAL=new BroadcastChannel('ey');CANAL.onmessage=e=>{verConversas();if(e.data.cid===cid)sincroniza(e.data.tirou)}}catch{}
// FILA guardada por conversa. Volta parada, com Continuar
function salvaFila(solta){if(!cid)return;const T=lg('ey-filas',{}),meus=new Set(fila.map(x=>x.id)),L=(T[cid]||[]).filter(x=>x.aba!==ABA&&!meus.has(x.id)),p=com=>[...L,...fila.map(x=>({id:x.id,q:x.q,aba:solta?'':ABA,...(com?{f:x.f}:{ni:x.f.length})}))];for(const com of[1,0])try{const N=p(com);if(N.length)T[cid]=N;else delete T[cid];localStorage.setItem('ey-filas',JSON.stringify(T));break}catch{}}
function largaFila(){salvaFila(1);fila=[];parada='';$('fa').replaceChildren()}
async function pegaFila(){const id=cid,L=lg('ey-filas',{})[id];if(!L?.length||ocup||fila.length)return;const V=await vivas();if(id!==cid||ocup||fila.length)return;fila=L.filter(x=>!x.aba||x.aba===ABA||!V.has('ey-aba-'+x.aba)).map(x=>({id:x.id,q:x.q,f:x.f||[]}));parada=fila.length?'voltou':'';verFila()}
addEventListener('beforeunload',()=>{indo=true});addEventListener('pageshow',()=>{indo=false}); // recarregar corta a ligacao antes de fechar a pagina: isso nao e 'servidor fechado'
addEventListener('pagehide',()=>{if(CV.length&&cid)gravaAqui()});
// ao abrir: vale o que o servidor tem, mais o que so existe aqui (servidor fechado na hora)
(async()=>{const id=cid,loc=CV;let L=null;if(id)try{const v=await J('/conversa?id='+id);L=comId(v.msgs)}catch{}if(id!==cid)return;if(!L)L=comId(loc);else{const I=new Map(L.map(m=>[m.id,m]));for(const m of loc){if(!m.id)continue;const s=I.get(m.id);if(!s)L.push(m);else if(!s.fim&&!s.prob&&(m.fim||m.prob||m.r.length>s.r.length))L[L.indexOf(s)]=m}L.sort((a,b)=>a.id-b.id)}if(!L.length)return;await mostra(L);if(L.some(m=>m.prob?.titulo===PRB.interrompida.titulo)||!id)grava()})();
// CONTADOR: a IA le ate 12.000 letras. Nada e cortado aqui
const LIMQ=12000,conta=()=>{const n=$('pq').value.trim().length,c=$('cont');c.hidden=n<LIMQ*.85;c.classList.toggle('passou',n>LIMQ);const t=n>LIMQ?nf(n)+' letras. A IA só lê as primeiras '+nf(LIMQ)+'; o resto fica aqui, nada foi apagado.':nf(n)+' de '+nf(LIMQ)+' letras';if(!c.hidden&&c.textContent!==t)c.textContent=t};$('pq').addEventListener('input',conta);
{const v=Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value');Object.defineProperty($('pq'),'value',{get(){return v.get.call(this)},set(x){v.set.call(this,x);conta()}})}
// LIXEIRA DOS TEXTOS, nos Ajustes do mapa
async function verLixo(){let L=[];try{L=await J('/textos-apagados')}catch{}$('lxt').replaceChildren(...(Array.isArray(L)&&L.length?L.map(x=>linhaX(x.titulo,async()=>{const r=await manda('/recuperar',{d:x.id}).catch(()=>({}));if(!r.ok)return void($('n').textContent='Não consegui trazer de volta.');await recarrega();verLixo();$('n').textContent=x.titulo+' voltou para o mapa.'})):[el('p','s vz','Nada apagado. O que você apagar no mapa fica aqui.')]))}
$('en').addEventListener('click',()=>{if(!$('aj').hidden)verLixo()});const recarrega0=recarrega;recarrega=async()=>{await recarrega0();if(!$('aj').hidden)verLixo()};
