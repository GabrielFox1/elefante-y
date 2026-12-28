// BLOCOS da resposta: paragrafo, titulo, tabela em markdown e codigo entre ```. Tudo entra como texto, nunca como HTML
function blocos(t){const L=t.split('\n'),B=[];let p=[];const solta=()=>{const x=p.join('\n').trim();if(x)B.push(['p',x]);p=[]},trac=x=>x!=null&&x.includes('|')&&/^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$/.test(x);
for(let i=0;i<L.length;i++){const x=L[i],c=/^\s*(```+|~~~+)/.exec(x);let h;if(c){solta();const k=[];for(i++;i<L.length&&!L[i].trim().startsWith(c[1]);i++)k.push(L[i]);B.push(['pre',k.join('\n')])}
else if(x.includes('|')&&trac(L[i+1])){solta();const k=[x];for(i++;i<L.length&&L[i].includes('|');i++)k.push(L[i]);i--;B.push(['tab',k.join('\n')])}
else if(h=/^#{1,4} +(.+)$/.exec(x)){solta();B.push(['h3',h[1].replace(/\*\*/g,'')])}else if(!x.trim())solta();else p.push(x)}solta();return B}
function celulas(x){return x.trim().replace(/^\|/,'').replace(/(?<!\\)\|$/,'').split(/(?<!\\)\|/).map(c=>c.trim().replace(/\\\|/g,'|'))} // function: a base desenha a conversa guardada antes de chegar aqui
function tabela(d,x,m){d.classList.add('tab');const L=x.split('\n').map(celulas),n=L[0].length,al=L[1].map(c=>/^:-+:$/.test(c)?'center':/-:$/.test(c)?'right':''),T=el('table'),b=el('tbody'),linha=(C,t)=>{const r=el('tr');for(let i=0;i<Math.max(n,C.length);i++){const c=el(t);if(t==='th')c.scope='col';if(al[i])c.style.textAlign=al[i];trechoCita(c,C[i]||'',m);r.append(c)}return r},h=el('thead');h.append(linha(L[0],'th'));b.append(...L.slice(2).map(C=>linha(C,'td')));T.append(h,b);d.append(T)}
// tabela ou codigo largo rola por dentro, tambem pelo teclado
function rolavel(d,k){requestAnimationFrame(()=>{if(d.scrollWidth>d.clientWidth+1){d.tabIndex=0;d.setAttribute('role','region');d.setAttribute('aria-label',k==='tab'?'Tabela':'Código')}})}
