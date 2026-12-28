// Bichinhos de pixel, desenhados aqui. Cada letra e um ponto: 1 contorno, 2 corpo, 3 claro, 4 sombra, 5 papel; ponto e vazio
const BICHO={
elefante:{nome:'Elefantinho',diz:'É o nome do programa. Leva a carta na tromba.',boca:[23,10],corpo:`
.............11111......
....1111111.1222221.....
...122222221222222221...
..12222221111222222221..
..12222214444122722221..
.112222214444122722221..
.1.1222214444122222221..
...12222144441222222221.
...12222214412222221221.
...12222221122222221.121
...122222222222211...121
...1222222222221......1.`,pes:[`
...1222122212221
...1331.1331.133
...1111.1111.111`,`
...1222112212221
....1331133113.1
....1111111111..`]},
coruja:{nome:'Coruja',diz:'Vive na biblioteca. Leva a carta no bico.',boca:[15,9],corpo:`
..1..........1..
..121......121..
..122111111221..
.12333322333321.
.13377333377331.
.13377333377331.
.12333344333321.
.11222144122211.
1441222112221441
1441233333321441
1441232323321441
.11123333332111.
...1222222221...`,pes:[`
...1111111111...
....141..141....
...1111..1111...`,`
...1111111111...
.....1411141....
....11111111....`]},
robo:{nome:'Robozinho',diz:'Leva a carta na mão. Combina com IA.',boca:[17,11],corpo:`
.......11.......
.......41.......
...1111111111...
..122222222221..
..123333333321..
..123773377321..
..123773377321..
..123333333321..
..122222222221..
...1111111111...
.1111222222111..
.1411224422141..
.1411224422141..
.111122222211...`,pes:[`
...1111111111...
..141414141414..
..111111111111..`,`
...1111111111...
..114141414141..
..111111111111..`]}};
const linhas=t=>t.split('\n').slice(1),COR=esc=>esc?{1:'#fff',2:'#8e8e94',3:'#e6e6ea',4:'#5a5a60',5:'#fff',6:'#2b2b2e',7:'#0b0b0c',8:'#0b0b0c',l:'#ffffff40'}:{1:'#0b0b0c',2:'#a9a9af',3:'#f4f4f6',4:'#77777d',5:'#fff',6:'#d4d4d8',7:'#0b0b0c',8:'#0b0b0c',l:'#00000038'};
function ponto(X,C,t,x,y){linhas(t).forEach((l,j)=>[...l].forEach((c,i)=>{if(c!=='.'){X.fillStyle=C[c];X.fillRect(x+i,y+j,1,1)}}))}
function bicho(X,C,q,x,y,p=0,sobe=0){const b=BICHO[q],h=linhas(b.corpo).length;if(sobe)ponto(X,C,b.pes[p],x,y-4);ponto(X,C,b.pes[p],x,y-3);ponto(X,C,b.corpo,x,y-3-h-sobe);return[x+b.boca[0],y-3-h-sobe+b.boca[1]]}
const CARTA=`
88888888888
85855555858
85585558558
85558585558
85555855558
85555555558
88888888888`,FOLHA=`
88888888888888
85555555555558
85444444445558
85555555555558
85444444444458
85555555555558
85444444555558
85555555555558
88888888888888`,DOBRA=`
88888888888888
85555555555558
85444444444458
85555555555558
88888888888888`,LIVRO=[`
.8888...8888.
8555588855558
8544458544458
8555558555558
8544458544458
8555558555558
8888888888888`,`
.....88.8888.
.888858855558
8555558544458
8544458555558
8555558544458
8555558555558
8888888888888`];
function estante(X,C,x,y,falta){const r=(c,a,b,w,h)=>{X.fillStyle=C[c];X.fillRect(x+a,y+b,w,h)};r(1,0,0,38,42);r(6,1,1,36,40);for(let k=0;k<3;k++){r(1,1,13+k*13,36,1);let a=2;for(let i=0;a<33;i++){const w=2+(i*7+k*3)%3,h=8+(i*5+k*2)%4;if(!(falta&&k===1&&i===3)){r(1,a,13+k*13-h,w+1,h);r([2,3,4][(i+k)%3],a+1,14+k*13-h,w-1,h-1)}a+=w+1}}}
// cena curta: a pergunta vira carta, ele pega, corre ate a biblioteca e le. t em decimos de segundo; devolve a legenda
const FIM=112;function cena(X,q,t,esc){const C=COR(esc),Y=48,L=165;X.clearRect(0,0,L,50);X.fillStyle=C.l;X.fillRect(0,Y,L,1);const longe=t>=62;estante(X,C,124,Y-42,longe);
if(t<22){bicho(X,C,q,30,Y,0,0);const y=t<8?2+t:10;if(t<8)ponto(X,C,FOLHA,10,y);else if(t<13)ponto(X,C,DOBRA,10,14);else{const k=Math.min(1,(t-13)/7),b=BICHO[q],bx=30+b.boca[0]-3,by=Y-3-linhas(b.corpo).length+b.boca[1]-3;ponto(X,C,CARTA,Math.round(11+(bx-11)*k),Math.round(14+(by-14)*k-Math.sin(k*3.14)*12))}return'A sua pergunta virou carta'}
if(t<62){const x=30+Math.round((t-22)*1.45),p=t%4<2?0:1,[a,b]=bicho(X,C,q,x,Y,p,p);ponto(X,C,CARTA,a-3,b-3);X.fillStyle=C.l;for(let i=0;i<3;i++)X.fillRect(x-6-i*5-(t%3),Y-4-i*4,4,1);return'Correndo para a biblioteca'}
bicho(X,C,q,86,Y,0,t%16<8?0:1);ponto(X,C,LIVRO[t%10<8?0:1],86+BICHO[q].boca[0]-1,Y-7);if(t%30>8){X.fillStyle=C[1];for(let i=0;i<Math.min(3,(t%30-8)/6|0);i++)X.fillRect(94+i*4,Y-25,2,2)}return'Lendo os livros'}
