// PACOTES DE USO: trocar o jeito da IA, criar um pacote e achar os da comunidade.
// Usa o que já existe na página: $, el, J, manda, aba, cresce, poeFerr e MODO.
// (() => {: função declarada só entre { } vaza para a página e já tomou o lugar da "mostra" das conversas
if (MODO !== 'guardador')
  (() => {
  const janela = $('pkd');
  const aviso = (texto) => ($('pkv').textContent = texto || '');
  let atual = { em_uso: '', pacotes: [] };
  let mudando = ''; // id do pacote que está sendo mudado; '' quando é novo
  let ferramentas = []; // todas as que o programa conhece, com o que já tem e o tamanho
  let procurando = 'procurar'; // ou 'procurar-ferramentas'

  const botao = (nome, faz, classe = 'x') => {
    const b = el('button', classe, nome);
    b.type = 'button';
    b.onclick = faz;
    return b;
  };

  async function pede(dados) {
    try {
      const r = await manda('/pacotes', dados);
      aviso(r.aviso);
      if (r.pacotes) mostra(r);
      return r;
    } catch {
      aviso('Não consegui. Tente de novo.');
      return { ok: false };
    }
  }

  function mostraPedidos(pacote) {
    // O Anacoreta sozinho não guarda textos: esses pedidos não fariam sentido
    const servem = pacote.pedidos.filter((p) => MODO === 'junto' || !/meus textos/.test(p.texto));
    const linhas = servem.map(({ nome, texto }) =>
      botao(
        nome,
        () => {
          aba('q');
          poeFerr('');
          const campo = $('pq');
          campo.value = texto;
          cresce();
          campo.focus();
          campo.setSelectionRange(texto.length, texto.length);
        },
        'vai',
      ),
    );
    $('frp').replaceChildren(...linhas);
    $('frp').previousElementSibling.hidden = $('frp').hidden = !linhas.length;
  }

  function mostraIndicadas(pacote) {
    const area = $('pki');
    area.hidden = true; // só aparece quando souber o que falta
    if (!pacote.ferramentas.length) return;
    J('/adicionar')
      .then(({ itens }) => {
        if (atual.em_uso !== pacote.id) return; // ela já trocou de pacote
        const faltam = itens.filter(
          (x) => pacote.ferramentas.includes(x.id) && x.estado !== 'tem',
        );
        area.hidden = !faltam.length;
        const nomes = faltam.map((x) => x.nome).join(', ');
        area.replaceChildren(
          el('span', '', `Este pacote funciona melhor com: ${nomes}. `),
          botao('Ver', () => $('adt').scrollIntoView()),
          ' ',
          botao(`Baixar (${tamanho(faltam.reduce((n, x) => n + x.tam, 0))})`, () => baixa(faltam)),
        );
      })
      .catch(() => (area.hidden = true));
  }

  async function baixa(faltam) {
    const area = $('pki');
    try {
      const r = await manda('/adicionar', { acao: 'por-todas', ids: faltam.map((x) => x.id) });
      area.textContent = r.aviso;
      if (r.itens) verAdd(r); // a lista de baixo mostra quanto falta
      $('adt').scrollIntoView();
    } catch {
      area.textContent = 'Não consegui baixar. Tente de novo.';
    }
  }

  function mostra(dados) {
    atual = dados;
    const usado = dados.pacotes.find((p) => p.em_uso);
    $('pkl').replaceChildren(
      ...dados.pacotes.map((p) => {
        const b = botao('', () => !p.em_uso && pede({ acao: 'usar', id: p.id }), 'pk');
        b.setAttribute('aria-pressed', p.em_uso);
        b.append(el('b', '', p.nome), el('span', '', p.descricao));
        if (p.pronto) return b;
        const caixa = el('div', 'pkc');
        const rodape = el('div', 'pkr');
        if (p.autor) rodape.append(el('small', '', 'De ' + p.autor));
        rodape.append(
          botao('Mudar', () => abreEditor(p)),
          botao('Tirar', () => confirma(p)),
        );
        caixa.append(b, rodape);
        return caixa;
      }),
    );
    mostraPedidos(usado);
    mostraIndicadas(usado);
    mostraEstudar(!!usado.aba_estudar);
    const fora = dados.em_uso === 'dia-a-dia';
    $('pkm').hidden = fora;
    $('pkm').textContent = 'Modo ' + usado.nome;
    $('pkm').setAttribute('aria-label', `Pacote em uso: ${usado.nome}. Trocar`);
  }

  // ---------- a janela, com três partes: escrever, procurar e ler antes de colocar ----------

  function abre(parte, titulo) {
    for (const id of ['pke', 'pkp', 'pkx']) $(id).hidden = id !== parte;
    $('pkt2').textContent = titulo;
    aviso('');
    if (!janela.open) janela.showModal();
  }

  function confirma(pacote) {
    abre('pkx', `Tirar “${pacote.nome}”?`);
    $('pkx').replaceChildren(
      el('p', '', 'O pacote sai do programa. As suas conversas e textos ficam.'),
      botao('Copiar antes de tirar', () => copia(pacote)),
      botao(
        'Tirar',
        async () => (await pede({ acao: 'tirar', id: pacote.id })).ok && janela.close(),
        'b',
      ),
    );
  }

  function abreEditor(pacote) {
    mudando = pacote ? pacote.id : '';
    $('pkn').value = pacote?.nome || '';
    $('pkds').value = pacote?.descricao || '';
    $('pkj').value = pacote?.jeito || '';
    $('pkes').checked = !!pacote?.estudo;
    $('pkae').checked = !!pacote?.aba_estudar;
    listaFerramentas(pacote?.ferramentas || []);
    $('pkq').value = (pacote?.pedidos || []).map((p) => `${p.nome}: ${p.texto.trim()}`).join('\n');
    abre('pke', pacote ? 'Mudar pacote' : 'Criar o meu pacote');
    $('pkn').focus();
  }

  // ---------- escolher as ferramentas do pacote ----------

  const marcadas = () => [...$('pkfl').querySelectorAll('input:checked')].map((c) => c.value);

  function somaFerramentas() {
    const faltam = ferramentas.filter((x) => marcadas().includes(x.id) && x.estado !== 'tem');
    const total = faltam.reduce((n, x) => n + x.tam, 0);
    $('pkft').textContent = faltam.length
      ? `Falta baixar ${tamanho(total)}. Depois de guardar, aparece o botão para baixar.`
      : '';
  }

  async function listaFerramentas(escolhidas) {
    const diz = (x) =>
      x.estado === 'tem' ? 'Você já tem' : x.estado === 'baixando' ? 'Baixando' : `Falta, ${tamanho(x.tam)}`;
    ferramentas = escolhidas.map((id) => ({ id, nome: id, estado: 'tem', tam: 0 })); // se a lista falhar, nada se perde
    const desenha = () =>
      $('pkfl').replaceChildren(
        ...ferramentas.map((x) => {
          const linha = el('label', 'pkch');
          const caixa = el('input');
          const nome = el('span', '', x.nome);
          caixa.type = 'checkbox';
          caixa.value = x.id;
          caixa.checked = escolhidas.includes(x.id);
          caixa.onchange = somaFerramentas;
          nome.append(el('small', '', diz(x)));
          linha.append(caixa, nome);
          linha.title = x.diz || '';
          return linha;
        }),
      );
    desenha();
    $('pkft').textContent = '';
    const abrindo = mudando;
    try {
      const { itens } = await J('/adicionar');
      if (abrindo !== mudando) return; // ela já abriu outro pacote
      escolhidas = marcadas(); // ela pode ter desmarcado enquanto a lista vinha
      ferramentas = itens.filter((x) => x.id !== 'eremita' || escolhidas.includes(x.id));
      desenha();
      somaFerramentas();
    } catch {
      $('pkft').textContent = 'Não consegui ver as ferramentas. Feche e abra esta janela.';
    }
  }

  // cada linha é um pedido pronto: "Nome: o texto que vai para o campo"
  function lePedidos() {
    return $('pkq')
      .value.split('\n')
      .map((linha) => linha.trim())
      .filter(Boolean)
      .map((linha) => {
        const corte = linha.indexOf(':');
        const temNome = corte > 0 && corte < 60 && corte < linha.length - 1;
        return temNome
          ? { nome: linha.slice(0, corte).trim(), texto: linha.slice(corte + 1).trim() }
          : { nome: linha.slice(0, 50), texto: linha };
      });
  }

  function leEditor() {
    const antigo = atual.pacotes.find((p) => p.id === mudando);
    return {
      nome: $('pkn').value,
      descricao: $('pkds').value || $('pkn').value,
      autor: antigo?.autor || '',
      jeito: $('pkj').value,
      pedidos: lePedidos(),
      ferramentas: marcadas(),
      estudo: $('pkes').checked,
      aba_estudar: $('pkae').checked,
    };
  }

  $('pke').onsubmit = async (e) => {
    e.preventDefault();
    const r = await pede({ acao: 'guardar', id: mudando, pacote: leEditor() });
    if (r.ok && (await pede({ acao: 'usar', id: r.id })).ok) janela.close();
  };

  async function copia({ nome, descricao, autor, jeito, pedidos, ferramentas, estudo, aba_estudar }) {
    const pacote = { nome, descricao, autor, jeito, pedidos, ferramentas, estudo };
    if (aba_estudar) pacote.aba_estudar = true; // a versão 1.1 recusa o campo: só vai quando precisa
    const texto = JSON.stringify(pacote, null, 2);
    try {
      await navigator.clipboard.writeText(texto);
      aviso('Copiado. Cole num arquivo chamado pacote.json.');
    } catch {
      aviso('Não consegui copiar.');
    }
  }
  $('pkcp').onclick = () => copia(leEditor());

  const TEXTOS = {
    procurar: {
      titulo: 'Pacotes da comunidade',
      diz: 'São feitos por outras pessoas, no GitHub. Eles só têm texto: não rodam programa no seu PC. O autor deste programa não conferiu cada um.',
      vazio: 'Ainda não há pacotes assim. Que tal criar o primeiro?',
    },
    'procurar-ferramentas': {
      titulo: 'Ferramentas da comunidade',
      diz: 'Cuidado: ferramenta é um programa e pode fazer mal ao PC. Ninguém aqui conferiu. O Elefante Y só mostra a página: ele não baixa nem roda nenhuma.',
      vazio: 'Ainda não há ferramentas assim.',
    },
  };

  function abreComunidade(qual) {
    procurando = qual;
    $('pka').replaceChildren();
    $('pkb').value = '';
    $('pkpa').textContent = TEXTOS[qual].diz;
    abre('pkp', TEXTOS[qual].titulo);
    $('pkp').requestSubmit();
  }

  function paginaDe(achado) {
    const a = el('a', 'x', 'Ver a página');
    a.href = achado.pagina;
    a.target = '_blank';
    a.rel = 'noopener noreferrer';
    a.setAttribute('aria-label', `Ver a página de ${achado.repo} no GitHub`);
    return a;
  }

  function detalheDe(x) {
    const estrelas = x.estrelas === 1 ? '1 estrela' : `${x.estrelas} estrelas`;
    const partes = [estrelas, `mudou em ${x.mudou.split('-').reverse().join('/')}`];
    if (x.pagina) partes.unshift(`De ${x.autor}`, x.licenca ? `licença ${x.licenca}` : 'sem licença');
    return partes.join(' · ');
  }

  $('pkp').onsubmit = async (e) => {
    e.preventDefault();
    const qual = procurando;
    aviso('Procurando no GitHub…');
    $('pka').replaceChildren();
    const r = await pede({ acao: qual, palavras: $('pkb').value });
    if (!r.ok || qual !== procurando) return;
    aviso(r.achados.length ? '' : TEXTOS[qual].vazio);
    $('pka').replaceChildren(
      ...r.achados.map((x) => {
        const linha = el('div', 'adi');
        const texto = el('div');
        texto.append(el('b', '', x.repo), el('small', '', x.descricao), el('small', '', detalheDe(x)));
        if (x.porque) {
          // de programa dos outros só se diz o fato: "recomendado" pareceria conferido
          const frase = x.pagina ? x.porque[0].toUpperCase() + x.porque.slice(1) : `Recomendado: ${x.porque}`;
          texto.append(el('small', '', frase + '.'));
        }
        linha.append(
          texto,
          x.pagina ? paginaDe(x) : botao('Ler', () => leAntes(x.repo)),
        );
        return linha;
      }),
    );
  };

  async function leAntes(repo) {
    aviso('Abrindo…');
    const r = await pede({ acao: 'ver', repo });
    if (!r.ok) return;
    const { pacote, versao } = r.visto;
    if (pacote.ferramentas.length) {
      ferramentas = await J('/adicionar').then((d) => d.itens, () => []); // só para mostrar os nomes
    }
    abre('pkx', pacote.nome);
    const jeito = el('pre', '', pacote.jeito || '(não muda o jeito de responder)');
    const pedidos = pacote.pedidos.map((p) => el('p', 's sob', `${p.nome}: ${p.texto}`));
    const nomes = pacote.ferramentas.map((id) => ferramentas.find((x) => x.id === id)?.nome || id);
    $('pkx').replaceChildren(
      el('p', '', pacote.descricao),
      el('p', 's sob', `De ${repo}. Feito por outra pessoa: leia antes de colocar.`),
      el('h3', '', 'O que ele diz para a IA'),
      jeito,
      ...(pacote.estudo ? [el('p', 's sob', 'Com a Internet ligada, procura em artigos e livros.')] : []),
      ...(pacote.aba_estudar ? [el('p', 's sob', 'Mostra a aba Estudar.')] : []),
      ...(nomes.length ? [el('p', 's sob', `Funciona melhor com: ${nomes.join(', ')}.`)] : []),
      el('h3', '', 'Pedidos prontos'),
      ...pedidos,
      botao(
        'Colocar e usar',
        async () => {
          const posto = await pede({ acao: 'por', repo, versao });
          if (posto.ok && (await pede({ acao: 'usar', id: posto.id })).ok) janela.close();
        },
        'b',
      ),
    );
  }

  $('pkf').onclick = () => janela.close();
  $('pkcr').onclick = () => abreEditor();
  $('pkco').onclick = () => abreComunidade('procurar');
  $('pkcf').onclick = () => abreComunidade('procurar-ferramentas');
  $('pkm').onclick = () => {
    aba('f');
    $('pks').scrollIntoView();
  };
  J('/pacotes')
    .then(mostra)
    .catch(() => ($('pks').hidden = true));
  })();
else {
  $('pks').hidden = $('pkcf').hidden = true;
}
