// Tres jeitos de mostrar leitura sem fim (rascunho para o dono escolher). Usa o boneco de elefantinho.js.
// Regra comum: cada jogada leva tudo o que chegou desde a anterior; desenha no maximo 5 voando; o numero e sempre o de verdade.
function roteiro(n,modo){const o=[];let t=0,f=0,pil=0,est=0,ciclo=0;const T=13,um=n<=6;while(f<n){const chegou=um?f+1:Math.min(n,Math.max(f+1,Math.round(n*Math.min(1,(t+1.3)/T)))),k=chegou-f,D=k===1&&um?2.6:1.25;o.push({q:'le',t,D,k,f,pil,est,c:ciclo++});t+=D;f=chegou;pil+=Math.min(modo==='senta'?3:5,k);if(modo==='senta'&&pil>=(um?5:6)){o.push({q:'senta',t,D:1.7,k:0,f,pil,est,c:ciclo});t+=1.7;pil=0}if(modo==='outra'&&(um?false:ciclo%4===0)&&f<n){o.push({q:'anda',t,D:1.5,k:0,f,pil,est,c:ciclo});t+=1.5;est++;pil=0}}if(modo==='senta'&&pil>1){o.push({q:'senta',t,D:1.7,k:0,f,pil,est,c:ciclo});t+=1.7;pil=0}o.push({q:'fim',t,D:2.5,k:0,f,pil,est,c:ciclo});return o}
const milhar=n=>n.toLocaleString('pt-BR'),numeroG=(n,x,y,c)=>{let a=x;for(const d of milhar(n)){if(d==='.'){caixa(a,y+8,2,2,c);a+=4}else{numero2(d,a,y,c);a+=8}}},largo=n=>[...milhar(n)].reduce((s,d)=>s+(d==='.'?4:8),-2);
const deitado=(x,y,c,w=22,h=6)=>{x=Math.round(x-w/2);y=Math.round(y);caixa(x,y-h,w,h,1);caixa(x+1,y-h+1,w-2,h-2,CAPA(c));caixa(x+w-5,y-h+2,3,h-4,7)};
// boneco lendo e jogando. s: passo do roteiro, u: segundos nele, dest(j): onde cai o livro j
function leJoga(t,s,u,dest,enc,guarda){const Y=99,C=CARA,joga1=s.q==='le',w=!joga1?1:s.D>2?u:1.15+u*1.16,ult=!joga1,joga=ult?0:ate(w,1.75,2.05),voa=ult?0:Math.max(0,Math.min(1,(w-1.95)/.6)),le=(ult||w>.4)&&!joga,lin=(t*1.1)%1,q=Math.min(5,s.k);
const cara=le?{...C.concentrado,ox:-1+lin*2,tr:[1.35,-.28]}:joga?{...C.feliz,oculos:1,tr:[.7-joga*1.5+ate(w,2.2,2.6)*1.5,-.2+joga*.26-ate(w,2.2,2.6)*.26]}:{...C.curioso,oculos:1,tr:[.35,-.14]};
elefante({x:158,y:Y,cara,am:Math.sin(t*3)*.012+.05+(ult?0:pulo(w,1.6,1.85)*.12)-joga*.06*(1-voa),inc:ult?0:-pulo(w,1.85,2.4)*.16,ol:Math.sin(t*2)*.06+(ult?0:pulo(w,1.85,2.5)*.5),rabo:.2+Math.sin(t*2.5)*.3+voa*.6,tl:Math.sin(t*2)*.12*(1-joga),pisca:t%3.3<.12});
for(let g=0;g<Math.min(3,guarda);g++)deitado(138+(g%2),Y-34-g*6,g+1,18);
if(!joga)livro(202,Y-13,le?((t%.95)/.4):0,CAPA(s.c));else if(!voa)girado(202-joga*22,Y-13-joga*46,8,10,-joga*1.6,CAPA(s.c));
if(voa>0&&voa<1)for(let j=0;j<q;j++){const v=Math.max(0,Math.min(1,voa*(1+.12*q)-j*.12));if(v<=0||v>=1)continue;const[a,b]=dest(j),p=1-v,z=1-(enc?v*.62:0);girado(p*p*180+2*p*v*(150+j*3)+v*v*a,p*p*(Y-59)+2*p*v*(-18+j*5)+v*v*b,10*z,(3+p*6)*z,-1.6-v*4.68,CAPA(s.c+j))}}
const acha=(R,t)=>{let i=R.length-1;while(i&&t<R[i].t)i--;return[R[i],Math.min(R[i].D,t-R[i].t)]},feitos=(s,u)=>s.f+(s.q==='le'&&u/s.D>.93?s.k:0);
// 1. estante "Ja li": o livro encolhe e entra; dez viram um volume; cem viram caixa
function opJaLi(X,t,R,g,cor,esc){EL_B.fill(0);const Y=99,[s,u]=acha(R,t),n=feitos(s,u);caixa(0,Y,EL_L,1,17);estante2(226,Y,1+s.c%6);const x=22,un=n%10,de=Math.floor(n/10)%10,ce=Math.floor(n/100);caixa(x,Y-50,62,50,1);caixa(x+1,Y-49,60,48,10);caixa(x+4,Y-45,54,42,19);caixa(x+4,Y-25,54,1,1);caixa(x+4,Y-24,54,2,10);
for(let i=0;i<un;i++){caixa(x+5+i*5,Y-15+i%3,5,12-i%3,1);caixa(x+6+i*5,Y-14+i%3,3,11-i%3,CAPA(i))}for(let i=0;i<de;i++){caixa(x+5+i*5,Y-43,5,18,1);caixa(x+6+i*5,Y-42,3,17,CAPA(i+1));caixa(x+6+i*5,Y-38,3,1,7);caixa(x+6+i*5,Y-30,3,1,7)}
if(ce){caixa(x+16,Y-66,30,16,1);caixa(x+17,Y-65,28,14,10);caixa(x+17,Y-61,28,1,11);caixa(x+27,Y-65,8,14,11);if(ce>9){caixa(x+20,Y-78,22,12,1);caixa(x+21,Y-77,20,10,10);caixa(x+28,Y-77,6,10,11)}}
numeroG(n,x+31-largo(n)/2|0,Y-(ce>9?92:ce?80:64),17);leJoga(t,s,u,j=>[x+8+(un+j)%10*5,Y-10],1,g(n));mostra2(X,cor,esc);return n}
// 2. outra estante: esvaziou, ele anda ate a proxima
function opOutra(X,t,R,g,cor,esc){EL_B.fill(0);const Y=99,[s,u]=acha(R,t),n=feitos(s,u),an=s.q==='anda',k=an?ate(u,.1,1.4):0,d=Math.round(k*270),dentro=s.est===0||an?s.c-(s.est?s.est*4:0):s.c-s.est*4,tira=Math.min(30,(R.length<9?s.c-0+1:Math.min(4,dentro+1)*7)+(an?9:0));caixa(0,Y,EL_L,1,17);for(let i=(d*2)%20;i<EL_L+20;i+=40)caixa(EL_L-i,Y+2,6,1,17);
if(226-d>-70)estante2(226-d,Y,an?30:tira);if(an)estante2(226+270-d,Y,0);
for(let i=0;i<Math.min(10,s.pil);i++){const[a,b]=lugar(i,Y);if(a-d>-12)deitado(a-d,b+3,i)}
numeroG(n,12,12,17);
if(an){const v=pulo(u,0,1.5)>.2?1:pulo(u,0,1.5)*5;elefante(corre(158,Y,t,v));for(let q=0;q<Math.min(3,g(n));q++)deitado(138+q%2,Y-36-q*6,q+1,18)}else leJoga(t,s,u,j=>lugar(Math.min(9,s.pil+j),Y),0,g(n));mostra2(X,cor,esc);return n}
// 3. senta na pilha: espreme tudo num volume so
function tomo(x,Y,n,am=0){if(!n)return 0;const h=Math.round((8+Math.min(5,Math.log10(n))*2)*(1-am)),w=34+am*8|0,a=x-(w>>1);caixa(a,Y-h,w,h,1);caixa(a+1,Y-h+1,w-2,h-2,13);caixa(a+4,Y-h+1,2,h-2,12);caixa(a+w-9,Y-h+2,8,Math.max(1,h-4),7);for(let j=2;j<h-3;j+=2)caixa(a+w-8,Y-h+1+j,7,1,9);return h}
function opSenta(X,t,R,g,cor,esc){EL_B.fill(0);const Y=99,[s,u]=acha(R,t),n=feitos(s,u),px=98,se=s.q==='senta',ant=[...R].filter(x=>x.q==='senta'&&x.t<s.t).at(-1),base=ant?ant.f:0,bate=se?ate(u,.62,.78):0;caixa(0,Y,EL_L,1,17);estante2(226,Y,1+s.c%6);
const h=tomo(px,Y,bate>.5?n:base,se?pulo(u,.66,1)*.35:0),np=Math.min(6,s.pil);if(bate<1)for(let i=0;i<np;i++)deitado(px+[0,2,-1,1,-2][i%5],Y-h-i*5*(1-bate),i,22,5);
const alto=h+(bate<1?np*5*(1-bate):0);numeroG(n,px-46-largo(n)/2|0,Y-14,17);
if(se){const ida=ate(u,.12,.66),volta=ate(u,1.05,1.55),x=158-54*ida+54*volta,y=Y-pulo(u,.12,.7)*14-(ida*(1-volta))*alto-pulo(u,1.05,1.55)*16;livro(202,Y-13,0,CAPA(s.c));elefante({x,y,cara:u<.62?{...CARA.surpreso,mini:0,oculos:1,tr:[.2,-.3]}:{...CARA.feliz,oculos:1},am:pulo(u,.64,.95)*.3+pulo(u,0,.14)*.16,ol:.4+pulo(u,.6,1)*.5,rabo:.8,tl:Math.sin(t*9)*.2,patas:[[4*ida*(1-volta),0],[4*ida*(1-volta),0],[7*ida*(1-volta),0],[7*ida*(1-volta),0]]});if(u>.66&&u<1.15){const k=(u-.66)/.49;for(const[a,b,r]of[[-24,-3,4],[-31,-6,3],[24,-3,4],[31,-7,3]]){oval(px+a*(1+k*.5),Y+b-k*5,r*(1-k*.8),r*(1-k*.8));pinta2(16,16,16,0)}}for(let q=0;q<Math.min(3,g(n));q++)deitado(x-20+q%2,y-34-q*6,q+1,18)}
else leJoga(t,s,u,j=>[px,Y-h-Math.min(6,np+j)*5-3],0,g(n));mostra2(X,cor,esc);return n}
