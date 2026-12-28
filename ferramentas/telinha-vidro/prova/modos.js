// TRES DOWNLOADS, uma tela so. MODO e NOME sao lidos no comeco da pagina (montar.py): vem no <html>, se o servidor puser, ou de /info
$('nome').textContent=NOME;document.querySelectorAll('main nav [data-a]').forEach(b=>b.hidden=!TEM.includes(b.dataset.a));
if(MODO==='eremita'){for(const e of[$('bt'),$('bg').closest('.gr'),$('bg').closest('.gr').previousElementSibling])e.hidden=true}
if(MODO==='guardador'){$('cs').hidden=$('nv2').hidden=true;$('apb').hidden=false;const d=el('div');d.id='app';d.popover='auto';d.setAttribute('aria-label','Aparência');d.append(el('h3','','Aparência'),$('ap'),$('vd').closest('.gr'));document.body.append(d)}
