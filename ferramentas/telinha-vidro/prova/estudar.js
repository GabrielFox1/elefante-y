// ABA ESTUDAR: matérias, teste, 10 perguntas por dia, trilha, aulas, cartões, mapa mental e Pomodoro.
// O gabarito fica no servidor (estudar.py): aqui só chega depois que a pessoa responde.
// Usa o que já existe na página: $, el, J, manda, aba, cresce, poeFerr, bonito, on, lg, gr e MODO.
var mostraEstudar = () => {}; // pacotes.js chama quando o pacote Estudante entra ou sai
var abrePlano = () => {}; // a conversa chama com o pedido: abrePlano('monte um plano para o ENEM')

// a função em volta impede que mapa, pinta e outras tomem o lugar das que têm o mesmo nome na página
if (MODO !== 'guardador')
  (() => {
  const area = $('esc');
  const NOMES = { novo: 'Ainda não vi', aprendendo: 'Aprendendo', quase: 'Quase lá', sabe: 'Já sei' };
  const LETRAS = 'ABCDE';
  let dados = { materias: [], tem_enem: false };
  // uma rodada de perguntas: { nome, total, feitas, certas, conta, so, fim }
  // conta: é o teste inicial; so: um tópico só; fim: o que fazer no final
  let rodada = null;
  let fazendo = null; // a tarefa do plano que está aberta: { dia, numero }
  let vez = 0; // muda a cada tela: uma resposta atrasada não desenha por cima

  const botao = (nome, faz, classe = 'x') => {
    const b = el('button', classe, nome);
    b.type = 'button';
    b.onclick = faz;
    return b;
  };
  const caixa = (classe, ...partes) => {
    const d = el('div', classe);
    d.append(...partes.filter(Boolean));
    return d;
  };
  // fórmula vira escrita de gente; o cifrão do real não é fórmula
  const rico = (texto) =>
    bonito(String(texto || '').replaceAll('R$', 'R\u0001').replace(/\\div\b/g, '÷'))
      .replaceAll('R\u0001', 'R$')
      .replaceAll('**', '');
  const link = (nome, url) => {
    if (!/^https?:/.test(url)) return el('span', '', nome);
    const a = el('a', '', nome);
    a.href = url;
    a.target = '_blank';
    a.rel = 'noopener noreferrer';
    return a;
  };
  const comNet = () => !$('bn').hidden && on($('bn'));
  const comTextos = MODO !== 'eremita';
  const aviso = (texto) => ($('esv').textContent = texto || '');
  const escolhida = () => dados.materias.find((m) => m.id === lg('ey-materia', ''));

  function desenha(...partes) {
    vez++;
    aviso('');
    area.replaceChildren(...partes.filter(Boolean));
    $('estudar').scrollTop = 0;
  }

  async function pede(acao, mais = {}) {
    const materia = escolhida();
    try {
      const r = await manda('/estudar', { acao, id: materia?.id || '', ia: $('pi').value, net: comNet(), ...mais });
      if (!r.ok) aviso(r.aviso || 'Não consegui. Tente de novo.');
      if (r.materias) dados = r;
      if (r.materia) {
        const onde = dados.materias.findIndex((m) => m.id === r.materia.id);
        if (onde < 0) dados.materias.push(r.materia);
        else dados.materias[onde] = r.materia;
      }
      return r;
    } catch {
      aviso('O programa não respondeu. Tente de novo.');
      return { ok: false };
    }
  }

  // ---------- começo e nova matéria ----------

  function novaMateria() {
    const form = el('form', 'esf');
    const campo = (nome, dica, linhas) => {
      const rotulo = el('label', '', nome);
      const entrada = el(linhas ? 'textarea' : 'input');
      if (linhas) entrada.rows = linhas;
      entrada.placeholder = dica;
      rotulo.append(entrada);
      form.append(rotulo);
      return entrada;
    };
    const nome = campo('O que você quer estudar?', 'Ex.: Matemática');
    const objetivo = campo('Para quê? (se quiser)', 'Ex.: passar na prova de março');
    const topicos = campo('O que cai na matéria (se souber), um por linha', 'Ex.: Fração', 4);
    nome.required = true;
    nome.maxLength = 60;
    objetivo.maxLength = 300;
    const comecar = el('button', 'b', 'Começar');
    form.append(
      caixa('esb', comecar, dados.materias.length > 0 && botao('Voltar', () => abre())),
    );
    form.onsubmit = async (e) => {
      e.preventDefault();
      comecar.disabled = true;
      aviso('Montando a sua lista…');
      const lista = topicos.value.split('\n').filter((t) => t.trim());
      await comeca({ nome: nome.value, objetivo: objetivo.value, topicos: lista });
      comecar.disabled = false;
    };
    const temEnem = dados.materias.some((m) => m.enem);
    desenha(
      form,
      !temEnem && el('h3', '', 'Ou treine com questões oficiais'),
      !temEnem && cartaoDoEnem(),
    );
    nome.focus();
  }

  async function comeca(materia, comPlano) {
    const r = await pede('criar', materia);
    if (!r.ok) return;
    gr('ey-materia', r.materia.id);
    if (comPlano) entrevista(escolhida(), comPlano);
    else abre();
  }

  // comPlano: abre as perguntas do plano logo depois
  function cartaoDoEnem(comPlano) {
    const texto = caixa(
      '',
      el('b', '', 'ENEM'),
      el('small', '', 'Questões de 2022 a 2024, com o gabarito oficial do INEP.'),
    );
    const usar = botao(dados.tem_enem ? (comPlano ? 'Montar o plano' : 'Treinar') : 'Baixar (menos de 1 MB)', async () => {
      if (dados.tem_enem) return comeca({ nome: 'ENEM' }, comPlano);
      usar.disabled = true;
      aviso('Baixando as questões…');
      if (await baixaEnem()) return comeca({ nome: 'ENEM' }, comPlano);
      usar.disabled = false;
      aviso('Não consegui baixar. Veja a internet e tente de novo.');
    });
    return caixa('gr', caixa('adi', texto, usar));
  }

  async function baixaEnem() {
    try {
      let r = await manda('/adicionar', { acao: 'por', id: 'enem' });
      for (let i = 0; r.itens && i < 60; i++) {
        const estado = r.itens.find((x) => x.id === 'enem')?.estado;
        if (estado === 'tem') return (dados.tem_enem = true);
        if (estado !== 'baixando') return false;
        await new Promise((feito) => setTimeout(feito, 1000));
        r = await J('/adicionar');
      }
    } catch {
      // cai no aviso de quem chamou
    }
    return false;
  }

  // ---------- a matéria ----------

  function abre() {
    rodada = fazendo = null;
    const m = escolhida() || dados.materias[0];
    if (!m) return novaMateria();
    gr('ey-materia', m.id);
    desenha(abasDasMaterias(m), ...planoDaMateria(m), placar(m), acoes(m), trilha(m), rodape(m));
  }

  function abasDasMaterias(atual) {
    const lista = dados.materias.map((m) => {
      const b = botao(
        m.nome,
        () => {
          gr('ey-materia', m.id);
          abre();
        },
        'esm',
      );
      b.setAttribute('aria-pressed', m === atual);
      return b;
    });
    return caixa('esb', ...lista, botao('Nova matéria', novaMateria));
  }

  function placar(m) {
    const barra = el('progress');
    barra.max = 100;
    barra.value = m.pronto;
    barra.setAttribute('aria-label', 'Quanto você já sabe');
    const seguidos = m.dias_seguidos > 1 ? ` · ${m.dias_seguidos} dias seguidos` : '';
    const hoje = `Hoje: ${m.hoje.feitas} de ${m.hoje.meta} perguntas, ${m.hoje.certas} certas`;
    return caixa(
      'esp',
      el('b', '', `${m.pronto}% do caminho`),
      barra,
      el('small', '', hoje + seguidos),
    );
  }

  function acoes(m) {
    const testar = botao(
      'Descobrir o que eu já sei',
      () => {
        fazTeste();
      },
      m.fez_teste || m.plano ? 'x' : 'b',
    );
    const falta = Math.max(0, m.hoje.meta - m.hoje.feitas);
    const nome = m.aberta ? 'Continuar' : falta ? 'Perguntas de hoje' : 'Fazer mais';
    const treina = botao(nome, () => questao(), m.fez_teste && !m.plano ? 'b' : 'x');
    const explica = botao('Explicar com as minhas palavras', () => explicar(m));
    const rever = m.para_rever
      ? el('p', 's sob', `${m.para_rever} que você errou já dá para tentar de novo.`)
      : null;
    const revisa = m.cartoes_hoje > 0 && botao(`Rever cartões (${m.cartoes_hoje})`, () => cartoes(m));
    const ordem = m.fez_teste ? [treina, revisa, explica, testar] : [testar, treina, revisa, explica];
    return caixa('', caixa('esb', ...ordem), rever);
  }

  function cartaoDoTopico(m, t) {
    const certas = t.certas === 1 ? '1 certa' : `${t.certas} certas`;
    const b = botao('', () => topico(m, t), 'est ' + t.situacao);
    const nivel = el('i');
    nivel.style.width = Math.min(100, t.nivel * 25) + '%';
    const conta = t.situacao === 'novo' ? '' : ` · ${certas} de ${t.certas + t.erradas}`;
    b.append(el('b', '', t.nome), el('small', '', NOMES[t.situacao] + conta), caixa('esn', nivel));
    return b;
  }

  // as fases são um caminho sugerido: nada fica trancado
  function trilha(m) {
    const DIZ = { feita: 'feita', agora: 'você está aqui', depois: 'depois' };
    const fases = m.trilha.map((f) => {
      const titulo = el('h4', '', f.nome);
      titulo.append(el('small', '', ` · ${DIZ[f.estado]} · ${f.pronto}%`));
      const deles = m.topicos.filter((t) => f.topicos.includes(t.nome));
      return caixa('esf1 ' + f.estado, titulo, caixa('esg', ...deles.map((t) => cartaoDoTopico(m, t))));
    });
    const proximo = m.falta[0];
    const agora = proximo
      ? caixa('esb', el('span', '', `Próximo passo: ${proximo}.`), botao('Me ensina', () => ensina(m, proximo)))
      : el('p', 's sob', 'Você já sabe tudo desta lista. Que tal pôr assuntos novos?');
    return caixa('', el('h3', '', 'A sua trilha'), agora, ...fases);
  }

  function rodape(m) {
    const mudar = !m.enem && botao('Mudar os assuntos', () => mudaTopicos(m));
    const tirar = botao('Apagar matéria', () => {
      desenha(
        el('h3', '', `Apagar “${m.nome}”?`),
        el('p', '', 'O que você já fez nela some de vez. Os seus textos e conversas ficam.'),
        caixa(
          'esb',
          botao('Voltar', () => abre()),
          botao('Apagar', async () => (await pede('apagar')).ok && abre(), 'b'),
        ),
      );
    });
    const doTema = [
      m.plano && botao('Mudar o plano', () => entrevista(m)),
      botao('Mapa mental', () => mapaMental(m)),
      botao('Cartões', () => cartoes(m)),
      !m.enem && botao(m.meus.length ? `Fontes: ${m.meus.length} meus` : 'Usar os meus PDFs', () => minhasFontes(m)),
    ];
    return caixa('esb esr', ...doTema, mudar, botao('Pomodoro', () => pomodoro.abre()), tirar);
  }

  // ---------- aula por partes ----------

  function ensina(m, nome) {
    const lidas = m.topicos.find((t) => t.nome === nome)?.partes || 0;
    aula(m, nome, Math.max(0, lidas - 1));
  }

  function perguntaNaConversa(m, nome) {
    aba('q');
    poeFerr('');
    const campo = $('pq');
    const meta = m.objetivo ? ` Meu objetivo: ${m.objetivo}.` : '';
    campo.value = `Me ensine ${nome}, de ${m.nome}, uma parte por vez, com um exemplo.${meta}`;
    cresce();
    campo.focus();
  }

  async function aula(m, nome, numero) {
    const procura = m.meus.length || comNet() ? 'Lendo as fontes e escrevendo…' : 'Escrevendo…';
    desenha(el('p', 'esw', procura));
    const minha = vez;
    const r = await pede('aula', { topico: nome, parte: numero });
    if (minha !== vez) return;
    if (!r.ok) {
      const de_novo = botao('Tentar de novo', () => aula(m, nome, numero), 'b');
      return void area.append(caixa('esb', de_novo, botao('Voltar', () => abre())));
    }
    mostraParte(m, nome, r.parte);
    if (numero + 1 < r.parte.total) {
      // a próxima parte vai sendo escrita enquanto a pessoa lê
      const segue = { acao: 'aula', id: m.id, topico: nome, parte: numero + 1 };
      manda('/estudar', { ...segue, ia: $('pi').value, net: comNet() }).catch(() => {});
    }
  }

  function mostraParte(m, nome, p) {
    const fontes = el('p', 's sob', p.fontes.length ? 'Escrito pela IA, com apoio de: ' : '');
    p.fontes.forEach((f, i) => fontes.append(i ? '; ' : '', link(f.nome, f.url)));
    if (!p.fontes.length) fontes.textContent = 'Escrito pela IA, sem fonte. Confira o que for importante.';
    const ultima = p.numero + 1 === p.total;
    const seguir = botao(ultima ? 'Terminar' : 'Continuar', () =>
      ultima ? fimDaAula(m, nome) : aula(m, nome, p.numero + 1), 'b',
    );
    const antes = p.numero > 0 && botao('Parte anterior', () => aula(m, nome, p.numero - 1));
    desenha(
      el('p', 's sob', `${nome} · parte ${p.numero + 1} de ${p.total}`),
      el('h3', 'esz', rico(p.titulo)),
      el('p', 'esq', rico(p.texto)),
      fontes,
      p.pergunta && perguntaRapida(nome, p),
      caixa('esb', seguir, antes, botao('Parar', () => abre())),
    );
  }

  function perguntaRapida(nome, p) {
    const q = p.pergunta;
    const letras = q.alternativas.map((texto, i) => alternativa(texto, i, () => marca(i)));
    const mostra = (certa, marcada) => {
      letras.forEach((b) => (b.disabled = true));
      pinta(letras, certa, marcada);
    };
    async function marca(letra) {
      letras.forEach((b) => (b.disabled = true));
      const r = await pede('responder-aula', { topico: nome, parte: p.numero, letra });
      if (!r.ok) return letras.forEach((b) => (b.disabled = false));
      mostra(r.correcao.certa, letra);
      dito.textContent = r.correcao.acertou
        ? 'Certo! Virou um cartão para você rever.'
        : 'Ainda não. Leia de novo ali em cima. Virou um cartão, que volta amanhã.';
    }
    const dito = el('p', 's sob');
    dito.setAttribute('role', 'status');
    if (q.marcada !== null && q.marcada !== undefined) mostra(q.certa, q.marcada);
    return caixa('esr1', el('b', '', 'Rapidinho: ' + rico(q.enunciado)), caixa('esl', ...letras), dito);
  }

  function alternativa(texto, i, faz) {
    const b = botao('', faz, 'esa');
    b.append(el('b', '', LETRAS[i]), el('span', '', rico(texto)));
    return b;
  }

  function pinta(letras, certa, marcada) {
    letras[certa].classList.add('certa');
    letras[certa].append(el('small', '', 'certa'));
    if (certa === marcada) return;
    letras[marcada].classList.add('errada');
    letras[marcada].append(el('small', '', 'você marcou'));
  }

  function fimDaAula(m, nome) {
    concluiu();
    const guardada = escolhida().topicos.find((t) => t.nome === nome)?.guardada;
    const oferta = caixa('');
    if (dados.tem_acervo && !guardada) {
      const sim = botao(
        'Sim, guarde',
        async () => {
          sim.disabled = true;
          const r = await pede('guardar-aula', { topico: nome });
          sim.disabled = false;
          if (r.ok) oferta.replaceChildren(el('p', '', `Guardei no Elefante Y com o nome “${r.nome}”.`));
        },
        'b',
      );
      oferta.append(
        el('p', '', 'Posso guardar isto para você não esquecer?'),
        caixa('esb', sim, botao('Agora não', () => oferta.remove())),
      );
    }
    desenha(
      el('h3', '', `Você terminou a aula de ${nome}`),
      oferta,
      caixa(
        'esb',
        botao('Fazer perguntas', () => questao()),
        botao('Explicar com as minhas palavras', () => explicar(m, nome)),
        botao('Tirar uma dúvida', () => {
          perguntaNaConversa(m, nome);
          $('pq').value = `Estudei ${nome}, de ${m.nome}. Minha dúvida é: `;
          cresce();
        }),
        botao('Voltar', () => abre()),
      ),
    );
  }

  // ---------- cartões de revisão ----------

  async function cartoes(m) {
    desenha(el('p', 'esw', 'Abrindo…'));
    const minha = vez;
    const r = await pede('cartoes');
    if (minha !== vez) return;
    if (!r.ok) return void area.append(botao('Voltar', () => abre()));
    mostraCartao(m, r.para_hoje);
  }

  function mostraCartao(m, fila) {
    const [c, ...resto] = fila;
    const rodape = caixa('esb', botao('Escrever um cartão', () => novoCartao(m)), botao('Voltar', () => abre()));
    if (!c) {
      const total = escolhida().cartoes;
      const diz = total
        ? `Nenhum cartão para hoje. Você tem ${total}, e cada um volta no dia certo.`
        : 'Ainda não há cartões. Eles nascem das perguntas das aulas, e você pode escrever os seus.';
      concluiu();
      return desenha(el('h3', '', 'Cartões'), el('p', '', diz), rodape);
    }
    const verso = el('p', 'esq esv1', rico(c.verso));
    verso.hidden = true;
    const diz = async (acao, mais) => {
      if ((await pede(acao, { cartao: c.id, ...mais })).ok) mostraCartao(m, resto);
    };
    const lembrei = botao('Lembrei', () => diz('lembrei', { sim: true }), 'b');
    const depois = caixa(
      'esb',
      lembrei,
      botao('Não lembrei', () => diz('lembrei', { sim: false })),
      botao('Tirar este cartão', () => diz('tirar-cartao')),
    );
    depois.hidden = true;
    const vira = botao(
      'Ver a resposta',
      () => {
        verso.hidden = depois.hidden = false;
        vira.parentElement.remove();
        lembrei.focus();
      },
      'b',
    );
    desenha(
      el('p', 's sob', `Cartões de hoje: ${fila.length}${c.topico ? ' · ' + c.topico : ''}`),
      caixa('esc1', el('p', 'esq', rico(c.frente)), verso),
      el('p', 's sob', 'Responda de cabeça antes de virar.'),
      caixa('esb', vira),
      depois,
      rodape,
    );
  }

  function novoCartao(m) {
    const campo = (nome) => {
      const rotulo = el('label', '', nome);
      const entrada = el('textarea');
      entrada.rows = 3;
      entrada.maxLength = 600;
      rotulo.append(entrada);
      return [rotulo, entrada];
    };
    const [r1, frente] = campo('Frente: a pergunta');
    const [r2, verso] = campo('Verso: a resposta');
    const guardar = async () => {
      if ((await pede('cartao', { frente: frente.value, verso: verso.value })).ok) cartoes(m);
    };
    desenha(
      el('h3', '', 'Um cartão seu'),
      caixa('esf', r1, r2),
      caixa('esb', botao('Guardar', guardar, 'b'), botao('Voltar', () => cartoes(m))),
    );
    frente.focus();
  }

  // ---------- os textos da pessoa e os sites bons ----------

  async function minhasFontes(m, marcar = m.meus) {
    desenha(el('p', 'esw', 'Vendo os seus textos…'));
    const minha = vez;
    const r = comTextos ? await pede('textos') : { ok: true, textos: [] };
    if (minha !== vez) return;
    const nomes = r.textos || [];
    const lista = nomes.map((nome) => {
      const caixinha = el('input');
      caixinha.type = 'checkbox';
      caixinha.value = nome;
      caixinha.checked = marcar.includes(nome);
      const rotulo = el('label', 'est1');
      rotulo.append(caixinha, el('span', '', nome));
      return rotulo;
    });
    const marcados = () => lista.map((x) => x.firstChild).filter((x) => x.checked).map((x) => x.value);
    const usar = async (textos) => {
      if (!(await pede('meus', { textos })).ok) return;
      if (textos.length) topicosDosTextos(escolhida());
      else abre();
    };
    const trazer = botao('Trazer PDFs ou outros arquivos', async () => {
      const ja = marcados();
      trazer.disabled = true;
      aviso('Escolha na janela do Windows. Livro grande pode levar minutos.');
      const p = await manda('/pdf', {}).catch(() => ({ aviso: 'Não consegui abrir. Tente de novo.' }));
      trazer.disabled = false;
      if (minha !== vez) return;
      if (!p.ok) return aviso(p.aviso);
      const agora = (await pede('textos')).textos || [];
      if (minha !== vez) return;
      await minhasFontes(m, [...ja, ...agora.filter((n) => !nomes.includes(n))]);
      aviso(p.aviso);
    });
    const sites = m.sites.map((s) => {
      const linha = el('li');
      linha.append(link(s.nome, 'https://' + s.site), el('small', '', ` ${s.tem}`));
      return linha;
    });
    const ul = el('ul', 'eso');
    ul.append(...sites);
    const deles = comTextos && [
      el('h3', '', 'As questões saem dos meus textos'),
      el('p', 's sob', 'Marque até 12. Cada questão diz de qual texto e página saiu.'),
      nomes.length ? caixa('esx', ...lista) : el('p', '', 'Você ainda não guardou nenhum texto.'),
      caixa(
        'esb',
        nomes.length > 0 && botao('Usar os marcados', () => usar(marcados()), 'b'),
        trazer,
        m.meus.length > 0 && botao('Parar de usar os meus', () => usar([])),
      ),
    ];
    desenha(
      ...(deles || []),
      el('h3', '', 'Sites bons para esta matéria'),
      ul,
      el('p', 's sob', comNet()
        ? 'A internet está ligada: os fatos são conferidos na Wikipédia, e o link aparece na questão.'
        : 'Ligue a internet na aba Perguntar para eu conferir os fatos e mostrar o link.'),
      caixa('esb', botao('Voltar', () => abre())),
    );
  }

  function topicosDosTextos(m) {
    const buscar = botao(
      'Tirar os assuntos dos meus textos',
      async () => {
        buscar.disabled = true;
        aviso('Lendo os seus textos…');
        const r = await pede('topicos-dos-textos');
        buscar.disabled = false;
        if (r.ok) mudaTopicos(m, r.sugestao);
      },
      'b',
    );
    desenha(
      el('h3', '', 'Pronto, vou usar os seus textos'),
      el('p', '', 'Quer que os assuntos também saiam deles? Você revê a lista antes de valer.'),
      caixa('esb', buscar, botao('Ficar com os de agora', () => abre())),
    );
  }

  // ---------- mapa mental: o que a pessoa sabe. O mapa dos arquivos é outra aba. ----------

  function mapaMental(m) {
    const NS = 'http://www.w3.org/2000/svg';
    const CORES = { novo: '#8a8a93', aprendendo: '#ff8f87', quase: '#f3c74e', sabe: '#5fd08a' };
    const LINHA = 24;
    const svg = document.createElementNS(NS, 'svg');
    const poe = (nome, atributos, texto) => {
      const e = document.createElementNS(NS, nome);
      for (const [k, v] of Object.entries(atributos)) e.setAttribute(k, v);
      if (texto) e.textContent = texto;
      svg.append(e);
      return e;
    };
    const curto = (texto, n) => (texto.length > n ? texto.slice(0, n - 1) + '…' : texto);
    const altura = (t) => Math.max(2, t.ideias.length) * LINHA + 16;
    const soma = (lista) => lista.reduce((total, t) => total + altura(t), 0);
    const direita = [];
    const esquerda = [];
    for (const t of m.topicos) (soma(direita) <= soma(esquerda) ? direita : esquerda).push(t);
    const alto = Math.max(soma(direita), soma(esquerda), 160) + 30;
    const meio = alto / 2;
    svg.setAttribute('viewBox', `0 0 1100 ${alto}`);
    svg.setAttribute('role', 'img');
    svg.setAttribute('aria-label', `Mapa mental de ${m.nome}: ${m.topicos.map((t) => `${t.nome}, ${NOMES[t.situacao]}`).join('; ')}`);
    const lado = (lista, s) => {
      let y = meio - soma(lista) / 2;
      const x = (d) => 550 + s * d;
      for (const t of lista) {
        const cy = y + altura(t) / 2;
        const cor = CORES[t.situacao];
        const curva = (x1, y1, x2, y2, largo) =>
          poe('path', { d: `M${x1} ${y1}C${(x1 + x2) / 2} ${y1} ${(x1 + x2) / 2} ${y2} ${x2} ${y2}`, fill: 'none', stroke: cor, 'stroke-width': largo, opacity: 0.75 });
        curva(x(70), meio, x(130), cy, 3);
        const no = poe('g', { class: 'mmt', tabindex: 0, role: 'button', 'aria-label': `Abrir ${t.nome}` });
        no.onclick = () => topico(m, t);
        no.onkeydown = (e) => (e.key === 'Enter' || e.key === ' ') && (e.preventDefault(), topico(m, t));
        const caixaT = poe('rect', { x: s > 0 ? x(130) : x(330), y: cy - 17, width: 200, height: 34, rx: 17, fill: 'var(--gm)', stroke: cor, 'stroke-width': 2 });
        const nome = poe('text', { x: x(230), y: cy + 5, 'text-anchor': 'middle' }, curto(t.nome, 25));
        const dica = document.createElementNS(NS, 'title');
        dica.textContent = `${t.nome}: ${NOMES[t.situacao]}`;
        no.append(dica, caixaT, nome);
        t.ideias.forEach((ideia, i) => {
          const iy = cy + (i - (t.ideias.length - 1) / 2) * LINHA;
          curva(x(330), cy, x(365), iy, 1.5);
          poe('text', { x: x(372), y: iy + 4, class: 'mmi', 'text-anchor': s > 0 ? 'start' : 'end' }, curto(rico(ideia), 26));
        });
        y += altura(t);
      }
    };
    lado(direita, 1);
    lado(esquerda, -1);
    poe('rect', { x: 460, y: meio - 26, width: 180, height: 52, rx: 26, fill: 'var(--ac)' });
    poe('text', { x: 550, y: meio + 6, class: 'mmc', 'text-anchor': 'middle' }, curto(m.nome, 20));
    const legenda = Object.keys(NOMES).map((k) => {
      const item = el('span', 'mml', NOMES[k]);
      item.style.setProperty('--cor', CORES[k]);
      return item;
    });
    const rola = caixa('mm', svg);
    desenha(
      el('h3', '', 'O que você já sabe'),
      rola,
      caixa('esb', ...legenda),
      el('p', 's sob', 'Os ramos finos são as ideias que você acertou nas aulas. Toque num assunto para abrir.'),
      caixa('esb', botao('Voltar', () => abre(), 'b')),
    );
    rola.scrollLeft = (rola.scrollWidth - rola.clientWidth) / 2;
  }

  // ---------- tópicos ----------

  function topico(m, t) {
    desenha(
      el('h3', '', t.nome),
      el('p', '', `${NOMES[t.situacao]}. ${t.certas} certas e ${t.erradas} erradas.`),
      t.volta && el('p', 's sob', `Volta para revisar em ${t.volta.split('-').reverse().join('/')}.`),
      caixa(
        'esb',
        botao(t.partes ? 'Continuar a aula' : 'Me ensina', () => ensina(m, t.nome), 'b'),
        t.partes > 0 &&
          botao('Recomeçar a aula', async () => {
            if ((await pede('recomecar-aula', { topico: t.nome })).ok) aula(m, t.nome, 0);
          }),
        botao('Explicar com as minhas palavras', () => explicar(m, t.nome)),
        botao('Voltar', () => abre()),
      ),
    );
  }

  function mudaTopicos(m, sugestao) {
    const lista = el('textarea');
    lista.rows = 9;
    lista.value = (sugestao || m.topicos.map((t) => t.nome)).join('\n');
    lista.setAttribute('aria-label', 'O que cai na matéria, um por linha');
    const guardar = async () => {
      const topicos = lista.value.split('\n').filter((t) => t.trim());
      if ((await pede('topicos', { topicos })).ok) abre();
    };
    desenha(
      el('h3', '', 'O que cai na matéria, um por linha, até 12'),
      caixa('esf', lista),
      el('p', 's sob', 'Quem ficar com o mesmo nome mantém o que você já fez.'),
      caixa('esb', botao('Guardar', guardar, 'b'), botao('Voltar', () => abre())),
    );
  }

  // ---------- perguntas ----------

  async function questao() {
    const m = escolhida();
    if (rodada && rodada.feitas >= rodada.total) return rodada.fim();
    desenha(el('p', 'esw', m.enem ? 'Abrindo…' : 'Criando uma questão e conferindo a resposta…'));
    const minha = vez;
    const r = await pede('proxima', { teste: !!rodada?.mistura, topico: rodada?.so || '' });
    if (minha !== vez) return;
    if (!r.ok) return void area.append(caixa('esb', botao('Tentar de novo', () => questao(), 'b'), botao('Voltar', () => abre())));
    mostraQuestao(r.questao);
  }

  function mostraQuestao(q) {
    const conta = rodada ? `${rodada.nome}: ${rodada.feitas + 1} de ${rodada.total}` : escolhida().nome;
    const letras = q.alternativas.map((texto, i) => alternativa(texto, i, () => responde(q, i, letras)));
    desenha(
      el('p', 's sob', `${conta} · ${q.topico}${q.de_novo ? ' · você errou esta antes' : ''}`),
      el('p', 'esq', rico(q.enunciado)),
      caixa('esl', ...letras),
      el('p', 's sob esfo', q.fonte),
      caixa('esb', botao('Parar', () => abre())),
    );
  }

  async function responde(q, letra, letras) {
    letras.forEach((b) => (b.disabled = true));
    const r = await pede('responder', { letra, questao: q.id, teste: !!rodada?.conta });
    if (!r.ok) return letras.forEach((b) => (b.disabled = false));
    const { acertou, certa, explicacao, fonte, url, prova } = r.correcao;
    if (!q.oficial) area.querySelector('.esfo').textContent = fonte;
    pinta(letras, certa, letra);
    if (rodada) {
      rodada.feitas++;
      rodada.certas += acertou;
    }
    const texto = el('p', 'ese', rico(explicacao));
    texto.hidden = !explicacao;
    const porque = botao('Por quê?', async () => {
      porque.disabled = true;
      porque.textContent = 'Pensando…';
      const e = await pede('explicar');
      porque.remove();
      texto.hidden = false;
      texto.textContent = e.ok ? rico(e.texto) : 'A IA não respondeu.';
      if (e.ok) texto.append(el('small', '', 'Explicação da IA. O gabarito é oficial.'));
    });
    const errada = botao('Esta questão está errada', async () => {
      if ((await pede('denunciar')).ok) errada.replaceWith(el('span', 's', 'Tirei da conta.'));
    });
    const cartao = botao('Virar cartão', async () => {
      if ((await pede('cartao-da-questao')).ok) cartao.replaceWith(el('span', 's', 'Virou cartão.'));
    });
    const daFonte = prova && el('blockquote', 'esd', `“${rico(prova)}” `);
    if (daFonte && url) daFonte.append(link('Ver na fonte', url));
    const seguir = botao('Próxima', () => questao(), 'b');
    area.lastElementChild.replaceWith(
      el('p', 'esz', acertou ? 'Certo!' : `A certa é a ${LETRAS[certa]}.`),
      texto,
      daFonte || '',
      caixa('esb', seguir, ...(q.oficial ? [porque] : [cartao, errada]), botao('Parar', () => abre())),
    );
    seguir.focus();
    // enquanto a pessoa lê, a próxima já vai sendo criada
    if (!escolhida().enem && !(rodada && rodada.feitas >= rodada.total)) {
      const como = { teste: !!rodada?.mistura, topico: rodada?.so || '' };
      manda('/estudar', { acao: 'preparar', id: escolhida().id, ia: $('pi').value, net: comNet(), ...como }).catch(() => {});
    }
  }

  function comecaRodada(dela) {
    rodada = { feitas: 0, certas: 0, ...dela };
    questao();
  }

  function fazTeste() {
    const m = escolhida();
    const total = m.enem ? 12 : m.topicos.length;
    comecaRodada({ nome: 'Teste', total, conta: true, mistura: true, fim: fimDoTeste });
  }

  async function fimDoTeste() {
    rodada = null;
    await concluiu();
    const m = escolhida();
    const comeco = m.falta[0];
    desenha(
      el('h3', '', 'Teste feito'),
      el('p', '', comeco ? `Comece por: ${comeco}.` : 'Você foi bem em tudo.'),
      el('p', 's sob', 'É uma primeira ideia, com poucas perguntas. O mapa melhora a cada dia.'),
      trilha(m),
      caixa('esb', botao(m.plano ? 'Voltar ao plano' : 'Montar o meu plano', () => (m.plano ? abre() : entrevista(m)), 'b'), !m.plano && botao('Agora não', () => abre())),
    );
  }

  async function fimDaRodada() {
    const { certas, total } = rodada;
    rodada = null;
    await concluiu();
    const metade = certas * 2 >= total;
    desenha(
      el('h3', 'esz', `Pronto: ${certas} de ${total}`),
      el('p', '', metade ? 'Bom trabalho. O que você errou volta amanhã.' : 'Errar aqui é o melhor lugar. O que você errou volta amanhã, e a aula ajuda.'),
      caixa('esb', botao('Voltar ao plano', () => abre(), 'b')),
    );
  }

  // ---------- o plano ----------

  function planoDaMateria(m) {
    if (!m.plano) {
      return [
        caixa(
          'esk',
          el('b', '', 'Quer um plano pronto?'),
          el('p', '', 'Eu digo o que fazer em cada dia, e você só começa. São 5 perguntas rápidas, e dá para pular.'),
          caixa('esb', botao('Montar o meu plano', () => entrevista(m), 'b')),
        ),
      ];
    }
    return [facaAgora(m), calendario(m)];
  }

  function facaAgora(m) {
    const { agora: t, trava, aviso: recado, faltam } = m.plano;
    const quanto = faltam === null ? '' : faltam === 1 ? 'A prova é amanhã.' : `Faltam ${faltam} dias para a prova.`;
    if (!t) return caixa('esk', el('b', '', 'Você fez tudo o que estava no plano.'), el('p', 's sob', quanto));
    const porHoje = m.plano.feitas_hoje ? 'Por hoje está feito. Pode descansar.' : 'Hoje é folga no seu plano.';
    const amanha = !t.hoje && el('p', '', `${porHoje} Se quiser, adiante o de ${nomeDoDia(t.dia)}.`);
    const dica = trava?.motivo === 'celular' && el('p', 's sob', 'Antes: celular em outro cômodo.');
    return caixa(
      'esk',
      el('small', '', `Faça agora · ${t.minutos} minutos`),
      el('b', '', t.faz),
      amanha,
      dica,
      caixa('esb', botao('Começar', () => comecaTarefa(m, t), 'b'), botao('Travei', () => travei(m, t))),
      el('p', 's sob', [recado, quanto].filter(Boolean).join(' ')),
    );
  }

  const nomeDoDia = (iso) => {
    const [a, mes, d] = iso.split('-').map(Number);
    return new Date(a, mes - 1, d).toLocaleDateString('pt-BR', { weekday: 'long', day: 'numeric', month: 'numeric' });
  };

  function comecaTarefa(m, t) {
    fazendo = { dia: t.dia, numero: t.numero };
    if (t.tipo === 'teste') return fazTeste();
    if (t.tipo === 'aprender') return ensina(m, t.topico);
    if (t.tipo === 'treinar') return treina(t.topico, t.questoes);
    if (t.tipo === 'simulado') return comecaRodada({ nome: 'Simulado', total: t.questoes, mistura: true, fim: fimDaRodada });
    if (t.tipo === 'redacao') return redacao(t);
    // revisar: primeiro os cartões; sem cartão para hoje, três perguntas do assunto
    if (m.cartoes_hoje) return cartoes(m);
    treina(t.topicos[0], 3);
  }

  const treina = (topico, total) => comecaRodada({ nome: topico, total, so: topico, fim: fimDaRodada });

  // marca no calendário a tarefa que acabou de ser feita
  async function concluiu() {
    if (!fazendo) return;
    const dela = fazendo;
    fazendo = null;
    await pede('plano-marcar', { ...dela, feita: true });
  }

  function redacao(t) {
    const feita = botao('Terminei', async () => {
      await concluiu();
      desenha(
        el('h3', '', 'Boa. Escrever é o que mais ajuda.'),
        el('p', '', 'Guarde a folha. Na próxima, compare as duas.'),
        caixa('esb', botao('Voltar ao plano', () => abre(), 'b')),
      );
    });
    desenha(
      el('p', 's sob', `Redação · ${t.minutos} minutos`),
      el('h3', 'esz', t.tema),
      el('p', 'esq', t.passo),
      el('p', 's sob', 'Tema de uma prova que já aconteceu. Os textos de apoio estão na prova, no site do INEP.'),
      caixa(
        'esb',
        botao('Ligar o relógio', () => pomodoro.abre(t.minutos), 'b'),
        feita,
        link('Ver as provas no INEP', 'https://www.gov.br/inep/pt-br/areas-de-atuacao/avaliacao-e-exames-educacionais/enem/provas-e-gabaritos'),
        botao('Voltar', () => abre()),
      ),
    );
  }

  // ---------- “Travei” ----------

  const MOTIVOS = [
    ['celular', 'O celular me chama'],
    ['cansaço', 'Estou sem energia'],
    ['não entendo', 'Não estou entendendo'],
    ['não sei começar', 'Não sei por onde começar'],
    ['falta de tempo', 'Não tenho tempo'],
  ];

  function travei(m, t) {
    desenha(
      el('h3', 'esz', 'Acontece com todo mundo. O que está pegando agora?'),
      caixa('esl', ...MOTIVOS.map(([motivo, nome]) => botao(nome, () => destrava(m, t, motivo), 'esa'))),
      caixa('esb', botao('Voltar', () => abre())),
    );
  }

  function destrava(m, t, motivo) {
    const saida = m.plano.travas[motivo];
    const topico_ = t.topico || t.topicos?.[0] || m.falta[0] || m.topicos[0].nome;
    const FAZ = {
      tarefa: () => {
        pomodoro.abre(saida.minutos);
        comecaTarefa(m, t);
      },
      pergunta: () => treina(topico_, 1),
      aula: () => aula(m, topico_, 0),
      encolher: async () => (await pede('plano-encolher')).ok && abre(),
    };
    desenha(
      el('h3', 'esz', 'Faça só isto'),
      el('p', 'esq', saida.diz),
      caixa('esb', botao(saida.botao, FAZ[saida.abre], 'b'), botao('Voltar', () => abre())),
    );
  }

  // ---------- o calendário ----------

  let semana = 0; // 0 é esta
  function calendario(m) {
    const { semanas } = m.plano;
    semana = Math.max(0, Math.min(semana, semanas.length - 1));
    const vai = (n) => {
      semana += n;
      const novo = calendario(m);
      caixaC.replaceWith(novo);
      novo.querySelector('button:not(:disabled)')?.focus();
    };
    const antes = botao('‹', () => vai(-1), 'x ess');
    antes.disabled = !semana;
    antes.setAttribute('aria-label', 'Semana anterior');
    const depois = botao('›', () => vai(1), 'x ess');
    depois.disabled = semana >= semanas.length - 1;
    depois.setAttribute('aria-label', 'Próxima semana');
    const nome = semana ? `Semana ${semana + 1} de ${semanas.length}` : 'Esta semana';
    const dias = semanas[semana].filter((d) => d.tarefas.length || d.hoje).map((d) => {
      const [, mes, dia] = d.dia.split('-');
      const titulo = el('b', '', d.hoje ? 'Hoje' : d.nome);
      titulo.append(el('small', '', ` ${dia}/${mes}`));
      const linhas = d.tarefas.map((t, i) => tarefaDoDia(m, d, t, i));
      return caixa(d.hoje ? 'esd1 hoje' : 'esd1', titulo, ...(linhas.length ? linhas : [el('small', '', m.plano.feitas_hoje ? 'Tudo feito' : 'Folga')]));
    });
    const levar = caixa('esb', el('span', 's', 'Levar o plano inteiro:'), ...[['xlsx', 'Excel'], ['docx', 'Word'], ['pdf', 'PDF']].map(([formato, texto]) => botao(texto, () => arquivo(formato, levar))));
    const fora = m.plano.fora.length > 0 && semana === 0 && el('p', 's sob', `Com este tempo, não cabem ${m.plano.fora.length} assuntos: ${m.plano.fora.slice(0, 4).join('; ')}${m.plano.fora.length > 4 ? '…' : ''}. Mais minutos ou mais dias resolvem.`);
    const caixaC = caixa('esc2', caixa('esb', antes, el('h3', '', nome), depois), caixa('esw1', ...dias), fora, levar);
    return caixaC;
  }

  function tarefaDoDia(m, d, t, i) {
    const linha = el('label', 'est2' + (t.feita ? ' feita' : ''));
    const marca = el('input');
    marca.type = 'checkbox';
    marca.checked = t.feita;
    marca.onchange = async () => {
      const r = await pede('plano-marcar', { dia: d.dia, numero: i, feita: marca.checked });
      if (r.ok) abre();
      else marca.checked = t.feita;
    };
    linha.append(marca, el('span', '', t.faz), el('small', '', `${t.minutos} min`));
    if (t.tema) linha.title = t.tema;
    return linha;
  }

  async function arquivo(formato, onde) {
    onde.querySelectorAll('button').forEach((b) => (b.disabled = true));
    aviso('Criando o arquivo…');
    const r = await pede('plano-arquivo', { formato });
    onde.querySelectorAll('button').forEach((b) => (b.disabled = false));
    if (!r.ok) return;
    aviso('');
    const abrir = botao('Abrir', () => manda('/arquivo', { acao: 'abrir', nome: r.nome }).then((x) => aviso(x.aviso)).catch(() => aviso('Não consegui abrir.')));
    onde.replaceChildren(el('span', 's', `Pronto em Documentos: ${r.nome}`), abrir);
    abrir.focus();
  }

  // ---------- as cinco perguntas do plano ----------

  // disse: o que ela já contou na conversa; essas perguntas são puladas
  function entrevista(m, disse = {}) {
    const antes = { ...m.plano?.perfil, ...disse };
    const r = { data: antes.data || '', dias: antes.dias || null, minutos: antes.minutos || null, dificeis: antes.dificeis || [], atrapalha: antes.atrapalha || '', sabe: antes.sabe || '' };
    const passos = [quando, !(disse.dias && disse.minutos) && tempo, !disse.dificeis && dificil, atrapalha, sabe].filter(Boolean);
    const vai = (i) => (i < passos.length ? passos[i](i) : termina());
    const tela = (i, pergunta, ...partes) =>
      desenha(
        el('p', 's sob', `Pergunta ${i + 1} de ${passos.length}`),
        el('h3', 'esz', pergunta),
        ...partes,
        caixa('esb', botao('Pular', () => vai(i + 1)), botao(i ? 'Voltar' : 'Cancelar', () => (i ? vai(i - 1) : abre()))),
      );
    // escolher já segue em frente
    const escolhas = (i, lista, faz) =>
      caixa('esl', ...lista.map(([valor, nome]) => botao(nome, () => (faz(valor), vai(i + 1)), 'esa')));
    // liga e desliga
    const ficha = (nome, ligada, muda) => {
      const b = botao(nome, () => b.setAttribute('aria-pressed', muda()), 'esm');
      b.setAttribute('aria-pressed', ligada);
      return b;
    };

    function quando(i) {
      const dia = el('input');
      dia.type = 'date';
      dia.value = r.data;
      const amanha = new Date(Date.now() + 864e5);
      dia.min = `${amanha.getFullYear()}-${String(amanha.getMonth() + 1).padStart(2, '0')}-${String(amanha.getDate()).padStart(2, '0')}`;
      dia.setAttribute('aria-label', 'Dia da prova');
      const usar = botao('Usar esta data', () => {
        if (!dia.value || !dia.checkValidity()) return aviso('Escolha um dia depois de hoje.');
        r.data = dia.value;
        vai(i + 1);
      }, 'b');
      const oficial = m.enem && el('p', 's sob', 'A data do ENEM muda todo ano. Veja a certa ');
      if (oficial) oficial.append(link('no site do INEP', 'https://www.gov.br/inep/pt-br/areas-de-atuacao/avaliacao-e-exames-educacionais/enem'), '.');
      tela(i, 'Quando é a prova?', caixa('esf', dia), oficial, caixa('esb', usar, botao('Não sei, ou não tem prova', () => ((r.data = ''), vai(i + 1)))));
    }

    function tempo(i) {
      const dias = new Set(r.dias || [0, 1, 2, 3, 4]);
      const nomes = ['seg', 'ter', 'qua', 'qui', 'sex', 'sáb', 'dom'];
      const troca = (d) => (dias.has(d) ? dias.delete(d) : dias.add(d), dias.has(d));
      const guarda = (minutos) => {
        r.dias = [...dias];
        r.minutos = minutos;
      };
      const minutos = [[15, '15 minutos'], [30, '30 minutos'], [60, '1 hora'], [120, '2 horas'], [180, '3 horas ou mais']];
      tela(
        i,
        'Em que dias você pode estudar, e quanto tempo?',
        caixa('esb', ...nomes.map((n, d) => ficha(n, dias.has(d), () => troca(d)))),
        el('p', 's sob', 'Agora toque no tempo de cada dia. Pouco também serve.'),
        escolhas(i, minutos, guarda),
      );
    }

    function dificil(i) {
      const nomes = m.enem ? m.trilha.map((f) => f.nome) : m.topicos.map((t) => t.nome);
      const marcados = new Set(r.dificeis);
      const troca = (n) => (marcados.has(n) ? marcados.delete(n) : marcados.add(n), marcados.has(n));
      const segue = (lista) => () => ((r.dificeis = lista()), vai(i + 1));
      tela(
        i,
        'O que é mais difícil para você? Isso vem primeiro.',
        caixa('esb', ...nomes.map((n) => ficha(n, marcados.has(n), () => troca(n)))),
        caixa('esb', botao('Continuar', segue(() => [...marcados]), 'b'), botao('Não sei', segue(() => []))),
      );
    }

    function atrapalha(i) {
      tela(i, 'O que mais atrapalha quando você tenta estudar?', escolhas(i, [...MOTIVOS, ['', 'Nada disso, ou não sei']], (v) => (r.atrapalha = v)));
    }

    function sabe(i) {
      const lista = [['nada', 'Quase nada, quero do zero'], ['um pouco', 'Um pouco'], ['bastante', 'Bastante, quero treinar'], ['', 'Não sei: descubra comigo']];
      tela(i, 'Quanto você já sabe?', escolhas(i, lista, (v) => (r.sabe = v)));
    }

    async function termina() {
      desenha(el('p', 'esw', 'Montando o seu plano…'));
      if ((await pede('plano', r)).ok) {
        semana = 0;
        return abre();
      }
      area.append(caixa('esb', botao('Tentar de novo', () => vai(0), 'b'), botao('Voltar', () => abre())));
    }
    vai(0);
  }

  // ---------- explicar com as próprias palavras ----------

  function explicar(m, nome) {
    const qual = el('select');
    for (const t of m.topicos) qual.append(new Option(t.nome, t.nome, false, t.nome === (nome || m.falta[0])));
    qual.setAttribute('aria-label', 'Assunto');
    const escrito = el('textarea');
    escrito.rows = 8;
    escrito.maxLength = 4000;
    escrito.placeholder = 'Ex.: metade é dividir em duas partes iguais, porque…';
    escrito.setAttribute('aria-label', 'Sua explicação');
    const saida = caixa('');
    const ver = botao(
      'Ver como fui',
      async () => {
        ver.disabled = true;
        aviso('Lendo o que você escreveu…');
        const r = await pede('avaliar', { topico: qual.value, escrito: escrito.value });
        ver.disabled = false;
        if (!r.ok) return;
        aviso('');
        const a = r.avaliacao;
        const linha = (titulo, texto) => texto && caixa('', el('h3', '', titulo), el('p', '', rico(texto)));
        saida.replaceChildren(
          ...[
            el('p', 'esz', { entendeu: 'Você entendeu!', 'em parte': 'Entendeu uma parte.' }[a.resultado] || 'Ainda não.'),
            linha('Certo', a.certo),
            linha('Errado', a.errado),
            linha('Faltou', a.faltou),
            linha('Pense nisto', a.pergunta),
            el('p', 's sob', 'Quem leu foi a IA, e ela pode se enganar. Na dúvida, confira na fonte.'),
            ...a.fontes.map((f) => caixa('s', link(f.nome, f.url))),
          ].filter(Boolean),
        );
      },
      'b',
    );
    desenha(
      el('h3', '', 'Explique com as suas palavras'),
      caixa('esf', qual, escrito),
      caixa('esb', ver, botao('Voltar', () => abre())),
      saida,
    );
  }

  // ---------- Pomodoro: um relógio que flutua por cima de qualquer aba ----------

  const pomodoro = (() => {
    const janela = $('pom');
    const tempo = $('pomt');
    const FASES = { estudo: ['Estudar', 25 * 60], pausa: ['Descansar', 5 * 60] };
    let fase = 'estudo';
    let resta = FASES.estudo[1];
    let fim = 0; // quando acaba; 0 é parado
    let relogio = 0;

    function mostra() {
      const s = Math.max(0, Math.round(resta));
      tempo.textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
      $('pomf').textContent = FASES[fase][0];
      $('pomb').textContent = fim ? 'Pausar' : 'Começar';
    }
    function toca() {
      try {
        const som = new AudioContext();
        [0, 0.25, 0.5].forEach((quando, i) => {
          const nota = som.createOscillator();
          const volume = som.createGain();
          nota.frequency.value = 520 + i * 130;
          volume.gain.setValueAtTime(0.0001, som.currentTime + quando);
          volume.gain.exponentialRampToValueAtTime(0.12, som.currentTime + quando + 0.03);
          volume.gain.exponentialRampToValueAtTime(0.0001, som.currentTime + quando + 0.22);
          nota.connect(volume).connect(som.destination);
          nota.start(som.currentTime + quando);
          nota.stop(som.currentTime + quando + 0.25);
        });
        setTimeout(() => som.close(), 1200);
      } catch {
        // sem som, o relógio troca de fase do mesmo jeito
      }
    }
    function anda() {
      resta = (fim - Date.now()) / 1000;
      if (resta <= 0) {
        fase = fase === 'estudo' ? 'pausa' : 'estudo';
        resta = FASES[fase][1];
        fim = Date.now() + resta * 1000;
        toca();
      }
      mostra();
    }
    function para() {
      clearInterval(relogio);
      fim = 0;
      mostra();
    }
    $('pomb').onclick = () => {
      if (fim) return para();
      fim = Date.now() + resta * 1000;
      relogio = setInterval(anda, 500);
      mostra();
    };
    $('pomx').onclick = () => {
      para();
      fase = 'estudo';
      resta = FASES.estudo[1];
      janela.hidden = true;
    };
    // arrastar para onde quiser, sem sair da tela
    $('poma').onpointerdown = (e) => {
      const { left, top, width, height } = janela.getBoundingClientRect();
      const [dx, dy] = [e.clientX - left, e.clientY - top];
      const leva = (m) => {
        const prende = (v, maior) => Math.max(8, Math.min(v, maior - 8));
        janela.style.left = prende(m.clientX - dx, innerWidth - width) + 'px';
        janela.style.top = prende(m.clientY - dy, innerHeight - height) + 'px';
        janela.style.right = janela.style.bottom = 'auto';
      };
      const solta = () => {
        removeEventListener('pointermove', leva);
        removeEventListener('pointerup', solta);
      };
      addEventListener('pointermove', leva);
      addEventListener('pointerup', solta);
      e.preventDefault();
    };
    return {
      // com minutos, já começa a contar
      abre(minutos) {
        janela.hidden = false;
        if (minutos) {
          clearInterval(relogio);
          fase = 'estudo';
          resta = minutos * 60;
          fim = Date.now() + resta * 1000;
          relogio = setInterval(anda, 500);
        }
        mostra();
      },
    };
  })();

  // ---------- aparecer e sumir com o pacote ----------

  let carregou = Promise.resolve();
  abrePlano = async (pedido = '') => {
    if ($('abe').hidden) return false; // sem o pacote de estudo, a conversa responde como sempre
    await carregou;
    aba('e');
    const r = await pede('plano-pedido', { pedido });
    const achada = r.achada || {};
    if (achada.id) {
      gr('ey-materia', achada.id);
      if (!escolhida().plano) entrevista(escolhida(), r.disse);
      else abre();
    } else if (achada.enem) {
      desenha(el('h3', '', 'O plano do ENEM'), el('p', '', 'Ele usa as questões oficiais. Leva um minuto.'), cartaoDoEnem(r.disse || {}));
    } else {
      novaMateria();
    }
    return true;
  };

  async function carrega() {
    try {
      dados = await J('/estudar');
      abre();
    } catch {
      desenha(el('p', '', 'Não consegui abrir as matérias. Feche e abra o programa.'));
    }
  }
  $('abe').hidden = true; // a tela mostra todas as abas ao abrir; esta depende do pacote
  mostraEstudar = (ligado) => {
    const mudou = $('abe').hidden === ligado;
    $('abe').hidden = !ligado;
    if (ligado && mudou) carregou = carrega();
    if (!ligado && !$('estudar').hidden) aba('f');
  };
  })();
