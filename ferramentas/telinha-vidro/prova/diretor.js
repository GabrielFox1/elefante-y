// Diretor: escolhe a cena pelo passo de verdade da pesquisa. Desenha no processador, 16 vezes por segundo, e so quando da para ver
const COR_EL='cinza'; // 'cinza' ou 'cor'
const VAI={relatos:1,textos:1,internet:1,estudos:1,achavideo:1,video:1,encolhe:1,lendo:1,rodada:1,agente:1,segunda:1,aprova:1,recurso:1,indice:1,parte:2,le:1,filtra:1,falta:1,junta:2,escreve:2,nada:2,pensou:2,programa:2,leitura:1,leu:2,olha:2,calcula:2,wikioff:1,mapaindice:1,mapanota:2,mapaguarda:2,mapaliga:2},ESC=matchMedia('(prefers-color-scheme:dark)'),CALMA=matchMedia('(prefers-reduced-motion:reduce)');
let E=null,rel=0;
// O TEXTO VEM PRIMEIRO: quando a resposta comeca, a cena encolhe para uma faixa no fim da conversa (turbo.css, .peq)
// e a luz que cobre a janela inteira deixa livre a coluna de leitura
const desce=()=>{if(typeof fundo==='function')fundo()};
// quando algo encolhe, o navegador puxa a conversa para cima sozinho. Isso nao e a pessoa rolando: a conversa continua acompanhando o texto.
// Roda antes do ouvinte de original.html, que compara com 'ult'
{const p=document.getElementById('pr');p?.addEventListener('scroll',()=>{if(gruda&&p.scrollHeight-p.scrollTop-p.clientHeight<6)ult=p.scrollTop},{capture:true,passive:true})}
function livraTexto(e){
  if(!e.m.r)return;
  if(!e.peq){e.peq=1;e.pal.classList.add('peq');desce()}
  const p=e.pal.getBoundingClientRect(),y=Math.round(p.top),
    corte=`linear-gradient(transparent ${y}px,#000 ${y+40}px),linear-gradient(90deg,#000 ${Math.round(p.left)-60}px,transparent ${Math.round(p.left)-20}px ${Math.round(p.right)+20}px,#000 ${Math.round(p.right)+60}px)`;
  document.documentElement.style.setProperty('--corte',corte);
}
const nota=m=>{const v=m.rev;if(!v)return'';if(v.falhou)return'falhou';if(v.dif||v.fuga||v.pontos.some(x=>x.estado==='errado'))return'ruim';return v.pontos.every(x=>x.estado==='prova'||x.estado==='conta')?'ok':'meio'};
const tudoSolto=()=>document.documentElement.style.removeProperty('--corte');
function fecha(){tudoSolto();MAL.limpa();somPara();PD.pousa();clearInterval(rel);rel=0;const p=E?.pal;E=null;if(!p?.isConnected)return;const v=p.getBoundingClientRect();if(CALMA.matches||v.bottom<0||v.top>innerHeight)return p.remove();p.style.height=p.offsetHeight+'px';p.offsetHeight;p.classList.add('sai');setTimeout(()=>p.remove(),320)}
// MUSICA do Super Ultra: e um arquivo da pessoa, em bancos/som. Sem o arquivo, ou desligada, a cena roda sem som e mais curta
let SOM=null,somUrl='',somLig=true;try{somLig=localStorage.getItem('ey-som2')!=='0'}catch{}
const somPega=()=>{if(somUrl)return;somUrl='-';fetch('/som').then(r=>r.ok?r.blob():0).then(b=>{somUrl=b?URL.createObjectURL(b):'-'}).catch(()=>{})};
function somToca(){if(!somLig||somUrl.length<3)return false;SOM?.pause();SOM=new Audio(somUrl);SOM.volume=.8;SOM.play().catch(()=>{});return true}
// a chave fica em Opcoes, Mais opcoes. Ligar no meio da cena continua do ponto certo
function som(v){if(v===undefined)return somLig;somLig=v;try{localStorage.setItem('ey-som2',v?'1':'0')}catch{}if(!v)SOM?.pause();else if(SOM&&!SOM.ended)SOM.play().catch(()=>{});else if(E?.ini){const s=(performance.now()-E.ini)/1000;if(s<40&&somToca())SOM.currentTime=s}}
const somVai=s=>{if(SOM&&SOM.currentTime<s)SOM.currentTime=s};
function somPara(){const s=SOM;SOM=null;if(!s)return;const v=s.volume,t0=performance.now(),i=setInterval(()=>{const k=1-(performance.now()-t0)/1400;if(k<=0){s.pause();clearInterval(i)}else s.volume=v*k},50)}
// nevoa e aneis em volta dele, de verdade em 3D (CSS): seguem o boneco. O estilo esta em turbo.css
function clima(e,q){const f=e.forte||e.pt>TIRO;if(!e.sup||!f&&!e.nev)return;if(!e.nev){const n=e.nev=document.createElement('div');n.className='mana';n.setAttribute('aria-hidden','true');n.innerHTML='<i></i><i></i><i></i><u></u><b></b>';e.pal.prepend(n);desce()}
const c=e.X.canvas,w=c.offsetWidth/EL_L,D=TIRO+BATE,k=e.forte?1:e.pt>=D?1:.15+.5*Math.max(0,(e.pt-TIRO)/BATE);e.nev.style.cssText=`left:${c.offsetLeft+ULT[0]*w}px;top:${c.offsetTop+(ULT[1]-26)*w}px;--k:${k.toFixed(2)};--w:${w.toFixed(2)}`;const sol=e.pt>=D&&e.pt<D+1.4&&!e.forte;if(sol&&!e.sol){e.sol=1;const q=c.getBoundingClientRect();PD.explode(q.left+ULT[0]*w,q.top+(ULT[1]-26)*w);setTimeout(()=>E===e&&PD.solta(),900)}e.nev.classList.toggle('solta',sol);e.nev.hidden=!f||e.cena===5&&e.t>3.6}
function comeca(m,casa){tudoSolto();MAL.limpa();clearInterval(rel);somPara();PD.pousa();if(+document.getElementById('nl2').value>12&&animado())somPega();E?.pal.remove();const pal=document.createElement('div'),c=document.createElement('canvas'),l=document.createElement('p');pal.className='pal';c.width=EL_L;c.height=EL_A;c.setAttribute('aria-hidden','true');l.className='s';pal.append(c,l);casa.append(pal);E={m,pal,l,X:c.getContext('2d'),cena:0,t:0,alvo:0,foi:0,sup:+document.getElementById('nl2').value>12&&animado(),liv:[],i:0,u:0,fim:-1,acabou:0,res:'',ult:performance.now(),chave:'',ve:1};new IntersectionObserver(([x],o)=>{if(!pal.isConnected)o.disconnect();else if(E?.pal===pal)E.ve=x.isIntersecting}).observe(c);desenha();rel=setInterval(bate,62)}
// pergunta quase impossivel: a cena de maluco.js toma o lugar da que estava. No Super Ultra, o poder e a musica param
function enlouquece(e,tipo){e.mal=(tipo==='maluco'?MAL:APERTO).comeca(e.cena===1||e.cena===0&&e.t>6.9?'livro':'carta');if(e.sup){e.sup=e.forte=e.pt=0;e.nev?.remove();e.nev=0;somPara();PD.pousa()}}
function passo(m,reve){if(!E||E.m!==m||!m.P.length)return;E.fila='';const mal=!E.mal&&m.P.find(x=>x[0]==='maluco'||x[0]==='aperto');if(mal)enlouquece(E,mal[0]);const k=m.P.at(-1)?.[0],a=reve.includes(k)?3:VAI[k]||0;if(a===1)E.foi=1;E.alvo=Math.max(E.alvo,a);for(const f of m.F){const n=f.livro.replace(/^\[[^\]]+\] /,'').replace(/\.txt$/,'').replace(/ \[sem revisão\]$/,'');if(!E.liv.some(x=>x===n))E.liv.push(n)}}
function termina(m,parou){if(!E||E.m!==m)return;if(parou||document.hidden||!E.pal.offsetParent)return fecha();E.acabou=1;E.res=nota(m);entrega(E)}
// a resposta chegou: seja qual for a cena, ele so entrega e se recolhe. Ao todo, menos de 2 segundos
function entrega(e){if(!e.ve)return fecha();if(e.mal){e.mal.ok=1;MAL.limpa()}document.getElementById('pdb')?.remove();e.fila='';e.cena=5;e.t=1.6;e.fim0=performance.now();desenha()}
// esperando a placa: a cena da fila fica ate chegar o proximo passo
function espera(m,txt){if(!E||E.m!==m)return;E.fila=txt;E.tf??=0}
const vaiPara=n=>{E.cena=n;E.t=0};
function anda(d){if(E.fila&&!E.acabou)return void(E.tf+=d);const e=E;if(e.acabou){e.t+=d*1.4;if(!e.ve||performance.now()-e.fim0>1450)fecha();return}if(e.mal&&!e.mal.ok){if(e.mal.quem.anda(e.mal,d,e.m.r||e.acabou,e)){/* explodiu e ainda vai pesquisar: procura chamuscado */if(e.mal.quem===MAL&&e.alvo<2&&!e.m.r&&!e.acabou)e.mal=APERTO.comeca('livro',{sujo:e.mal.sujo,direto:1});else{e.mal.ok=e.leu=e.foi=1;vaiPara(2)}}return}const tras=e.acabou||e.alvo>e.cena;if(tras)d*=1.6;e.t+=d;
if(e.cena===0){if(e.sup&&!e.bolaOk){if(!e.bo){e.bo=1;e.bt0=performance.now();PD.bola(()=>{const c=e.X.canvas,r=c.getBoundingClientRect();return[r.left+24/EL_L*r.width,r.top+38/EL_A*r.height]},()=>e.bolaOk=1)}if(e.t>1.32)e.t=1.32;if(performance.now()-e.bt0>5000)e.bolaOk=1;return}if(e.sup&&e.t>3.1&&!e.forte){e.t=3.1;const v=d/(tras?1.6:1);e.pt=(e.pt||0)+v;if(!e.bateu&&e.pt>=TIRO){e.bateu=1;setTimeout(()=>E===e&&PD.prepara(),1300);e.ini=performance.now();BATE=somToca()?6.3:2.9}if(e.bateu){const B=BATE>4?[1.1,2.05,2.93,3.75,4.51]:[.7,1.35,1.9];e.bt??=0;if(e.bt<B.length&&e.pt-TIRO>=B[e.bt]){PD.bate(e.bt/(B.length-1));e.bt++}}if(e.acabou&&e.bateu&&e.pt<TIRO+BATE-.6){e.pt=TIRO+BATE-.6;somVai(BATE-.6)}if(e.pt>=PODER_FIM()&&(e.alvo||e.acabou)){e.forte=e.leu=1;e.cena=1;e.t=0;e.i=0;e.u=.4;return}else return}else if(e.t>3.1&&!e.leu){e.t=3.1;e.ler=(e.ler||0)+(e.dob?0:d/(tras?1.6:1));if((e.alvo||e.acabou)&&e.ler>2.4){e.dob=(e.dob||0)+d;if(e.dob>=.7)e.leu=1}}else if(e.acabou&&e.t>3)vaiPara(e.alvo>2&&e.res?3:5);else if(e.t>3.24&&e.alvo>1&&!e.foi)vaiPara(2);else if(e.t>=7.3){vaiPara(1);e.i=0;e.u=.4}}
else if(e.cena===1){const ha=e.i<e.liv.length-1;if(e.u<1.7||ha||e.jog)e.u+=d;else e.u=1.05+(e.u+d-1.05)%.6;if(ha&&e.u>=1.7)e.jog=1;if(e.u>=LV_T){e.u=0;e.jog=0;e.i++}if((e.alvo>1||e.acabou)&&!e.jog&&e.u>1)vaiPara(e.acabou&&(e.alvo<3||!e.res)?5:2)}
else if(e.cena===2){if(e.t>2.2&&e.alvo>2)vaiPara(3);else if(e.acabou&&e.t>1.6&&(e.alvo<3||!e.res))vaiPara(5)}
else if(e.cena===3){if(e.acabou&&!e.res)vaiPara(5);else if(e.acabou&&e.t>2.6){e.cena=4;e.fim=0}}
else if(e.cena===4){e.fim+=d/1.6;if(e.fim>2)vaiPara(5)}
else if(e.t>4.6)return fecha()}
function desenha(){const e=E;PELE=e.mal?.ok&&e.mal.sujo?MAL.suja:null;CHAM=PELE?1:0;SUPER=e.forte?1:0;MAGIA=e.sup?(e.mg=Math.min(1,(e.mg||0)+(e.pt>TIRO+BATE+.9?.028:0))):0;CARTALUZ=e.sup&&e.bolaOk&&!e.pt?1:0;const p=[e.X,COR_EL,ESC.matches],nome=e.liv[e.i]?'Lendo: '+e.liv[e.i]:'Procurando nos livros',q=CALMA.matches;let s;
if(e.fila&&!e.acabou){const k='fila'+q;if(!q||k!==e.chave)cenaProblema(e.X,'fila',q?POSE.fila:e.tf,COR_EL,ESC.matches);e.chave=k;if(e.l.textContent!==e.fila)e.l.textContent=e.fila;return}

if(e.mal){const s=e.mal.quem.estado(e.mal);e.l.classList.toggle('tilt',!e.mal.ok&&s==='tilt');e.l.classList.toggle('brava',!e.mal.ok&&s==='brava')}if(e.mal&&!e.mal.ok){if(e.mal.calmo&&e.mal.quem===MAL&&e.chave==='mal')return;e.chave=e.mal.calmo?'mal':'';const s=e.mal.quem.desenha(e.mal,...p,e);if(e.l.textContent!==s)e.l.textContent=s;return}
if(q){const k=e.cena+'|'+e.i+'|'+nome;if(k===e.chave)return;e.chave=k}
if(e.cena===0&&e.sup&&(q||e.pt&&!e.forte))s=cenaPoder(e.X,q?PODER_FIM():e.pt,COR_EL,ESC.matches);else if(e.cena===0)s=q||e.ler&&!e.leu?cenaCarta(e.X,q?2.6:e.ler,q?0:Math.min(1,(e.dob||0)/.7),COR_EL,ESC.matches):cena2(e.X,e.t,COR_EL,ESC.matches);else if(e.cena===1)s=umLivro(e.X,q?1:performance.now()/1000,e.i,q?1:e.u,!e.jog,nome,COR_EL,ESC.matches);else if(e.cena===2)s=cenaEscreve(e.X,q?5:e.t,COR_EL,ESC.matches);else if(e.cena<5)s=cenaRevisor(e.X,q?4.4:e.t,q&&e.cena===4?1:e.fim,e.res,COR_EL,ESC.matches);else s=cenaEntrega(e.X,q?3:e.t/1.4,e.res,COR_EL,ESC.matches);if(e.l.textContent!==s)e.l.textContent=s;e.l.classList.toggle('fala',s.startsWith('AGUENTO'));clima(e,q)}
function bate(){if(!E)return clearInterval(rel);if(!E.pal.isConnected){clearInterval(rel);E=null;return}const n=performance.now(),d=Math.min(.2,(n-E.ult)/1000);E.ult=n;livraTexto(E);if(document.hidden||!E.pal.offsetParent)return E.acabou&&fecha();anda(d);if(E&&(E.ve||CALMA.matches))desenha();PELE=null;CHAM=0}
// cena de problema dentro da conversa: toca por uns segundos e para; com 'sempre', segue enquanto estiver na tela
function toca(c,tipo,vivo,sempre){SUPER=CARTALUZ=MAGIA=0;clearInterval(c._rel);const X=c.getContext('2d'),f=t=>cenaProblema(X,tipo,t,COR_EL,ESC.matches);if(!vivo||CALMA.matches)return f(POSE[tipo]||1);let t=0,u=performance.now();f(0);c._rel=setInterval(()=>{const n=performance.now(),d=Math.min(.2,(n-u)/1000);u=n;if(!c.isConnected)return clearInterval(c._rel);if(document.hidden||!c.offsetParent)return;t+=d;if(t>9&&!sempre)return clearInterval(c._rel);f(t)},62)}
