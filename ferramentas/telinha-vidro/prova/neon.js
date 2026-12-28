// NEON ARCO-IRIS: data-nv no <html> diz o nivel (0 normal, 1 Ultra, 2 Super Ultra). As cores e o movimento estao em neon.css. Ao abrir a tela nao pisca: so depois que alguem mexe no controle
let nvAnt=0,ligou=-1e9,mexeu=false;$('nl2').addEventListener('input',()=>mexeu=true);function neon(){const c=$('nl2'),n=+c.value,v=n>12?2:n>9?1:0,H=document.documentElement;$('nlt').dataset.t=$('nlt').textContent;c.parentElement.style.setProperty('--q',(n-c.min)/(c.max-c.min));H.dataset.nv=v;
if(mexeu&&v===2&&nvAnt<2&&performance.now()-ligou>2500){ligou=performance.now();H.dataset.liga='1';turbo();setTimeout(()=>delete H.dataset.liga,1500)}else if(v<2)delete H.dataset.liga;nvAnt=v} // pisca so ao entrar, e nunca duas vezes em 2,5 s (vai e vem rapido nao vira pisca-pisca)
new MutationObserver(neon).observe($('nlt'),{childList:true});neon();
// MAIS OPCOES: ao abrir, o que apareceu fica a vista sem arrastar
{const M=document.querySelector('.mais'),R=M.closest('.rola');M.addEventListener('toggle',()=>{if(!M.open||!M.offsetParent)return;const d=M.getBoundingClientRect().top-R.getBoundingClientRect().top;R.scrollBy({top:d,behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'})})}
// EFEITO VIDRO: ligado por padrao, guardado no PC. O estilo esta em vidro.css
const vidro=v=>{document.documentElement.dataset.vd=v?'1':'0';gr('ey-vd',v);liga2($('vd'),v)};$('vd').onclick=()=>vidro(!on($('vd')));liga2($('vd'),document.documentElement.dataset.vd==='1');
