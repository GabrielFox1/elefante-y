// CRIAR ARQUIVO: a resposta vira PDF, Word, Excel... Quem monta e guarda é o servidor (arquivos.py).
// Usa o que já existe na página: el, manda, grava, CV, pe, poeFerr, FERRA e MODO.
if (MODO !== 'guardador')
  (() => {
  const TIPOS = {
    pdf: 'PDF', docx: 'Word', xlsx: 'Excel', txt: 'Texto', csv: 'CSV', html: 'Página', md: 'Markdown',
  };
  const botao = (nome, faz, titulo) => {
    const b = el('button', 'x', nome);
    b.type = 'button';
    if (titulo) b.setAttribute('aria-label', titulo);
    b.onclick = () => faz(b);
    return b;
  };
  const pede = (dados) =>
    manda('/arquivo', dados).catch(() => ({ ok: false, aviso: 'Não consegui. Tente de novo.' }));

  async function cria(m, formato, area, de = m) {
    area.criando = true;
    area.querySelectorAll('button').forEach((b) => (b.disabled = true));
    const estado = area.querySelector('.arqs');
    estado.textContent = `Criando ${TIPOS[formato]}…`;
    const fontes = de.F.filter((f) => de.usadas?.includes(f.n)).map(({ n, livro, url }) => ({ n, livro, url }));
    const r = await pede({ acao: 'criar', formato, texto: de.r, pedido: de.q, fontes });
    area.criando = false;
    if (r.ok) {
      m.arqs = [...(m.arqs || []), r.nome].slice(-8);
      grava();
    }
    desenha(m, area, r.ok ? 'Pronto. Está em Documentos, Elefante Y.' : r.aviso);
  }

  function desenha(m, area, texto = '') {
    const estado = el('span', 'arqs', texto);
    estado.setAttribute('role', 'status');
    const usa = (acao, nome) => async () => {
      const r = await pede({ acao, nome });
      estado.textContent = r.aviso || '';
    };
    const feitos = (m.arqs || []).map((nome) => {
      const linha = el('div', 'arqf');
      linha.append(
        el('b', '', nome),
        botao('Abrir', usa('abrir', nome), `Abrir ${nome}`),
        botao('Mostrar na pasta', usa('mostrar', nome), `Mostrar ${nome} na pasta`),
      );
      return linha;
    });
    const tipos = el('div', 'arqt');
    tipos.hidden = true;
    tipos.append(...Object.entries(TIPOS).map(([id, nome]) => botao(nome, () => cria(m, id, area))));
    const baixar = botao('Baixar como…', () => {
      tipos.hidden = !tipos.hidden;
      baixar.setAttribute('aria-expanded', !tipos.hidden);
      if (!tipos.hidden) tipos.firstChild.focus();
    });
    baixar.setAttribute('aria-expanded', 'false');
    area.replaceChildren(...feitos, ...(m.soarq ? [] : [baixar, tipos]), estado);
  }

  const peA = pe;
  pe = (m, z) => {
    const antiga = z.querySelector('.arq'); // redesenhar não pode apagar o "Criando…"
    peA(m, z);
    if (!m.fim || !m.r || m.op?.length || m.mapa) return;
    if (antiga?.criando) return void z.append(antiga);
    const area = el('div', 'arq');
    z.append(area);
    const pedido = m.criar;
    if (pedido) {
      delete m.criar; // uma vez só, mesmo que a tela seja desenhada de novo
      m.soarq = pedido.anterior; // "vou passar para Word" não é um texto para baixar
    }
    desenha(m, area);
    if (!pedido) return;
    const de = pedido.anterior ? CV.slice(0, CV.indexOf(m)).findLast((x) => x.fim && x.r && !x.soarq) : m;
    if (de) cria(m, pedido.formato, area, de);
    else desenha(m, area, 'Não achei a resposta anterior. Use “Baixar como…” embaixo dela.');
  };
  CV.forEach((m, i) => {
    const c = $('pr').children[i];
    if (c?.children[2]) pe(m, c.children[2]); // a conversa guardada já estava desenhada
  });

  // o cartão da ferramenta deixa escolher o tipo antes de escrever o assunto
  const poeF = poeFerr;
  poeFerr = (k) => {
    poeF(k);
    if (k !== 'arquivo') return;
    const tipo = el('select');
    tipo.setAttribute('aria-label', 'Tipo do arquivo');
    tipo.append(
      ...Object.entries(TIPOS).map(([id, nome]) => {
        const o = el('option', '', nome);
        o.value = id;
        return o;
      }),
    );
    tipo.onchange = () => (FERR = 'arquivo-' + tipo.value);
    tipo.onchange();
    $('fch').children[0].after(tipo);
  };
  })();
