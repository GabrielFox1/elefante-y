// OFICIAL E NÃO OFICIAL: o selo em cada ferramenta e a janela que lê a de outra pessoa antes de abrir a página.
// Não muda pacotes.js nem ferramentas.js: põe o selo depois que a lista é desenhada e segura o clique no link.
if (MODO !== 'guardador')
  (() => {
    const selo = (oficial) => {
      const s = el('span', 'selo ' + (oficial ? 'sim' : 'fora'), oficial ? 'Oficial' : 'Não oficial');
      s.title = oficial ? 'Do nosso catálogo, conferida por nós' : 'De outra pessoa, não conferida por nós';
      return s;
    };

    // #adl é o nosso catálogo. Em #pka, só a ferramenta tem link; pacote tem o botão Ler e é só texto
    const marca = () => {
      for (const b of document.querySelectorAll('#adl .adi b')) if (!b.querySelector('.selo')) b.append(selo(true));
      for (const linha of document.querySelectorAll('#pka .adi')) {
        const b = linha.querySelector('b');
        if (linha.querySelector('a[href^="https://github.com/"]') && !b.querySelector('.selo')) b.append(selo(false));
      }
    };
    const vigia = new MutationObserver(marca);
    for (const id of ['adl', 'pka']) vigia.observe($(id), { childList: true, subtree: true });
    marca();

    const janela = el('dialog', 'janela');
    janela.id = 'nof';
    janela.setAttribute('aria-labelledby', 'noft');
    document.body.append(janela);
    let vez = 0; // a pessoa pode fechar e abrir outra antes de a primeira chegar

    const botao = (nome, faz, classe = 'x') => {
      const b = el('button', classe, nome);
      b.type = 'button';
      b.onclick = faz;
      return b;
    };
    const dia = (d) => d.split('-').reverse().join('/');

    function moldura(repo, ...partes) {
      const titulo = el('h2', '', repo.split('/')[1]);
      titulo.id = 'noft';
      titulo.append(selo(false));
      const topo = el('div', 'tl');
      topo.append(titulo, botao('Fechar', () => janela.close()));
      const barra = el('div', 'tv');
      barra.append(topo);
      const corpo = el('div', 'rola sis');
      corpo.append(
        el('p', 'nofa', 'Esta ferramenta é de outra pessoa. Nós não conferimos. É um programa, e programa pode fazer mal ao PC.'),
        ...partes,
      );
      janela.replaceChildren(barra, corpo);
    }

    function fatos(v) {
      const lista = el('dl');
      const poe = (nome, valor) => lista.append(el('dt', '', nome), el('dd', '', valor));
      poe('De quem é', v.dono);
      poe('Licença', v.licenca || 'Não diz. Sem licença, não há permissão clara de uso');
      poe('Mudou em', (v.mudou ? dia(v.mudou) : 'Não sei') + (v.parada ? ' · o dono parou de cuidar' : ''));
      poe('Criada em', v.criada ? dia(v.criada) : 'Não sei');
      poe('Baixaram', v.baixados === null ? 'Não sei: o GitHub não informa' : v.baixados.toLocaleString('pt-BR') + ' vezes');
      poe('Estrelas', v.estrelas.toLocaleString('pt-BR') + ' (gostaram, não conferiram)');
      return lista;
    }

    function achado(a) {
      const linha = el('li', a.forte ? 'forte' : '');
      linha.append(el('span', '', (a.forte ? 'Cuidado: ' : '') + (a.forte ? a.frase[0].toLowerCase() + a.frase.slice(1) : a.frase)));
      const onde = el('details');
      onde.append(el('summary', '', a.vezes === 1 ? 'Ver onde' : `Ver onde (${a.vezes} lugares)`));
      onde.append(...a.onde.map((o) => el('code', '', `${o.arquivo}, linha ${o.linha}: ${o.texto}`)));
      linha.append(onde);
      return linha;
    }

    function perguntas(v) {
      const aviso = el('p', 's');
      aviso.setAttribute('role', 'status');
      const copia = (texto) => async () => {
        try {
          await navigator.clipboard.writeText(texto);
          aviso.textContent = 'Copiado. Cole numa IA forte, como ChatGPT, Claude ou Gemini.';
        } catch {
          aviso.textContent = 'Não consegui copiar.';
        }
      };
      const botoes = el('div', 'pkb');
      botoes.append(
        botao('Copiar pergunta para uma IA', copia(v.pergunta), 'b'),
        botao('Copiar com o código junto', copia(v.pergunta_com_codigo)),
      );
      return [
        el('h3', '', 'Não sabe programar? Mande para uma IA ler antes'),
        el('p', 's', 'Ela lê o código e explica o que a ferramenta faz. A IA pode errar: na dúvida, não instale.'),
        botoes,
        aviso,
      ];
    }

    function mostra(v) {
      const lista = el('ul');
      lista.append(...v.achados.map(achado));
      if (v.quantos_fechados) {
        const n = v.quantos_fechados;
        const li = el('li', 'forte', n === 1 ? 'Cuidado: tem 1 arquivo fechado, que não dá para ler: ' : `Cuidado: tem ${n} arquivos fechados, que não dá para ler: `);
        li.append(v.fechados.join(', ') + (n > v.fechados.length ? '…' : ''));
        lista.append(li);
      }
      const abrir = el('a', 'x', 'Abrir a página no GitHub mesmo assim');
      abrir.href = v.pagina;
      abrir.target = '_blank';
      abrir.rel = 'noopener noreferrer';
      moldura(
        v.repo,
        fatos(v),
        el('h3', '', 'O que eu li antes, sem abrir nada'),
        el('p', '', v.conclusao),
        ...(lista.children.length ? [lista] : []),
        el('p', 's', `Li ${v.lidos} de ${v.textos} arquivos de texto, na versão ${v.versao.slice(0, 7)}.` + (v.estranhos ? ` Não sei ler outros ${v.estranhos}.` : '')),
        ...perguntas(v),
        abrir,
      );
    }

    async function abre(repo) {
      const minha = ++vez;
      const espera = el('p', '', 'Lendo os arquivos no GitHub, sem abrir nem guardar nada no seu PC…');
      espera.setAttribute('role', 'status');
      moldura(repo, espera);
      if (!janela.open) janela.showModal();
      const r = await manda('/nao-oficial', { repo }).catch(() => ({ aviso: 'Não consegui ler. Tente de novo.' }));
      if (minha !== vez || !janela.open) return;
      if (r.visto) return mostra(r.visto);
      moldura(
        repo,
        el('p', '', r.aviso || 'Não consegui ler.'),
        el('p', '', 'Sem a leitura, eu não sei dizer nada sobre ela. O melhor é não instalar agora.'),
        botao('Tentar de novo', () => abre(repo), 'b'),
      );
    }

    $('pka').addEventListener(
      'click',
      (e) => {
        const link = e.target.closest('a[href^="https://github.com/"]');
        if (!link) return;
        e.preventDefault();
        abre(new URL(link.href).pathname.slice(1).split('/').slice(0, 2).join('/'));
      },
      true,
    );
    // o botão do meio do mouse abriria a página sem passar pelo aviso
    $('pka').addEventListener('auxclick', (e) => e.target.closest('a') && e.preventDefault(), true);
  })();
