"""Junta HTML (corpo.html), CSS (visual.css) e JS (original.html + elefantinho + diretor + extra) e grava ../tela.html.
  py -3.14 -X utf8 montar.py
Para se um trecho que precisa mudar nao for achado, se faltar algum id ou se o JS estiver quebrado. Nao parte da oficial: ela e o resultado daqui."""

import re, shutil, subprocess, sys
from pathlib import Path

A = Path(__file__).parent
O = (A / 'original.html').read_text('utf-8')
css = (A / 'visual.css').read_text('utf-8')
corpo = (A / 'corpo.html').read_text('utf-8')
js = O[O.index('<script>') + 8 : O.rindex('</script>')]
I = lambda p: (
    f'<svg width="22" height="22" viewBox="0 0 22 22" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{p}</svg>'
)
for k, p in dict(
    I_GAVETA='<rect x="2.8" y="4" width="16.4" height="14" rx="3.4"/><path d="M8.4 4v14"/>',
    I_NOVA='<path d="M18.5 11.5v4a3 3 0 0 1-3 3h-9a3 3 0 0 1-3-3v-9a3 3 0 0 1 3-3h4"/><path d="m9 13 .5-2.6 7.2-7.2a1.5 1.5 0 0 1 2.1 2.1l-7.2 7.2z"/>',
    I_MAIS='<path d="M11 4.5v13M4.5 11h13"/>',
    I_CLIPE='<path d="m18 10.4-6.9 6.9a4.3 4.3 0 0 1-6.1-6.1l7-7a2.9 2.9 0 0 1 4.1 4.1l-7 7a1.4 1.4 0 0 1-2-2l6.4-6.4"/>',
    I_OPC='<path d="M3.5 7.5h8M16.5 7.5h2M3.5 14.5h2M10.5 14.5h8"/><circle cx="14" cy="7.5" r="2.3"/><circle cx="8" cy="14.5" r="2.3"/>',
    I_LUPA='<circle cx="9.7" cy="9.7" r="5.7"/><path d="m14 14 4.4 4.4"/>',
).items():
    corpo = corpo.replace(k, I(p))
css = css.replace('\nVIDRO\n', '\n' + (A / 'vidro.css').read_text('utf-8'))
css = css.replace('\nMODOS', '\n' + (A / 'modos.css').read_text('utf-8'))
css = css.replace(
    '\nNEON',
    '\n'
    + (A / 'neon.css').read_text('utf-8')
    + (A / 'turbo.css').read_text('utf-8')
    + (A / 'ferramentas.css').read_text('utf-8')
    + (A / 'cartas.css').read_text('utf-8')
    + (A / 'desenhos.css').read_text('utf-8')
    + (A / 'ias.css').read_text('utf-8')
    + (A / 'nao-oficiais.css').read_text('utf-8'),
)
css = css.replace(
    'SETA',
    "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 20 20' fill='none' stroke='%23000' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M10 16V4.5M5 9.2l5-5 5 5'/%3E%3C/svg%3E\")",
)
TROCAS = [  # (antes, depois)
    ("F=cs.getPropertyValue('--c').trim()", "F=S.halo||cs.getPropertyValue('--mapa').trim()"),
    ("X.fillStyle=F;X.fillRect(0,0,w,h);", "X.clearRect(0,0,w,h);S.fundo?.(w,h,p);"),
    (
        "z=Math.min(1.8,w/(b-a+150),h/(d-c+110));ox=-(a+b)/2*z;oy=-(c+d)/2*z}",
        "const cima=$('barra').offsetHeight+24,baixo=$('mi').offsetHeight+30;z=Math.min(1.8,w/(b-a+150),Math.max(120,h-cima-baixo)/(d-c+60));ox=-(a+b)/2*z;oy=-(c+d)/2*z+(cima-baixo)/2;EM().moldura?.()}",
    ),
    (
        "o=pr?1:f?.1:n.tipo==='galho'?(A.nomes?1:0):Math.max(0,Math.min(1,(z-lm)*4+.35*(z>lm)));",
        "o=pr?1:(f?.1:1)*(n.tipo==='galho'?(A.nomes?1:0):Math.max(0,Math.min(1,(z-lm)*4+.35*(z>lm))));",
    ),
    (
        "el('small','',f.url?new URL(f.url).hostname.replace(/^www\\./,''):'Seus textos'));",
        "linhaFonte(f));",
    ),
    (".replace(/\\.txt$/,'')),", ".replace(/\\.txt$/,'').replace(/ \\[sem revisão\\]$/,'')),"),
    (
        "f.url?'Abrir o site':'Abrir no texto'",
        "f.video?'Abrir neste minuto':f.url?'Abrir o site':'Abrir no texto'",
    ),
    (
        "d.itens.forEach(x=>{const c=document.createElement('div');c.className='r'",
        "if(!d.itens.length)semNada(q);d.itens.forEach(x=>{const c=document.createElement('div');c.className='r'",
    ),
    (
        "l.filter(Boolean).forEach(x=>trata(JSON.parse(x)))}",
        "l.filter(Boolean).forEach(x=>trata(JSON.parse(x)));if(m.fim){L.cancel().catch(()=>{});break}}",
    ),
]
TROCAS += [  # ferramentas
    (
        "$('nl2').value=lg('ey-nl',3)",
        "$('nl2').value=NLX||(lg('ey-nl',3)>12?5:lg('ey-nl',3))",
    ),  # Super Ultra vale so para esta vez: ao abrir de novo, volta ao normal
    (
        "$('nl2').onchange=()=>gr('ey-nl',+$('nl2').value);",
        "$('nl2').onchange=()=>{NLX=+$('nl2').value;gr('ey-nl',NLX)};",
    ),
    (
        ".replace(':latest',''));o.value=n;return o}));if(L.includes(v))",
        ".replace(':latest','')+(n.startsWith('nuvem/')?' (internet)':''));o.value=n;return o}));if(L.includes(v))",
    ),
    (
        "n&&n<5?'Modelo pequeno, que erra mais fácil: confira tudo.':",
        "v.startsWith('nuvem/')?'Esta IA é da internet: o que você manda sai do PC.':n&&n<5?'Modelo pequeno, que erra mais fácil: confira tudo.':",
    ),
    (
        "m.T.length+(m.T.length>1?' fatos achados':' fato achado')",
        "(m.fim?'Anotações da pesquisa: ':'Rascunho da pesquisa: ')+m.T.length+(m.T.length>1?' anotações':' anotação')",
    ),
    (
        "const d=el('details','fo us'),h=el('summary');h.append(el('b'",
        "const d=el('details','fo rasc'),h=el('summary');h.onclick=()=>RASC=!d.open;h.append(el('b'",
    ),
    (
        "d.open=!m.fim;$('ps').append(d)",
        "h.append(el('small','',m.fim?'O que ela anotou antes de escrever. A resposta está acima.':'Ainda não é a resposta. Ela vai ser escrita no fim.'));d.open=RASC;$('ps').append(d)",
    ),
    ("TAM=d.tam||{};NETOK=d.net}", "TAM=d.tam||{};NETOK=d.net;BOA=d.boa||''}"),
    ("v=S.value||lg('ey-ia2','');", "v=S.value||lg('ey-ia4','')||BOA;"),
    ("gr('ey-ia2',$('pi').value)", "gr('ey-ia4',$('pi').value)"),
    ("const trata=d=>{if(d.espera)", "const trata=d=>{if(d.opcoes)m.op=d.opcoes;if(d.respostas)m.respostas=d.respostas;if(d.desenho)m.desenho=d.desenho;if(d.criar)m.criar=d.criar;if(d.espera)"),
    (
        "{guardador:'pmg',eremita:'q'}[MODO]||'qpmg'",
        "{guardador:'pmgf',eremita:'qfe'}[MODO]||'qfepmg'",
    ),
    ("[['q','qa'],", "[['q','qa'],['f','fr'],['e','estudar'],"),
    ("1024/Math.max(b.width,b.height)", "2048/Math.max(b.width,b.height)"),
    ("JSON.stringify({pergunta:q,ia,", "JSON.stringify({pergunta:q,ferramenta:m.ferr||'',ia,"),
    (
        "if(d.pedaco){m.r+=d.pedaco;",
        "if(d.mapa)m.mapa=d.mapa;if(d.texto!=null){m.r=d.texto;citas(r,m);fundo()}if(d.pedaco){m.r+=d.pedaco;",
    ),
    (
        "nada:'Não precisou pesquisar'}",
        "nada:'Não precisou pesquisar',acorda:'Acordando a IA. Pode levar uns 30 segundos',pergunta:'Quero entender melhor antes',programa:'É sobre o programa: olhando o guia',leitura:'Lendo as letras da imagem',leu:'Letras lidas',olha:'Olhando a imagem com calma',calcula:'Calculadora',maluco:'Quase impossível. Tentando mesmo assim',wikioff:'Procurando na Wikipédia guardada',julga:'A outra IA vê se está completo',faltou:'Ela achou que falta',completa:'Completando',sabe:'Sem fonte: ela mesma escreve, com aviso',bastou:'Ela achou suficiente',mapaplano:'Dividindo o assunto em anotações',mapaindice:'Anotações do mapa',mapanota:'Escrevendo a anotação',mapaguarda:'Guardando no mapa',mapaliga:'Ligando as anotações'}",
    ),
]
for a, b in TROCAS:
    if js.count(a) != 1:
        sys.exit(f'PAREI: achei {js.count(a)} vezes: {a[:80]}')
    js = js.replace(a, b)
L = lambda n: (A / n).read_text('utf-8')
js = (
    js.rstrip()
    + '\n'
    + L('blocos.js')
    + L('poder.js')
    + '\n// elefantinho: desenho e cenas (prova/elefantinho.js e prova/diretor.js), isolados do resto\nconst EL=(()=>{\n'
    + L('elefantinho.js')
    + L('cenas-problemas.js')
    + L('maluco.js')
    + L('aperto.js')
    + L('diretor.js')
    + 'return{comeca,passo,termina,fecha,espera,toca,som,ver:()=>E}})();\n'
    + L('conversas.js')
    + L('extra.js')
    + L('problemas.js')
    + L('abas.js')
    + L('turbo.js')
    + L('neon.js')
    + L('modos.js')
    + L('estilos.js')
    + L('neuronios.js')
    + L('cartas-ferramentas.js')
    + L('ferramentas.js')
    + L('sem-ia.js')
    + L('anexos.js')
    + L('desenhos.js')
    + L('leitura-facil.js')
    + L('estudar.js')
    + L('pacotes.js')
    + L('nao-oficiais.js')
    + L('arquivos.js')
    + L('arrumacao.js')
    + L('acessivel.js')
    + L('configuracoes.js')
)
if shutil.which('node'):
    r = subprocess.run(['node', '--check', '-'], input=js.encode(), capture_output=True)
    if r.returncode:
        sys.exit('PAREI: erro no JS\n' + r.stderr.decode('utf-8', 'replace')[:600])
ids = lambda t: set(re.findall(r'\bid="([^"]+)"', t))
falta = ids(O[: O.index('<script>')]) - ids(corpo)
if falta:
    sys.exit('PAREI: faltam no corpo.html os id: ' + ', '.join(sorted(falta)))
ap = """var MODO="junto",NOME="Elefante Y",INFO0=null;{const H=document.documentElement,D=H.dataset;let m=D.modo,n=D.nome;if(!m)try{const x=new XMLHttpRequest;x.open("GET","/info",false);x.send();INFO0=JSON.parse(x.responseText);m=INFO0.modo;n=INFO0.nome}catch{}if(m==="guardador"||m==="eremita")MODO=m;if(m&&n)NOME=n;D.modo=MODO;document.title=NOME}try{document.documentElement.dataset.ap=JSON.parse(localStorage.getItem('ey-ap'))==='pagina'?'pagina':'mensagens';document.documentElement.dataset.vd=JSON.parse(localStorage.getItem('ey-vd'))===false?'0':'1'}catch{}"""
(A.parent / 'tela.html').write_text(
    f'<!doctype html><html lang="pt-BR" data-ap="mensagens" data-vd="1" data-modo="" data-nome=""><meta charset="utf-8"><meta name="viewport" content="width=device-width"><link rel="icon" href="/favicon.ico" sizes="16x16 24x24 32x32 48x48"><link rel="icon" type="image/png" sizes="256x256" href="/icone.png"><title>Elefante Y</title><script>/*ESCOLHAS*/{(A / "escolhas-cedo.js").read_text("utf-8")}</script><script id="cedo">{ap}</script><style>\n{css}</style><script>{(A / "tema-cedo.js").read_text("utf-8")}</script>\n{corpo}<script>{js}</script></html>\n',
    'utf-8',
    newline='\n',
)
print('ok', (A.parent / 'tela.html').stat().st_size)
