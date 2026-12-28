// ARRUMAÇÃO: menos coisa na tela ao mesmo tempo e nada por cima de nada. Três pessoas de fora julgaram as fotos.
(() => {
  // o que já existe em outro lugar não se repete em cima do campo: Ferramentas é aba, Guardar está em Opções
  $('irf').remove();
  document.querySelector('#rap [data-de="bg"]').remove();

  // resposta maior que a tela: ao terminar, volta para a pergunta, para ler do começo
  const altura = () => $('pr').clientHeight - ($('pf').offsetHeight || 110);
  function mostraOComeco(m) {
    const ultima = $('pr').lastElementChild;
    if (!ultima || CV.at(-1) !== m || ultima.offsetHeight < altura() - 76) return;
    gruda = false;
    $('pr').scrollTop = ultima.offsetTop - 72;
    ult = $('pr').scrollTop;
  }
  let vista = null; // só uma vez por resposta: depois quem rola é a pessoa
  const pe0 = pe;
  pe = (m, z) => {
    pe0(m, z);
    if (!m.fim || m === vista || enviando !== m) return;
    vista = m;
    requestAnimationFrame(() => requestAnimationFrame(() => mostraOComeco(m)));
  };

  // a aba aberta fica sempre à vista na janela estreita
  const aba0 = aba;
  aba = (a) => {
    aba0(a);
    document.querySelector('.barra nav [aria-selected=true]')?.scrollIntoView({ inline: 'center', block: 'nearest' });
  };

  // tamanho da letra: vale para o que se lê e o que se escreve
  const LETRAS = { normal: 1, grande: 1.2, enorme: 1.45 };
  const poeLetra = (qual) => {
    document.documentElement.style.setProperty('--letra', LETRAS[qual] || 1);
    document.querySelectorAll('#letra [data-l]').forEach((b) => b.setAttribute('aria-checked', b.dataset.l === qual));
    gr('ey-letra', qual);
    cresce();
  };
  document.querySelectorAll('#letra [data-l]').forEach((b) => (b.onclick = () => poeLetra(b.dataset.l)));
  poeLetra(lg('ey-letra', 'normal'));

  // um botão só para escolher arquivo: a janela do Windows aceita todos os tipos
  if ($('pdf').offsetParent !== undefined && !$('pdf').hidden) {
    $('fi').closest('label').hidden = true;
    $('pdf').textContent = 'Escolher arquivo';
    $('pdf').title = 'PDF, Word, planilha, slides, texto ou áudio';
  }

  // o cursor já começa no campo, e volta para ele depois de cada resposta
  const noCampo = () => {
    const livre = !document.activeElement || document.activeElement === document.body;
    if (livre && !$('qa').hidden && !document.querySelector('dialog[open]')) $('pq').focus({ preventScroll: true });
  };
  noCampo();

  // não soube e a internet está desligada: um botão liga e pergunta de novo
  const NAO_SOUBE = /não (encontrei|achei|tenho (acesso|essa|informa)|sei (dizer|quem|qual|informar))|precisaria de .{0,40}(site|livro)|em tempo real/i;
  const pe1 = pe;
  pe = (m, z) => {
    pe1(m, z);
    if (m.fim) noCampo();
    const podeLigar = NETOK && !on($('bn')) && CV.at(-1) === m && m.q && !m.anexos;
    if (!m.fim || !podeLigar || m.r.length > 900 || !NAO_SOUBE.test(m.r) || z.querySelector('.na-net')) return;
    const b = el('button', 'b na-net', 'Procurar na internet');
    b.type = 'button';
    b.title = 'Liga a internet e pergunta de novo. A sua pergunta vai para os buscadores.';
    b.onclick = () => {
      b.remove();
      $('bn').click();
      manda1(m.q);
    };
    z.prepend(b);
  };

  // pacotes de estudo: aulas curtas de matemática, uma ideia por vez, com desenho para mexer
  const janela = el('dialog', 'janela aula');
  janela.setAttribute('aria-label', 'Aula de matemática');
  document.body.append(janela);
  $('dozero').querySelector('.respostas').append(
    ...aulasDeMatematica().map((a) => {
      const b = el('button', 'op1', a.nome);
      b.type = 'button';
      b.title = a.frase;
      b.onclick = () => {
        const lugar = el('div');
        janela.replaceChildren(lugar);
        janela.showModal();
        aulaDeMatematica(lugar, a.id, () => janela.close());
      };
      return b;
    }),
  );
  const mostra0 = mostraEstudar;
  mostraEstudar = (ligado) => {
    mostra0(ligado);
    $('dozero').hidden = !ligado;
  };
  $('dozero').hidden = $('abe').hidden;
})();
