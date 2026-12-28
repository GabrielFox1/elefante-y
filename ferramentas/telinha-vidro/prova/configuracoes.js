// CONFIGURAÇÕES: Opções fica só com a pesquisa; cor, letra, IA e ajuda moram aqui, ao lado de Nova pasta.
(() => {
  const janela = el('dialog', 'janela');
  janela.id = 'cfg';
  janela.setAttribute('aria-labelledby', 'cfgt');
  const topo = el('div', 'tv');
  const linha = el('div', 'tl');
  const titulo = el('h2', '', 'Configurações');
  titulo.id = 'cfgt';
  const fechar = el('button', 'x', 'Fechar');
  fechar.type = 'button';
  fechar.onclick = () => janela.close();
  linha.append(titulo, fechar);
  topo.append(linha);
  const dentro = el('div', 'rola sis');
  const corpo = el('div', 'cfgc');
  const lista = el('nav', 'cfgl');
  lista.setAttribute('role', 'tablist');
  lista.setAttribute('aria-label', 'Partes');
  corpo.append(lista, dentro);
  janela.append(topo, corpo);
  janela.onclick = (e) => e.target === janela && janela.close();

  // uma escolha entre várias, com as setas do teclado
  const escolha = (nome, classe, itens, atual, usa) => {
    const grupo = el('div', classe);
    grupo.setAttribute('role', 'radiogroup');
    grupo.setAttribute('aria-label', nome);
    const marca = (v) =>
      [...grupo.children].forEach((b) => {
        b.setAttribute('aria-checked', b.dataset.v === v);
        b.tabIndex = b.dataset.v === v ? 0 : -1;
      });
    itens.forEach(([v, texto]) => {
      const b = el('button', '', classe === 'cores' ? '' : texto);
      if (classe === 'cores') b.title = texto;
      b.setAttribute('aria-label', texto);
      b.type = 'button';
      b.dataset.v = v;
      b.setAttribute('role', 'radio');
      b.onclick = () => {
        marca(v);
        usa(v);
      };
      grupo.append(b);
    });
    grupo.onkeydown = (e) => {
      const passo = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
      if (!passo) return;
      e.preventDefault();
      const L = [...grupo.children];
      const b = L.at((L.indexOf(document.activeElement) + passo) % L.length);
      b.click();
      b.focus();
    };
    marca(atual);
    return grupo;
  };

  const redesenha = () => typeof desenha === 'function' && !$('m').hidden && desenha();
  const TEMAS = [
    ['auto', 'Igual ao Windows'],
    ['claro', 'Claro'],
    ['escuro', 'Escuro'],
  ];
  const temas = escolha('Fundo', 'seg', TEMAS, TEMA, (v) => {
    pintaTema(v);
    gr('ey-tema', v);
    redesenha();
  });
  const CORES = [
    ['azul', 'Azul'],
    ['verde', 'Verde'],
    ['roxo', 'Roxo'],
    ['rosa', 'Rosa'],
    ['laranja', 'Laranja'],
    ['cinza', 'Cinza'],
  ];
  const cores = escolha('Cor', 'cores', CORES, document.documentElement.dataset.cor || 'azul', (v) => {
    if (v === 'azul') delete document.documentElement.dataset.cor;
    else document.documentElement.dataset.cor = v;
    gr('ey-cor', v);
    redesenha();
  });

  // o mesmo botão que fica embaixo do mapa: mudar num lugar muda no outro
  const mapas = escolha('Estilo do mapa', 'seg', Object.entries(ESTM).map(([k, s]) => [k, s.nome]), est, (v) => estilo(v));
  const mapa = [el('h3', '', 'Estilo do mapa'), mapas];
  const acertaMapa = () =>
    [...mapas.children].forEach((b) => {
      b.setAttribute('aria-checked', b.dataset.v === est);
      b.tabIndex = b.dataset.v === est ? 0 : -1;
    });

  // o que já existia muda de lugar inteiro, com os botões funcionando
  const mais = document.querySelector('.mais');
  const comTitulo = (id) => {
    const grupo = $(id).closest('.gr, .seg');
    const junto = [grupo.previousElementSibling, grupo];
    if (grupo.nextElementSibling?.classList.contains('sob')) junto.push(grupo.nextElementSibling);
    return junto;
  };
  const letra = comTitulo('letra');
  const diversao = comTitulo('man')[0];
  const jeito = [el('h3', '', 'Jeito da conversa'), $('ap')];
  const linhas = (...ids) => {
    const caixa = el('div', 'gr');
    caixa.append(...ids.filter($).map((id) => $(id).closest('.sw, .vai, label') || $(id)));
    return caixa;
  };
  const como = mais.querySelector('[onclick^=abreComo]');
  const deAjuda = el('div', 'gr');
  const guardar = $('bg').closest('.gr'); // some no Anacoreta, que não guarda textos
  const ias = linhas('pl', 'pl2', 'iab', 'nub');
  const vidro = el('div', 'gr vdg');
  vidro.append($('vd'));
  const musica = $('smp');
  const PARTES =
    MODO === 'guardador'
      ? [
          ['Aparência', [el('h3', '', 'Fundo'), temas, el('h3', '', 'Cor'), cores, ...letra, ...mapa, vidro]],
          ...(como ? [['Ajuda', [el('h3', '', 'Aprender a usar'), deAjuda]]] : []),
        ]
      : [
          ['Aparência', [el('h3', '', 'Fundo'), temas, el('h3', '', 'Cor'), cores, ...letra, ...(MODO === 'eremita' ? [] : mapa), ...jeito, vidro]],
          ['IA', [el('h3', '', 'Quem responde'), ias, ...(guardar.hidden ? [] : [el('h3', '', 'Depois de responder'), guardar])]],
          ['Animação e som', [el('h3', '', 'No Super Ultra'), linhas('man', 'sm'), musica]],
          ['Ajuda', [el('h3', '', 'Aprender a usar'), deAjuda]],
        ];
  if (como) deAjuda.append(como);
  const mostraParte = (qual) => {
    [...lista.children].forEach((b, i) => {
      b.setAttribute('aria-selected', i === qual);
      b.tabIndex = i === qual ? 0 : -1;
      dentro.children[i].hidden = i !== qual;
    });
    dentro.scrollTop = 0;
  };
  PARTES.forEach(([nome, coisas], i) => {
    const parte = el('div');
    parte.setAttribute('role', 'tabpanel');
    parte.setAttribute('aria-label', nome);
    parte.append(...coisas);
    dentro.append(parte);
    const b = el('button', '', nome);
    b.type = 'button';
    b.setAttribute('role', 'tab');
    b.onclick = () => mostraParte(i);
    lista.append(b);
  });
  lista.onkeydown = (e) => {
    const passo = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
    if (!passo) return;
    e.preventDefault();
    const L = [...lista.children];
    const b = L.at((L.indexOf(document.activeElement) + passo) % L.length);
    b.click();
    b.focus();
  };
  lista.hidden = PARTES.length < 2;
  if (lista.hidden) corpo.style.gridTemplateColumns = '1fr';
  mostraParte(0);
  mais.remove();
  diversao.remove();
  document.body.append(janela);

  const abre = (alvo) => {
    if ($('op').matches(':popover-open')) $('op').hidePopover();
    acertaMapa();
    if (!janela.open) janela.showModal();
    mostraParte(alvo ? [...dentro.children].findIndex((p) => p.contains(alvo)) : 0);
    if (!alvo) return;
    setTimeout(() => {
      alvo.scrollIntoView({ block: 'center' });
      alvo.focus();
    }, 60);
  };
  window.abreConfiguracoes = abre;

  const icone = (d) => {
    const caixa = el('span');
    caixa.innerHTML = `<svg viewBox="0 0 22 22" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
    return caixa.firstChild;
  };
  const botao = el('button', '');
  botao.id = 'cfb';
  botao.type = 'button';
  const CONTROLES = '<path d="M4 6.5h14M4 11h14M4 15.5h14"/><g fill="var(--f)"><circle cx="8" cy="6.5" r="2"/><circle cx="14" cy="11" r="2"/><circle cx="7" cy="15.5" r="2"/></g>';
  botao.append(icone(CONTROLES), 'Configurações');
  botao.onclick = () => abre();
  $('np').replaceChildren(icone('<path d="M3 7.5a2 2 0 0 1 2-2h3.5l2 2.2H17a2 2 0 0 1 2 2V15a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2zM11 10.4v4M9 12.4h4"/>'), 'Nova pasta');
  const pe = el('div', 'pecp');
  $('np').before(pe);
  pe.append($('np'));
  if (MODO !== 'guardador') {
    const ias = el('button', '');
    ias.id = 'iasb';
    ias.type = 'button';
    ias.append(icone('<rect x="6" y="6" width="10" height="10" rx="2"/><path d="M9 3v3M13 3v3M9 16v3M13 16v3M3 9h3M3 13h3M16 9h3M16 13h3"/>'), 'IAs para o seu PC');
    ias.onclick = () => $('iab').click();
    pe.append(ias);
  }
  pe.append(botao);
  if (MODO === 'guardador') {
    $('apb').removeAttribute('popovertarget');
    $('apb').setAttribute('aria-label', 'Configurações');
    $('apb').title = 'Configurações';
    $('apb').querySelector('span').textContent = 'Configurações';
    $('apb').onclick = () => abre();
    $('app')?.remove();
  }

  // "Escolher outra IA", no cartão de um problema, leva direto para a lista
  trocaIA = () => verIas().then(() => abre($('pl').hidden ? $('iab') : $('pi')));

  // imagem também é arquivo: um botão só. A foto continua indo para a IA que vê imagem
  $('ba').title = 'Foto, PDF, Word, planilha, slides, áudio e outros';
  $('ba').setAttribute('aria-label', 'Pôr arquivo ou foto');
})();
