// DESENHOS QUE ENSINAM e a aula de matemática em passos. Arquivo montado por laboratorio/desenhos/juntar.py:
// mude lá e monte de novo.
//   desenho({ desenho: 'divisao', conta: '150/5' })  devolve o elemento pronto, ou null se a conta não cabe num desenho
//   aulaDeMatematica(lugar, 'divisao', aoSair)        abre a aula dentro de `lugar`
//   aulasDeMatematica()                               [{ id, nome, frase }]
var desenho = () => null;
var aulaDeMatematica = () => {};
var aulasDeMatematica = () => [];

(() => {
  // DESENHOS QUE ENSINAM: a base. Cada desenho é um arquivo que se registra aqui.
  //   Desenhos.faz(lugar, {desenho: 'divisao', a: 150, b: 5})
  // Quem calcula é este código, nunca a IA. Pedido estranho não vira desenho: volta { ok: false, aviso }.
  const Desenhos = (() => {
    const tipos = {};

    // ---------- números e texto ----------

    // "1.250,50", "150" e 150 viram número; o resto vira NaN
    const numero = (x) => {
      if (typeof x === 'number') return x;
      let t = String(x ?? '').trim().replace(/^R\$\s*/, '');
      if (t.includes(',')) t = t.replace(/\./g, '').replace(',', '.');
      else if (/^\d{1,3}(\.\d{3})+$/.test(t)) t = t.replace(/\./g, '');
      return /^-?\d+(\.\d+)?$/.test(t) ? +t : NaN;
    };
    const limpa = (n) => Math.round(n * 1e6) / 1e6; // 0,1 + 0,2 dá 0,3
    const escreve = (n) => limpa(n).toLocaleString('pt-BR', { maximumFractionDigits: 2 }).replace('-', '−');
    const vezes = (n, um, muitos) => `${escreve(n)} ${n === 1 ? um : muitos}`;

    // ---------- peças da tela ----------

    const el = (nome, classe, texto) => {
      const e = document.createElement(nome);
      if (classe) e.className = classe;
      if (texto !== undefined) e.textContent = texto;
      return e;
    };
    const botao = (texto, faz, classe = '') => {
      const b = el('button', `dz-b ${classe}`, texto);
      b.type = 'button';
      b.onclick = faz;
      return b;
    };
    const svg = (nome, dados = {}, texto) => {
      const e = document.createElementNS('http://www.w3.org/2000/svg', nome);
      for (const [k, v] of Object.entries(dados)) e.setAttribute(k, v);
      if (texto !== undefined) e.textContent = texto;
      return e;
    };
    // a letra do SVG fica do tamanho certo porque o quadro nasce com a largura de verdade do lugar
    const quadro = (mesa, altura, nome) => {
      const largura = Math.round(Math.min(640, Math.max(290, mesa.palco.clientWidth || 640)));
      const q = svg('svg', { viewBox: `0 0 ${largura} ${altura}`, role: 'img', 'aria-label': nome });
      q.style.maxWidth = `${largura}px`;
      mesa.palco.append(q);
      return { q, largura };
    };

    // ---------- som: só liga se a pessoa quiser ----------

    const som = (() => {
      let caixa = null;
      let ligado = false;
      const avisa = () => document.querySelectorAll('.dz-som').forEach(pinta);
      const pinta = (b) => {
        b.setAttribute('aria-pressed', ligado);
        b.textContent = ligado ? 'Som ligado' : 'Ligar som';
      };
      // nota: 0 é a mais grave; cada 1 sobe um degrau da escala
      const toca = (nota, quando = 0, dura = 0.18) => {
        if (!ligado) return;
        const escala = [0, 2, 4, 7, 9];
        const n = Math.max(0, Math.min(24, Math.round(nota)));
        const meio = 12 * Math.floor(n / 5) + escala[n % 5];
        const t = caixa.currentTime + quando;
        const fonte = caixa.createOscillator();
        const volume = caixa.createGain();
        fonte.type = 'triangle';
        fonte.frequency.value = 220 * 2 ** (meio / 12);
        volume.gain.setValueAtTime(0.0001, t);
        volume.gain.exponentialRampToValueAtTime(0.16, t + 0.012);
        volume.gain.exponentialRampToValueAtTime(0.0001, t + dura);
        fonte.connect(volume).connect(caixa.destination);
        fonte.start(t);
        fonte.stop(t + dura + 0.02);
      };
      const troca = () => {
        ligado = !ligado;
        if (ligado) {
          caixa ||= new AudioContext();
          caixa.resume();
          toca(5);
        }
        avisa();
      };
      const botaoDeSom = (ensina) => {
        const b = botao('', troca, 'dz-som');
        b.title = ensina;
        pinta(b);
        return b;
      };
      return { toca, botao: botaoDeSom, ligado: () => ligado };
    })();

    // ---------- o cartão do desenho ----------

    function mesa(lugar, titulo, somEnsina, aoTerminar) {
      const cartao = el('section', 'dz');
      const topo = el('div', 'dz-topo');
      topo.append(el('b', '', titulo));
      if (somEnsina) topo.append(som.botao(somEnsina));
      const palco = el('div', 'dz-palco');
      const fala = el('p', 'dz-fala');
      fala.setAttribute('aria-live', 'polite');
      const botoes = el('div', 'dz-bts');
      cartao.append(topo, palco, fala, botoes);
      lugar.append(cartao);
      let terminou = false;
      return {
        cartao,
        palco,
        diz: (texto) => (fala.textContent = texto),
        botoes: (...lista) => botoes.replaceChildren(...lista.filter(Boolean)),
        // a aula só libera o próximo passo depois que a pessoa mexeu
        acabou: () => {
          if (!terminou) aoTerminar?.();
          terminou = true;
        },
      };
    }

    // valida: devolve o pedido limpo ou lança Error com um aviso que dá para mostrar
    const registra = (nome, tipo) => (tipos[nome] = tipo);
    const valida = (pedido) => {
      const tipo = tipos[pedido?.desenho];
      if (!tipo) return { ok: false, aviso: 'Não tenho desenho para isso.' };
      try {
        return { ok: true, pedido: { ...pedido, ...tipo.valida(pedido) } };
      } catch (e) {
        return { ok: false, aviso: e.message };
      }
    };
    const faz = (lugar, pedido, aoTerminar) => {
      const r = valida(pedido);
      if (r.ok) {
        const tipo = tipos[pedido.desenho];
        tipo.faz(mesa(lugar, tipo.titulo(r.pedido), tipo.som, aoTerminar), r.pedido);
      }
      return r;
    };
    // TRAVA: a IA pequena às vezes copia um número do exemplo da instrução em vez do número da pessoa.
    // Todo número do pedido tem de estar na pergunta dela, em algarismo ou por extenso. Senão, sem desenho.
    const PALAVRAS = { um: 1, uma: 1, dois: 2, duas: 2, dobro: 2, metade: 2, meio: 2, meia: 2, tres: 3, triplo: 3, terco: 3, tercos: 3, quatro: 4, quarto: 4, quartos: 4, cinco: 5, quinto: 5, quintos: 5, seis: 6, sete: 7, oito: 8, nove: 9, dez: 10, cem: 100, mil: 1000 };
    const numerosDe = (texto) => (String(texto).match(/\d+(?:[.,]\d+)*/g) || []).map((n) => String(numero(n)));
    function daPergunta(pergunta, pedido) {
      const simples = String(pergunta).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
      const ditos = new Set([...numerosDe(simples), ...(simples.match(/[a-z]+/g) || []).filter((p) => p in PALAVRAS).map((p) => String(PALAVRAS[p]))]);
      if (pedido.desenho === 'porcentagem') ditos.add('100'); // "o que é 25%" é 25% de 100
      const usados = numerosDe(pedido.conta ?? [pedido.a, pedido.b, pedido.c, pedido.d].filter((n) => n !== undefined).join(' '));
      return usados.every((n) => ditos.has(n));
    }
    const exige = (certo, aviso) => {
      if (!certo) throw Error(aviso);
    };

    return { faz, valida, daPergunta, registra, tipos, exige, numero, limpa, escreve, vezes, el, botao, svg, quadro, som };
  })();

  // DIVISÃO: repartir. Até 60, com bolinhas. Acima disso, com fichas de 1.000, 100, 10 e 1:
  // trocar 1 ficha de 100 por 10 de 10 é o mesmo que "abaixar o número" na conta armada.
  (() => {
    const { registra, exige, numero, escreve, vezes, svg, quadro, botao, el, som } = Desenhos;
    const MAIS_BOLINHAS = 60;

    function valida(p) {
      const texto = String(p.conta ?? '').match(/^\s*([\d.,]+)\s*(?:÷|\/|:|dividido por)\s*([\d.,]+)/);
      const a = numero(texto ? texto[1] : p.a);
      const b = numero(texto ? texto[2] : p.b);
      exige(b !== 0, 'Não dá para repartir em 0 grupos.');
      exige(Number.isInteger(a) && Number.isInteger(b), 'Este desenho reparte só números inteiros.');
      exige(a >= 1 && a <= 9999, 'Este desenho vai de 1 até 9.999.');
      exige(b >= 1 && b <= 10, 'Este desenho reparte em até 10 grupos.');
      return { a, b };
    }

    // onde fica cada prato: { x, y, l, h }
    function pratos(b, largura, topo, h) {
      const porLinha = largura < 480 ? Math.min(b, b === 4 ? 2 : 3) : Math.min(b, 5);
      const linhas = Math.ceil(b / porLinha);
      const vao = 10;
      const l = Math.min(200, (largura - vao * (porLinha - 1)) / porLinha);
      const margem = (largura - l * porLinha - vao * (porLinha - 1)) / 2;
      const lista = Array.from({ length: b }, (_, i) => ({
        x: margem + (i % porLinha) * (l + vao),
        y: topo + Math.floor(i / porLinha) * (h + vao),
        l,
        h,
      }));
      return { lista, fim: topo + linhas * (h + vao) };
    }

    const desenhaPrato = (q, p, i) => {
      q.append(svg('rect', { x: p.x, y: p.y, width: p.l, height: p.h, rx: 16, class: 'dz-prato' }));
      q.append(svg('text', { x: p.x + 12, y: p.y + 20, class: 'dz-peq' }, `Grupo ${i + 1}`));
      const total = svg('text', { x: p.x + p.l - 12, y: p.y + 21, class: 'dz-tot', 'text-anchor': 'end' }, '0');
      q.append(total);
      return total;
    };

    // ---------- bolinhas ----------

    function bolinhas(mesa, { a, b }) {
      const cadaUm = Math.floor(a / b);
      const largura = Math.min(640, Math.max(290, mesa.palco.clientWidth || 640));
      const raio = 9;
      const passo = 23;
      const porLinha = Math.min(20, Math.floor(largura / passo));
      const alturaMonte = Math.ceil(a / porLinha) * passo + 26;
      // quantas bolinhas cabem lado a lado no prato, para saber a altura dele
      const cabem = Math.max(2, Math.floor((pratos(b, largura, 0, 0).lista[0].l - 16) / passo));
      const lugar = pratos(b, largura, alturaMonte + 8, 34 + Math.max(1, Math.ceil(cadaUm / cabem)) * passo);
      const { q } = quadro(mesa, lugar.fim, `${a} bolinhas repartidas em ${b} grupos`);
      const totais = lugar.lista.map((p, i) => desenhaPrato(q, p, i));
      const noMonte = svg('text', { x: 2, y: 14, class: 'dz-peq' });
      q.append(noMonte);
      const larguraMonte = Math.min(a, porLinha) * passo;
      const bolas = Array.from({ length: a }, (_, i) => {
        const c = svg('circle', { r: raio, class: 'dz-bola' });
        const x = (largura - larguraMonte) / 2 + (i % porLinha) * passo + passo / 2;
        const y = 26 + Math.floor(i / porLinha) * passo + raio;
        c.style.transform = `translate(${x}px,${y}px)`;
        q.append(c);
        return c;
      });
      let rodada = 0;
      let vez = 0;

      const mostraMonte = () => {
        const sobra = a - rodada * b;
        noMonte.textContent = sobra ? `No monte: ${sobra}` : 'O monte acabou';
      };
      // uma bolinha para cada grupo, da última do monte para a primeira
      function dar(atraso = 0) {
        for (let g = 0; g < b; g++) {
          const bola = bolas[a - 1 - (rodada * b + g)];
          const p = lugar.lista[g];
          bola.style.transitionDelay = `${atraso + g * 70}ms`;
          const x = p.x + 8 + (rodada % cabem) * passo + passo / 2;
          const y = p.y + 32 + Math.floor(rodada / cabem) * passo + raio;
          bola.style.transform = `translate(${x}px,${y}px)`;
          bola.classList.add('dada');
          som.toca(rodada + 3, (atraso + g * 70) / 1000); // cada rodada é uma nota: ouve-se quantas foram
        }
        rodada++;
        totais.forEach((t) => (t.textContent = rodada));
        mostraMonte();
      }
      function fim() {
        const sobra = a - cadaUm * b;
        bolas.slice(0, sobra).forEach((bola) => bola.classList.add('sobra'));
        if (sobra) som.toca(0, 0.5, 0.5);
        const conta = `${a} ÷ ${b} = ${cadaUm}`;
        mesa.diz(
          sobra
            ? `${conta}, e ${sobra === 1 ? 'sobra' : 'sobram'} ${sobra}. ${sobra === 1 ? 'Ela não dá' : 'Elas não dão'} para todos, então ${sobra === 1 ? 'fica' : 'ficam'} de fora.`
            : `Cada grupo ficou com ${cadaUm}. Então ${conta}.`,
        );
        mesa.botoes(botao('De novo', comeca));
        mesa.acabou();
      }
      const segue = () => {
        if (a - rodada * b < b) return fim();
        mesa.diz(`Rodada ${rodada}: cada grupo tem ${rodada}. No monte ainda tem ${a - rodada * b}.`);
      };
      function tudo() {
        const minha = ++vez;
        mesa.botoes();
        const anda = () => {
          if (minha !== vez || !mesa.cartao.isConnected) return;
          if (a - rodada * b < b) return fim();
          dar();
          segue();
          setTimeout(anda, 160 + b * 70);
        };
        anda();
      }
      function comeca() {
        vez++;
        rodada = 0;
        bolas.forEach((c, i) => {
          c.style.transitionDelay = '0ms';
          c.classList.remove('dada', 'sobra');
          const x = (largura - larguraMonte) / 2 + (i % porLinha) * passo + passo / 2;
          c.style.transform = `translate(${x}px,${26 + Math.floor(i / porLinha) * passo + raio}px)`;
        });
        totais.forEach((t) => (t.textContent = 0));
        mostraMonte();
        if (a < b) return fim();
        mesa.diz(`${vezes(a, 'bolinha', 'bolinhas')} para ${vezes(b, 'grupo', 'grupos')}. Dê uma para cada até não dar mais.`);
        mesa.botoes(
          botao('Dar 1 para cada', () => { dar(); segue(); }, 'dz-forte'),
          botao('Repartir tudo', tudo),
        );
      }
      comeca();
    }

    // ---------- fichas ----------

    const CASAS = [1000, 100, 10, 1];

    // os atos de quem reparte: { faz: 'troca' | 'da', casa, quantas, cada }
    function atos(a, b) {
      const lista = [];
      let tem = 0;
      CASAS.forEach((casa) => {
        tem += Math.floor(a / casa) % 10;
        const cada = Math.floor(tem / b);
        if (cada) lista.push({ faz: 'da', casa, cada });
        tem -= cada * b;
        if (tem && casa > 1) {
          lista.push({ faz: 'troca', casa, quantas: tem });
          tem *= 10;
        }
      });
      return lista;
    }

    function fichas(mesa, { a, b }) {
      const lista = atos(a, b);
      const casas = CASAS.filter((c) => c <= a);
      const monte = el('div', 'dz-monte');
      const grupos = el('div', 'dz-grupos');
      const conta = el('p', 'dz-conta');
      mesa.palco.append(conta, monte, grupos);
      let feito;
      let tem;
      let cada;

      const ficha = (casa, nova) => el('i', `dz-ficha c${casa}${nova ? ' nova' : ''}`, escreve(casa));
      function pinta(chegou = 0) {
        const dado = casas.reduce((s, c) => s + c * cada[c], 0);
        conta.textContent = `${escreve(a)} ÷ ${b} = ${feito === lista.length ? escreve(dado) : '?'}`;
        monte.replaceChildren(
          ...casas.filter((c) => tem[c]).map((c) => {
            const linha = el('div', 'dz-linha');
            linha.append(...Array.from({ length: tem[c] }, () => ficha(c, c === chegou)));
            return linha;
          }),
        );
        if (!monte.children.length) monte.append(el('span', 'dz-vazio', 'O monte acabou'));
        grupos.replaceChildren(
          ...Array.from({ length: b }, (_, i) => {
            const g = el('div', 'dz-grupo');
            const topo = el('div', 'dz-gtopo');
            topo.append(el('span', '', `Grupo ${i + 1}`), el('b', '', escreve(dado)));
            g.append(topo);
            for (const c of casas.filter((x) => cada[x])) {
              const linha = el('div', 'dz-linha');
              // muitas fichas viram uma só, com a conta do lado: no celular não cabe tudo
              const muitas = cada[c] > 5;
              linha.append(...Array.from({ length: muitas ? 1 : cada[c] }, () => ficha(c, -c === chegou)));
              if (muitas) linha.append(el('span', 'dz-x', `× ${cada[c]}`));
              g.append(linha);
            }
            return g;
          }),
        );
      }
      const nomeDo = (ato) => {
        if (!ato) return '';
        if (ato.faz === 'da') return `Dar ${ato.cada} de ${escreve(ato.casa)} para cada`;
        return `Trocar por fichas de ${escreve(ato.casa / 10)}`;
      };
      const porque = (ato) => {
        const n = tem[ato.casa];
        const cadaFicha = vezes(n, 'ficha', 'fichas');
        if (ato.faz === 'da') return `Tenho ${cadaFicha} de ${escreve(ato.casa)} para ${b} grupos. Dá ${ato.cada} para cada.`;
        return `${cada[ato.casa] ? (n === 1 ? 'Sobrou' : 'Sobraram') : 'Tenho'} ${cadaFicha} de ${escreve(ato.casa)}. Não dá para ${b} grupos. Então eu troco: 1 de ${escreve(ato.casa)} vale 10 de ${escreve(ato.casa / 10)}.`;
      };
      function passo() {
        const ato = lista[feito++];
        if (ato.faz === 'da') {
          tem[ato.casa] -= ato.cada * b;
          cada[ato.casa] += ato.cada;
          for (let g = 0; g < b; g++) som.toca(ato.cada + 3, g * 0.09);
          pinta(-ato.casa);
        } else {
          tem[ato.casa] -= ato.quantas;
          tem[ato.casa / 10] += ato.quantas * 10;
          pinta(ato.casa / 10);
        }
        mostra();
      }
      function mostra() {
        const ato = lista[feito];
        if (ato) {
          mesa.diz(porque(ato));
          mesa.botoes(botao(nomeDo(ato), passo, 'dz-forte'), feito > 0 && botao('De novo', comeca));
          return;
        }
        const sobra = a % b;
        const q = Math.floor(a / b);
        mesa.diz(`Cada grupo ficou com ${escreve(q)}. Então ${escreve(a)} ÷ ${b} = ${escreve(q)}${sobra ? `, e ${sobra === 1 ? 'sobra' : 'sobram'} ${sobra}` : ''}.`);
        mesa.botoes(botao('De novo', comeca));
        mesa.acabou();
      }
      function comeca() {
        feito = 0;
        tem = Object.fromEntries(CASAS.map((c) => [c, Math.floor(a / c) % 10]));
        cada = Object.fromEntries(CASAS.map((c) => [c, 0]));
        pinta();
        mostra();
      }
      comeca();
    }

    registra('divisao', {
      titulo: ({ a, b }) => `Repartir ${escreve(a)} em ${b}`,
      som: 'Cada rodada é uma nota. Dá para contar as rodadas de ouvido.',
      valida,
      faz: (mesa, p) => (p.a <= MAIS_BOLINHAS ? bolinhas : fichas)(mesa, p),
      resposta: ({ a, b }) => Math.floor(a / b),
    });
  })();

  // CONTA ARMADA que se escreve sozinha, um passo por toque: + − × ÷ com números inteiros.
  // Cada passo diz o que foi feito e acende os números usados. Voltar é só mostrar um passo a menos.
  (() => {
    const { registra, exige, numero, escreve, el, botao, som } = Desenhos;
    const SINAIS = { '+': '+', '-': '−', '−': '−', '–': '−', x: '×', X: '×', '*': '×', '×': '×', '/': '÷', ':': '÷', '÷': '÷' };

    function valida(p) {
      const m = String(p.conta ?? '').match(/^\s*([\d.,]+)\s*([-+−–xX*×/:÷])\s*([\d.,]+)\s*(?:=.*)?$/);
      exige(m, 'Este desenho arma uma conta de cada vez, com dois números.');
      const [a, op, b] = [numero(m[1]), SINAIS[m[2]], numero(m[3])];
      exige(Number.isInteger(a) && Number.isInteger(b), 'Este desenho arma só números inteiros.');
      exige(a <= 99999 && b <= 99999, 'Este desenho vai até 99.999.');
      exige(op !== '−' || a >= b, 'O número de cima precisa ser o maior.');
      exige(op !== '×' || String(Math.min(a, b)).length <= 2, 'Este desenho multiplica por até 99.');
      exige(op !== '÷' || b > 0, 'Não dá para dividir por 0.');
      exige(op !== '÷' || b <= 99, 'Este desenho divide por até 99.');
      // na multiplicação, o menor vai embaixo: menos linhas
      return op === '×' && b > a ? { a: b, b: a, op } : { a, b, op };
    }

    const digitos = (n) => String(n).split('').map(Number);
    // casa(n, 0) é a das unidades
    const casa = (n, i) => Math.floor(n / 10 ** i) % 10;
    const tamanho = (n) => String(n).length;

    // Um passo: { fala, poe: [{ l, c, t, jeito }], acende: ['l,c'], traco: [{ l, de, ate }] }
    // l = linha, c = coluna. A linha 0 é a dos números pequenos ("vai 1").

    function escreveNumero(n, linha, direita, jeito) {
      const d = digitos(n);
      return d.map((t, i) => ({ l: linha, c: direita - d.length + 1 + i, t, jeito }));
    }

    function soma({ a, b }) {
      const direita = Math.max(tamanho(a), tamanho(b)) + 1;
      const passos = [{
        fala: 'Um número embaixo do outro, encostados na direita: unidade embaixo de unidade.',
        poe: [...escreveNumero(a, 1, direita), ...escreveNumero(b, 2, direita), { l: 2, c: 0, t: '+' }],
        traco: [{ l: 2, de: 0, ate: direita }],
      }];
      let vai = 0;
      const casas = Math.max(tamanho(a), tamanho(b));
      for (let i = 0; i < casas; i++) {
        const c = direita - i;
        const [x, y] = [casa(a, i), casa(b, i)];
        const total = x + y + vai;
        const partes = [...(vai ? [vai] : []), ...(i < tamanho(a) ? [x] : []), ...(i < tamanho(b) ? [y] : [])];
        const conta = partes.join(' + ');
        const ultimo = i === casas - 1;
        const sobe = total > 9 && !ultimo;
        passos.push({
          fala: `${conta}${partes.length > 1 ? ` = ${total}` : ''}. ` + (sobe ? `Escrevo o ${total % 10} e o 1 vai para a coluna do lado: são 10, e 10 daqui valem 1 de lá.` : `Escrevo ${total}.`),
          poe: [
            ...(ultimo ? escreveNumero(total, 3, c, 'res') : [{ l: 3, c, t: total % 10, jeito: 'res' }]),
            ...(sobe ? [{ l: 0, c: c - 1, t: 1, jeito: 'peq' }] : []),
          ],
          acende: [`0,${c}`, `1,${c}`, `2,${c}`],
        });
        vai = total > 9 ? 1 : 0;
      }
      passos.push({ fala: `Pronto: ${escreve(a)} + ${escreve(b)} = ${escreve(a + b)}.`, poe: [] });
      return passos;
    }

    function tira({ a, b }) {
      const direita = tamanho(a) + 1;
      const cima = digitos(a).reverse();
      const passos = [{
        fala: 'O maior em cima, o menor embaixo, encostados na direita.',
        poe: [...escreveNumero(a, 1, direita), ...escreveNumero(b, 2, direita), { l: 2, c: 0, t: '−' }],
        traco: [{ l: 2, de: 0, ate: direita }],
      }];
      const mudou = new Set();
      const riscado = (i) => ({ l: 1, c: direita - i, t: casa(a, i), jeito: 'risco' });
      const novo = (i) => ({ l: 0, c: direita - i, t: cima[i], jeito: 'peq' });
      for (let i = 0; i < cima.length; i++) {
        const y = casa(b, i);
        const tem = i < tamanho(b);
        if (cima[i] < y) {
          // pega 1 da coluna do lado; se ela é 0, vai mais longe
          let j = i + 1;
          while (cima[j] === 0) j++;
          const antes = cima[i];
          cima[j]--;
          for (let k = j - 1; k > i; k--) cima[k] = 9;
          cima[i] += 10;
          const mexidas = Array.from({ length: j - i + 1 }, (_, k) => i + k);
          mexidas.forEach((k) => mudou.add(k));
          passos.push({
            fala: `De ${antes} não dá para tirar ${y}. Pego 1 emprestado ${j === i + 1 ? 'da coluna do lado' : 'mais à esquerda, porque do lado tem 0'}. Ele vale 10 aqui: fica ${cima[i]}.`,
            poe: mexidas.flatMap((k) => [riscado(k), novo(k)]),
            acende: [`1,${direita - i}`, `2,${direita - i}`],
          });
        }
        const r = cima[i] - (tem ? y : 0);
        const resto = Math.floor((a - b) / 10 ** i);
        if (!resto && i > 0) continue; // zero à esquerda não se escreve
        passos.push({
          fala: tem ? `${cima[i]} − ${y} = ${r}. Escrevo ${r}.` : `Não tem nada para tirar. Desço o ${r}.`,
          poe: [{ l: 3, c: direita - i, t: r, jeito: 'res' }],
          acende: [mudou.has(i) ? `0,${direita - i}` : `1,${direita - i}`, `2,${direita - i}`],
        });
      }
      passos.push({ fala: `Pronto: ${escreve(a)} − ${escreve(b)} = ${escreve(a - b)}. Confira somando: ${escreve(a - b)} + ${escreve(b)} = ${escreve(a)}.`, poe: [] });
      return passos;
    }

    function multiplica({ a, b }) {
      const direita = Math.max(tamanho(a * b), tamanho(a), tamanho(b)) + 1;
      const passos = [{
        fala: 'O maior em cima. Multiplico cada número de cima pelo de baixo, da direita para a esquerda.',
        poe: [...escreveNumero(a, 1, direita), ...escreveNumero(b, 2, direita), { l: 2, c: 0, t: '×' }],
        traco: [{ l: 2, de: 0, ate: direita }],
      }];
      const linhas = tamanho(b);
      for (let j = 0; j < linhas; j++) {
        const y = casa(b, j);
        const jeito = linhas === 1 ? 'res' : '';
        let vai = 0;
        if (j) {
          passos.push({
            fala: `Agora o ${y}. Ele está na coluna das dezenas: vale ${y}0. Por isso começo com um 0.`,
            poe: [{ l: 4, c: direita, t: 0 }],
            acende: [`2,${direita - 1}`, `4,${direita}`],
            apaga: 0,
          });
        }
        for (let i = 0; i < tamanho(a); i++) {
          const x = casa(a, i);
          const total = x * y + vai;
          const ultimo = i === tamanho(a) - 1;
          const c = direita - i - j;
          const sobe = total > 9 && !ultimo;
          passos.push({
            fala: `${y} × ${x} = ${x * y}${vai ? `, mais ${vai} que subiu: ${total}` : ''}. ` + (sobe ? `Escrevo ${total % 10} e sobe ${Math.floor(total / 10)}.` : `Escrevo ${total}.`),
            poe: [
              ...(ultimo ? escreveNumero(total, 3 + j, c, jeito) : [{ l: 3 + j, c, t: total % 10, jeito }]),
              ...(sobe ? [{ l: 0, c: direita - i - 1, t: Math.floor(total / 10), jeito: 'peq' }] : []),
            ],
            acende: [`1,${direita - i}`, `2,${direita - j}`, ...(vai ? [`0,${direita - i}`] : [])],
          });
          vai = sobe ? Math.floor(total / 10) : 0;
        }
      }
      if (linhas > 1) {
        passos.push({
          fala: `Falta juntar as duas linhas: ${escreve(a * casa(b, 0))} + ${escreve(a * casa(b, 1) * 10)} = ${escreve(a * b)}.`,
          poe: [{ l: 4, c: 0, t: '+' }, ...escreveNumero(a * b, 5, direita, 'res')],
          traco: [{ l: 4, de: 0, ate: direita }],
        });
      }
      passos.push({ fala: `Pronto: ${escreve(a)} × ${escreve(b)} = ${escreve(a * b)}.`, poe: [] });
      return passos;
    }

    function divide({ a, b }) {
      const d = digitos(a);
      const chave = d.length; // coluna do traço em pé
      const passos = [{
        fala: `O ${escreve(a)} é o que vou repartir. O ${b} é em quantos grupos.`,
        poe: [...escreveNumero(a, 1, d.length - 1), ...escreveNumero(b, 1, chave + tamanho(b), 'chave')],
        traco: [{ l: 1, de: chave + 1, ate: chave + Math.max(tamanho(b), tamanho(Math.floor(a / b))), chave: true }],
      }];
      let resto = 0;
      let i = 0;
      let linha = 1;
      let q = 0;
      // pega da esquerda até dar pelo menos 1 para cada
      do resto = resto * 10 + d[i++];
      while (resto < b && i < d.length);
      passos.push({
        fala: (i > 1 ? `${escreve(Math.floor(resto / 10))} não dá para ${b}. Pego mais um número: ${resto}. ` : `Começo pela esquerda: ${resto}. `) + `Quantas vezes o ${b} cabe em ${resto}?`,
        poe: [],
        acende: Array.from({ length: i }, (_, k) => `1,${k}`),
        tabuada: true,
      });
      for (;;) {
        const v = Math.floor(resto / b);
        const direita = i - 1;
        const deQuem = Array.from({ length: tamanho(resto) }, (_, k) => `${linha},${direita - k}`);
        passos.push({
          fala: v ? `Cabe ${v} ${v === 1 ? 'vez' : 'vezes'}, porque ${v} × ${b} = ${v * b}. Escrevo ${v} embaixo da chave.` : `O ${b} não cabe em ${resto}. Cabe 0 vez. Escrevo o 0: ele segura o lugar.`,
          poe: [{ l: 2, c: chave + 1 + q, t: v, jeito: 'res' }],
          acende: deQuem,
          tabuada: true,
        });
        q++;
        const sobra = resto - v * b;
        if (v) {
          passos.push({
            fala: `Tiro o que já reparti: ${resto} − ${v * b} = ${sobra}.`,
            poe: [
              ...escreveNumero(v * b, linha + 1, direita),
              { l: linha + 1, c: direita - tamanho(v * b), t: '−', jeito: 'peq' },
              ...escreveNumero(sobra, linha + 2, direita),
            ],
            traco: [{ l: linha + 1, de: direita - tamanho(v * b) + 1, ate: direita }],
            acende: deQuem,
          });
          linha += 2;
        }
        if (i >= d.length) {
          resto = sobra;
          break;
        }
        resto = sobra * 10 + d[i];
        passos.push({
          fala: `Desço o ${d[i]}. ${sobra ? `Junto do ${sobra}, vira ${resto}` : `Fica ${resto}`}. Quantas vezes o ${b} cabe em ${resto}?`,
          poe: [{ l: linha, c: i, t: d[i], jeito: 'desce' }],
          acende: [`1,${i}`, `${linha},${i}`],
          tabuada: true,
        });
        i++;
      }
      const total = Math.floor(a / b);
      passos.push({
        fala: `Pronto: ${escreve(a)} ÷ ${b} = ${escreve(total)}${resto ? `, e sobra ${resto}` : ''}. Confira: ${escreve(total)} × ${b}${resto ? ` + ${resto}` : ''} = ${escreve(a)}.`,
        poe: [],
      });
      return passos;
    }

    const FAZ = { '+': soma, '−': tira, '×': multiplica, '÷': divide };

    function faz(mesa, p) {
      const passos = FAZ[p.op](p);
      const papel = el('div', 'dz-papel');
      const tabuada = el('p', 'dz-tabuada');
      mesa.palco.append(papel, tabuada);
      const tudo = passos.flatMap((x) => [...x.poe, ...(x.traco || []).flatMap((t) => [{ l: t.l, c: t.de }, { l: t.l, c: t.ate }])]);
      const menorColuna = Math.min(...tudo.map((x) => x.c)); // o "−" da divisão pode ficar antes da coluna 0
      const linhas = Math.max(...tudo.map((x) => x.l)) + 1;
      const colunas = Math.max(...tudo.map((x) => x.c)) - menorColuna + 1;
      papel.style.gridTemplate = `repeat(${linhas}, 34px) / repeat(${colunas}, 26px)`;
      let feito = 0;
      let comTabuada = false;

      function mostra() {
        const agora = passos[feito];
        const celulas = new Map();
        passos.slice(0, feito + 1).forEach((passo, k) => {
          if (passo.apaga !== undefined) for (const c of [...celulas.keys()]) if (c.startsWith(`${passo.apaga},`)) celulas.delete(c);
          for (const x of passo.poe) celulas.set(`${x.l},${x.c}`, { ...x, nova: k === feito && k > 0 });
        });
        papel.replaceChildren();
        const poe = (e, l, c) => {
          e.style.gridArea = `${l + 1} / ${c - menorColuna + 1}`;
          papel.append(e);
        };
        for (const [onde, x] of celulas) {
          const aceso = agora.acende?.includes(onde);
          poe(el('span', `dz-n ${x.jeito || ''}${x.nova ? ' nova' : ''}${aceso ? ' aceso' : ''}`, x.t), x.l, x.c);
        }
        for (const t of passos.slice(0, feito + 1).flatMap((x) => x.traco || [])) {
          const risco = el('i', `dz-traco${t.chave ? ' chave' : ''}`);
          poe(risco, t.l, t.de);
          risco.style.gridColumnEnd = t.ate - menorColuna + 2;
        }
        papel.setAttribute('aria-label', `Conta armada, passo ${feito + 1} de ${passos.length}`);
        tabuada.hidden = !(comTabuada && p.op === '÷');
        tabuada.textContent = `Tabuada do ${p.b}: ${Array.from({ length: 9 }, (_, i) => (i + 1) * p.b).join(', ')}`;
        mesa.diz(agora.fala);
        const fim = feito === passos.length - 1;
        mesa.botoes(
          !fim && botao('Próximo passo', () => { feito++; som.toca(5); mostra(); }, 'dz-forte'),
          feito > 0 && !fim && botao('Voltar', () => { feito--; mostra(); }),
          p.op === '÷' && !comTabuada && agora.tabuada && botao(`Ver a tabuada do ${p.b}`, () => { comTabuada = true; mostra(); }),
          fim && botao('De novo', () => { feito = 0; mostra(); }),
        );
        if (fim) mesa.acabou();
      }
      mostra();
    }

    const RESPOSTA = { '+': (a, b) => a + b, '−': (a, b) => a - b, '×': (a, b) => a * b, '÷': (a, b) => Math.floor(a / b) };
    registra('conta', {
      titulo: ({ a, b, op }) => `Conta armada: ${escreve(a)} ${op} ${escreve(b)}`,
      valida,
      faz,
      resposta: ({ a, b, op }) => RESPOSTA[op](a, b),
      passos: (p) => FAZ[p.op](p), // para o teste conferir o que foi escrito
    });
  })();

  // FRAÇÃO: uma barra cortada em partes iguais. Arrasta-se para pintar.
  //   { a: 3, b: 4 } mostra 3/4   |  com c e d, compara com c/d  |  fazer: true começa vazia: "Pinte 3/4"
  (() => {
    const { registra, exige, numero, escreve, el, botao, som } = Desenhos;

    function valida(p) {
      const lidas = [...String(p.conta ?? '').matchAll(/(\d+)\s*\/\s*(\d+)/g)];
      const [a, b] = lidas[0] ? [+lidas[0][1], +lidas[0][2]] : [numero(p.a), numero(p.b)];
      const segunda = lidas[1] ? [+lidas[1][1], +lidas[1][2]] : p.c && p.d ? [numero(p.c), numero(p.d)] : null;
      for (const [cima, baixo] of segunda ? [[a, b], segunda] : [[a, b]]) {
        exige(baixo !== 0, 'Não dá para cortar em 0 partes.');
        exige(Number.isInteger(cima) && Number.isInteger(baixo) && cima >= 0, 'A fração precisa de números inteiros.');
        exige(baixo <= 20, 'Este desenho corta em até 20 partes.');
        exige(cima <= baixo * 3, 'Este desenho mostra até 3 inteiros.');
      }
      return { a, b, c: segunda?.[0], d: segunda?.[1], fazer: p.fazer === true };
    }

    const comum = (x, y) => (y ? comum(y, x % y) : x);
    const PARTES = { 2: ['metade', 'metades'], 3: ['terço', 'terços'], 4: ['quarto', 'quartos'], 5: ['quinto', 'quintos'], 6: ['sexto', 'sextos'], 7: ['sétimo', 'sétimos'], 8: ['oitavo', 'oitavos'], 9: ['nono', 'nonos'], 10: ['décimo', 'décimos'] };
    const emPalavras = (a, b) => {
      if (b === 1) return `${a} ${a === 1 ? 'inteiro' : 'inteiros'}`;
      const nome = PARTES[b] || [`parte de ${b}`, `partes de ${b}`];
      return `${a} ${nome[a === 1 ? 0 : 1]}`;
    };

    // uma barra: cada inteiro é um retângulo cortado em `partes`
    function barra(aoMudar) {
      const linha = el('div', 'dz-frac');
      const escrita = el('div', 'dz-fr');
      const cima = el('b');
      const baixo = el('b');
      escrita.append(cima, baixo);
      const inteiros = el('div', 'dz-inteiros');
      linha.append(escrita, inteiros);
      const e = { pintadas: 0, partes: 1, inteiros: 1 };
      const pinta = () => {
        cima.textContent = e.pintadas;
        baixo.textContent = e.partes;
        inteiros.replaceChildren(
          ...Array.from({ length: e.inteiros }, (_, k) => {
            const um = el('div', 'dz-inteiro');
            um.append(...Array.from({ length: e.partes }, (_, i) => el('i', k * e.partes + i < e.pintadas ? 'cheia' : '')));
            return um;
          }),
        );
        if (aoMudar) {
          inteiros.setAttribute('aria-valuenow', e.pintadas);
          inteiros.setAttribute('aria-valuetext', `${e.pintadas} de ${e.partes}`);
          inteiros.setAttribute('aria-valuemax', e.partes * e.inteiros);
        }
      };
      if (aoMudar) {
        const vai = (n) => {
          const novo = Math.max(0, Math.min(e.partes * e.inteiros, n));
          if (novo === e.pintadas) return;
          e.pintadas = novo;
          pinta();
          aoMudar(e);
        };
        Object.assign(inteiros, { tabIndex: 0 });
        inteiros.setAttribute('role', 'slider');
        inteiros.setAttribute('aria-label', 'Partes pintadas');
        inteiros.setAttribute('aria-valuemin', 0);
        inteiros.classList.add('puxa');
        const pega = (ev) => {
          const alvo = [...inteiros.children].findIndex((x) => ev.clientX <= x.getBoundingClientRect().right + 4);
          const k = alvo < 0 ? inteiros.children.length - 1 : alvo;
          const r = inteiros.children[k].getBoundingClientRect();
          const parte = Math.ceil(((ev.clientX - r.left) / r.width) * e.partes - 0.15);
          vai(k * e.partes + Math.max(0, Math.min(e.partes, parte)));
        };
        inteiros.onpointerdown = (ev) => {
          inteiros.setPointerCapture(ev.pointerId);
          pega(ev);
        };
        inteiros.onpointermove = (ev) => ev.buttons && pega(ev);
        inteiros.onkeydown = (ev) => {
          const anda = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[ev.key];
          if (!anda) return;
          ev.preventDefault();
          vai(e.pintadas + anda);
        };
      }
      return { linha, e, pinta };
    }

    function compara(mesa, { a, b, c, d }) {
      const inteiros = Math.max(1, Math.ceil(a / b), Math.ceil(c / d));
      for (const [cima, baixo] of [[a, b], [c, d]]) {
        const x = barra();
        Object.assign(x.e, { pintadas: cima, partes: baixo, inteiros });
        x.pinta();
        mesa.palco.append(x.linha);
      }
      const dif = a * d - c * b; // compara sem dividir: não há arredondamento
      const [um, dois] = [`${a}/${b}`, `${c}/${d}`];
      mesa.diz(
        dif === 0
          ? `As duas pintam o mesmo tanto. ${um} e ${dois} são iguais.`
          : `${dif > 0 ? um : dois} pinta mais. É a maior.` + (a === c ? ' Quanto mais partes você corta, menor fica cada uma.' : ''),
      );
      mesa.acabou();
    }

    function faz(mesa, p) {
      if (p.d) return compara(mesa, p);
      let certo = false;
      const x = barra(() => {
        som.toca(x.e.pintadas + 3);
        mostra();
      });
      Object.assign(x.e, { pintadas: p.fazer ? 0 : p.a, partes: p.b, inteiros: Math.max(1, Math.ceil(p.a / p.b)) });
      mesa.palco.append(x.linha);
      if (!p.fazer) mesa.palco.append(el('p', 'dz-dica', 'Arraste o dedo ou o mouse na barra.'));

      const corta = (partes, pintadas) => {
        Object.assign(x.e, { partes, pintadas });
        x.pinta();
        mostra(true);
        mesa.acabou();
      };
      function mostra(cortou) {
        const { pintadas, partes, inteiros } = x.e;
        if (p.fazer) {
          mesa.diz(certo ? `Isso: ${p.a} de ${p.b} partes. É ${p.a}/${p.b}.` : `Pinte ${p.a}/${p.b}: são ${emPalavras(p.a, p.b)}.`);
          mesa.botoes(
            !certo && botao('Conferir', () => {
              certo = pintadas === p.a;
              mostra();
              if (certo) return mesa.acabou();
              const falta = p.a - pintadas;
              mesa.diz(`Ainda não. Você pintou ${pintadas}. ${falta > 0 ? 'Faltam partes' : 'Passou'}: o número de cima diz quantas pintar.`);
            }, 'dz-forte'),
          );
          return;
        }
        const f = comum(pintadas, partes);
        const menor = f > 1 && pintadas ? ` É o mesmo que ${pintadas / f}/${partes / f}.` : '';
        const total = pintadas && pintadas % partes === 0 ? ` É ${pintadas === partes ? 'o inteiro' : `${pintadas / partes} inteiros`}.` : menor;
        mesa.diz(
          (cortou ? 'A parte pintada não mudou de tamanho. ' : '') +
            `Cortei ${inteiros > 1 ? 'cada inteiro' : 'o inteiro'} em ${partes} partes iguais e pintei ${escreve(pintadas)}: ${pintadas}/${partes}.${total}`,
        );
        mesa.botoes(
          partes * 2 <= 20 && botao('Cortar cada parte em 2', () => corta(partes * 2, pintadas * 2)),
          (partes !== p.b || pintadas !== p.a) && botao('De novo', () => { Object.assign(x.e, { partes: p.b, pintadas: p.a }); x.pinta(); mostra(); }),
        );
        if (pintadas !== p.a) mesa.acabou();
      }
      x.pinta();
      mostra();
    }

    registra('fracao', {
      titulo: (p) => (p.d ? `${p.a}/${p.b} ou ${p.c}/${p.d}: qual é maior?` : p.fazer ? `Pinte ${p.a}/${p.b}` : `A fração ${p.a}/${p.b}`),
      som: 'Cada parte a mais sobe uma nota.',
      valida,
      faz,
      resposta: ({ a, b, c, d }) => (d ? Math.sign(a * d - c * b) : a / b),
    });
  })();

  // PORCENTAGEM: 100 quadradinhos. Pintar 15 é pegar 15%. { a: 15, b: 80 } = 15% de 80.
  (() => {
    const { registra, exige, numero, limpa, escreve, el, botao, som } = Desenhos;

    function valida(p) {
      const m = String(p.conta ?? '').match(/([\d.,]+)\s*(?:%|por cento)\s*(?:de|em)?\s*(?:R\$\s*)?([\d.,]+)?/i);
      const a = numero(m ? m[1] : p.a);
      const b = numero(m?.[2] ?? p.b ?? 100);
      exige(a >= 0 && a <= 100, 'Este desenho vai de 0% até 100%.');
      exige(Number.isInteger(a), 'Este desenho pinta quadradinhos inteiros.');
      exige(b > 0 && b <= 1e6, 'Este desenho precisa de um total maior que 0.');
      return { a, b, dinheiro: p.dinheiro === true || /R\$/.test(p.conta || ''), fazer: p.fazer === true };
    }

    function faz(mesa, p) {
      const valor = (n) => {
        if (p.dinheiro) return `R$ ${limpa(n).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
        return escreve(n);
      };
      const parte = (n) => limpa((p.b * n) / 100);
      let pintados = p.fazer ? 0 : p.a;
      let certo = false;
      const lado = el('div', 'dz-lado');
      const grade = el('div', 'dz-cem puxa');
      grade.tabIndex = 0;
      grade.setAttribute('role', 'slider');
      grade.setAttribute('aria-label', 'Quadradinhos pintados');
      grade.setAttribute('aria-valuemin', 0);
      grade.setAttribute('aria-valuemax', 100);
      const quadros = Array.from({ length: 100 }, () => el('i'));
      grade.append(...quadros);
      const conta = el('div', 'dz-contas');
      lado.append(grade, conta);
      mesa.palco.append(lado);

      const linha = (nome, quanto, jeito = '') => {
        const l = el('p', jeito);
        l.append(el('span', '', nome), el('b', '', quanto));
        return l;
      };
      function pinta() {
        const dezenas = Math.floor(pintados / 10) * 10;
        quadros.forEach((q, i) => (q.className = i < dezenas ? 'cheia' : i < pintados ? 'cheia resto' : ''));
        grade.setAttribute('aria-valuenow', pintados);
        grade.setAttribute('aria-valuetext', `${pintados}%`);
        conta.replaceChildren(
          ...[
            linha('Tudo (100%)', valor(p.b)),
            linha('1 quadradinho (1%)', valor(parte(1))),
            dezenas && pintados % 10 ? linha(`${dezenas}%`, valor(parte(dezenas)), 'dez') : null,
            dezenas && pintados % 10 ? linha(`+ ${pintados % 10}%`, valor(parte(pintados % 10)), 'um') : null,
            !p.fazer || certo ? linha(`${pintados}%`, valor(parte(pintados)), 'total') : null,
          ].filter(Boolean),
        );
      }
      function vai(n) {
        const novo = Math.max(0, Math.min(100, n));
        if (certo || novo === pintados) return;
        pintados = novo;
        if (pintados % 5 === 0) som.toca(pintados / 5);
        pinta();
        mostra();
        if (!p.fazer) mesa.acabou();
      }
      // no centavo quebrado o valor aparece arredondado: diz que é "mais ou menos"
      const exato = (n) => limpa(n * 100) % 1 === 0;
      function mostra() {
        if (p.fazer) {
          mesa.diz(certo ? `Isso. ${p.a}% de ${valor(p.b)} é ${valor(parte(p.a))}.` : `Pinte ${p.a}%. Cada fileira tem 10 quadradinhos.`);
          mesa.botoes(
            !certo && botao('Conferir', () => {
              certo = pintados === p.a;
              pinta();
              mostra();
              if (certo) return mesa.acabou();
              mesa.diz(`Ainda não. Você pintou ${pintados} de 100, que é ${pintados}%. Eu pedi ${p.a}%.`);
            }, 'dz-forte'),
          );
          return;
        }
        mesa.diz(`${pintados}% é ${pintados} de cada 100. De ${valor(p.b)}, ${exato(parte(pintados)) ? 'dá' : 'dá mais ou menos'} ${valor(parte(pintados))}.`);
        mesa.botoes(
          ...[[50, 'metade'], [25, 'metade da metade'], [10, 'uma fileira']].map(([n, nome]) => botao(`${n}%: ${nome}`, () => vai(n))),
          pintados !== p.a && botao(`Voltar para ${p.a}%`, () => vai(p.a)),
        );
      }
      const pega = (ev) => {
        const r = grade.getBoundingClientRect();
        const [x, y] = [(ev.clientX - r.left) / r.width, (ev.clientY - r.top) / r.height];
        const fileira = Math.max(0, Math.min(9, Math.floor(y * 10)));
        vai(fileira * 10 + Math.max(0, Math.min(10, Math.ceil(x * 10 - 0.1))));
      };
      grade.onpointerdown = (ev) => {
        grade.setPointerCapture(ev.pointerId);
        pega(ev);
      };
      grade.onpointermove = (ev) => ev.buttons && pega(ev);
      grade.onkeydown = (ev) => {
        const anda = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: 10, ArrowUp: -10 }[ev.key];
        if (!anda) return;
        ev.preventDefault();
        vai(pintados + anda);
      };
      pinta();
      mostra();
    }

    registra('porcentagem', {
      titulo: (p) => (p.fazer ? `Pinte ${p.a}%` : `${p.a}% de ${p.dinheiro ? 'R$ ' : ''}${escreve(p.b)}`),
      som: 'Quanto mais você pinta, mais agudo fica.',
      valida,
      faz,
      resposta: ({ a, b }) => limpa((a * b) / 100),
    });
  })();

  // EQUAÇÃO DO 1º GRAU: uma balança. O saco esconde o x. O que se faz de um lado se faz do outro.
  //   { conta: '2x+3=11' }. Número negativo é balão: puxa o prato para cima.
  (() => {
    const { registra, exige, limpa, escreve, vezes, svg, quadro, el, botao, som } = Desenhos;

    // '2x + 3' -> { x: 2, n: 3 }
    function lado(texto, letra) {
      const partes = texto.match(/[+-]?[^+-]+/g) || [];
      exige(partes.length && partes.join('') === texto, 'Não entendi essa equação.');
      const soma = { x: 0, n: 0 };
      for (const p of partes) {
        const m = p.match(/^([+-]?)(\d+(?:[.,]\d+)?)?\*?([a-z])?$/);
        exige(m && (m[2] || m[3]) && (!m[3] || m[3] === letra), 'A balança mostra equações como 2x + 3 = 11.');
        const v = (m[1] === '-' ? -1 : 1) * (m[2] ? +m[2].replace(',', '.') : 1);
        soma[m[3] ? 'x' : 'n'] += v;
      }
      return soma;
    }

    function valida(p) {
      const texto = String(p.conta ?? '').toLowerCase().replace(/\s/g, '').replace(/[−–]/g, '-').replace(/[·×]/g, '*');
      const lados = texto.split('=');
      const letra = texto.match(/[a-z]/)?.[0];
      exige(lados.length === 2 && letra, 'A balança precisa de uma equação com x e um sinal de igual.');
      const [e, d] = lados.map((l) => lado(l, letra));
      exige(e.x !== d.x, 'Nesta equação o x some. A balança não ajuda.');
      exige(Math.min(e.x, d.x) >= 0 && Math.max(e.x, d.x) <= 10, 'A balança mostra de 0 a 10 sacos de cada lado.');
      exige([e.x, d.x, e.n, d.n].every(Number.isInteger), 'A balança usa só números inteiros.');
      exige([e.n, d.n].every((n) => Math.abs(n) <= 99), 'A balança mostra números até 99.');
      return { e, d, letra, valor: limpa((d.n - e.n) / (e.x - d.x)) };
    }

    const escreveLado = ({ x, n }, letra) => {
      const partes = [];
      if (x) partes.push(`${x === 1 ? '' : escreve(x)}${letra}`);
      if (n || !x) partes.push(partes.length ? `${n < 0 ? '−' : '+'} ${escreve(Math.abs(n))}` : escreve(n));
      return partes.join(' ');
    };

    // as peças de um lado: sacos e pesos (ou balões) de 10 e de 1
    function pecas({ x, n }) {
      const m = Math.abs(n);
      const tipo = n < 0 ? 'balao' : 'peso';
      if (!Number.isInteger(m)) return [...Array(x).fill(['saco', '?']), [tipo, m]];
      return [...Array(x).fill(['saco', '?']), ...Array(Math.floor(m / 10)).fill([tipo, 10]), ...Array(m % 10).fill([tipo, 1])];
    }

    function faz(mesa, p) {
      // a altura segue o prato mais cheio do caminho todo, para o desenho não pular
      const larguraDoLugar = Math.min(640, Math.max(290, mesa.palco.clientWidth || 640));
      const meia = larguraDoLugar / 4 - 6;
      const numeros = [p.e.n, p.d.n, p.e.n - p.d.n, p.d.n - p.e.n];
      const maisPecas = Math.max(p.e.x, p.d.x) + Math.max(...numeros.map((n) => pecas({ x: 0, n }).length));
      const T = larguraDoLugar < 480 || maisPecas > 14 ? 22 : 27;
      const cabem = Math.floor((meia * 2) / (T + 3));
      const ALTO = Math.ceil(maisPecas / cabem) * (T + 3) + 96;
      const { q, largura } = quadro(mesa, ALTO, `Balança com ${escreveLado(p.e, p.letra)} de um lado e ${escreveLado(p.d, p.letra)} do outro`);
      const historia = el('div', 'dz-hist');
      mesa.palco.append(historia);
      const meio = largura / 2;
      const braco = largura / 4 + 8;
      const chao = ALTO - 14;
      q.append(
        svg('path', { d: `M${meio - 34} ${chao}h68M${meio} ${chao}V${chao - 42}`, class: 'dz-ferro' }),
        svg('circle', { cx: meio, cy: chao - 42, r: 6, class: 'dz-eixo' }),
      );
      const viga = svg('path', { d: `M${-braco} 0H${braco}`, class: 'dz-ferro viga' });
      const pratos = [svg('g', { class: 'dz-pr' }), svg('g', { class: 'dz-pr' })];
      q.append(viga, ...pratos);

      let e;
      let d;
      let antes; // para desfazer quando a pessoa mexe de um lado só
      let linhas;

      const peso = (l) => l.x * p.valor + l.n;
      function pintaPrato(g, l) {
        const lista = pecas(l);
        g.replaceChildren(svg('path', { d: `M${-meia} 0H${meia}`, class: 'dz-ferro' }));
        lista.forEach(([tipo, valor], i) => {
          const linha = Math.floor(i / cabem);
          const nesta = Math.min(cabem, lista.length - linha * cabem);
          const x = (i % cabem - nesta / 2) * (T + 3) + 1.5;
          const y = -(linha + 1) * (T + 3) - 1;
          const peca = svg('g', { class: `dz-${tipo}`, transform: `translate(${x} ${y})` });
          const forma = {
            saco: () => svg('path', { d: `M${T * 0.3} 0h${T * 0.4}l${-T * 0.06} ${T * 0.2}q${T * 0.36} ${T * 0.2} ${T * 0.36} ${T * 0.5}q0 ${T * 0.3} ${-T * 0.3} ${T * 0.3}h${-T * 0.4}q${-T * 0.3} 0 ${-T * 0.3} ${-T * 0.3}q0 ${-T * 0.3} ${T * 0.36} ${-T * 0.5}z` }),
            balao: () => svg('ellipse', { cx: T / 2, cy: T / 2, rx: T / 2 - 1, ry: T / 2 }),
            peso: () => svg('rect', { width: T, height: T, rx: 5 }),
          }[tipo]();
          const nome = tipo === 'saco' ? p.letra : `${tipo === 'balao' ? '−' : ''}${escreve(valor)}`;
          peca.append(forma, svg('text', { x: T / 2, y: tipo === 'saco' ? T * 0.8 : T * 0.68, 'text-anchor': 'middle' }, nome));
          g.append(peca);
        });
      }
      function pinta() {
        const dif = peso(e) - peso(d);
        const desce = dif ? Math.sign(dif) * 13 : 0;
        viga.style.transform = `translate(${meio}px,${chao - 42}px) rotate(${(-Math.atan2(desce, braco) * 180) / Math.PI}deg)`;
        pintaPrato(pratos[0], e);
        pintaPrato(pratos[1], d);
        pratos[0].style.transform = `translate(${meio - braco}px,${chao - 44 + desce}px)`;
        pratos[1].style.transform = `translate(${meio + braco}px,${chao - 44 - desce}px)`;
        historia.replaceChildren(
          ...linhas.slice(-4).map(([conta, feito], i, todas) => {
            const l = el('p', i === todas.length - 1 ? 'agora' : '');
            l.append(el('b', '', conta), el('span', '', feito));
            return l;
          }),
        );
      }
      const igual = () => `${escreveLado(e, p.letra)} = ${escreveLado(d, p.letra)}`;
      // muda os dois lados e escreve a linha nova
      function mexe(muda, oque) {
        e = muda(e);
        d = muda(d);
        linhas.push([igual(), oque]);
        som.toca(5);
        som.toca(5, 0.12); // duas notas iguais: a balança continua reta
        pinta();
        mostra('A balança continuou reta, porque fiz igual dos dois lados.');
      }
      function soDeUm(muda, oque) {
        antes = e;
        e = muda(e);
        som.toca(5);
        som.toca(1, 0.12); // notas diferentes: torta
        pinta();
        mesa.diz(`Entortou. ${oque} só da esquerda, e os lados ficaram diferentes. O que se faz de um lado, se faz do outro.`);
        mesa.botoes(botao('Desfazer', () => { e = antes; pinta(); mostra(); }, 'dz-forte'));
      }
      function mostra(extra = '') {
        const x = e.x && d.x ? Math.min(e.x, d.x) : 0;
        const ladoX = e.x ? e : d;
        const outro = ladoX === e ? d : e;
        const n = ladoX.n;
        const diz = (t) => mesa.diz(`${extra} ${t}`.trim());
        if (x) {
          diz(`Tem ${p.letra} dos dois lados. Tire ${vezes(x, 'saco', 'sacos')} de cada um.`);
          return mesa.botoes(botao(`Tirar ${vezes(x, 'saco', 'sacos')} dos dois lados`, () => mexe((l) => ({ ...l, x: l.x - x }), `tirei ${x === 1 ? '' : x}${p.letra} dos dois`), 'dz-forte'));
        }
        if (n) {
          const m = Math.abs(n);
          const muda = (l) => ({ ...l, n: l.n - n });
          diz(
            n > 0
              ? `Quero deixar o saco sozinho. O que está junto dele é ${escreve(m)}.`
              : `Junto do saco ${m === 1 ? 'tem 1 balão, que puxa' : `tem ${escreve(m)} balões, que puxam`} para cima. Para acabar com ${m === 1 ? 'ele' : 'eles'}, ponho ${escreve(m)} de peso.`,
          );
          return mesa.botoes(
            botao(`${n > 0 ? 'Tirar' : 'Pôr'} ${escreve(m)} dos dois lados`, () => mexe(muda, `${n > 0 ? 'tirei' : 'pus'} ${escreve(m)} dos dois`), 'dz-forte'),
            linhas.length === 1 && ladoX === e && botao(`${n > 0 ? 'Tirar' : 'Pôr'} só da esquerda`.replace('Pôr só da', 'Pôr só na'), () => soDeUm(muda, n > 0 ? 'Tirei' : 'Pus')),
          );
        }
        if (ladoX.x > 1) {
          const k = ladoX.x;
          diz(`${k} sacos iguais pesam ${escreve(outro.n)}. Quanto pesa um só?`);
          return mesa.botoes(botao(`Repartir em ${k}`, () => mexe((l) => ({ x: l.x / k, n: limpa(l.n / k) }), `reparti em ${k}`), 'dz-forte'));
        }
        const confere = [p.e, p.d].map((l) => escreve(l.x * p.valor + l.n));
        mesa.diz(`Achei: ${p.letra} = ${escreve(p.valor)}. Confira: ponha ${escreve(p.valor)} no lugar do ${p.letra} lá no começo. Os dois lados dão ${confere[0]}.`);
        mesa.botoes(botao('De novo', comeca));
        mesa.acabou();
      }
      function comeca() {
        [e, d] = [{ ...p.e }, { ...p.d }];
        linhas = [[igual(), 'o começo']];
        pinta();
        mostra();
      }
      comeca();
    }

    registra('equacao', {
      titulo: (p) => `${escreveLado(p.e, p.letra)} = ${escreveLado(p.d, p.letra)}`,
      som: 'Duas notas iguais: a balança está reta. Diferentes: entortou.',
      valida,
      faz,
      resposta: (p) => p.valor,
    });
  })();

  // FUNÇÃO: uma máquina. Entra um número, sai outro, sempre pela mesma regra. Cada par vira um ponto.
  //   { conta: '2x+5', entra: 'km', sai: 'reais' }
  (() => {
    const { registra, exige, limpa, escreve, svg, quadro, el, botao, som } = Desenhos;
    const ATE = 10; // o x vai de 0 a 10

    function valida(p) {
      const texto = String(p.conta ?? '').toLowerCase().replace(/\s/g, '').replace(/[−–]/g, '-').replace(/[·×]/g, '*').replace(/^(y|f\(x\))=/, '');
      const m = texto.match(/^(-?\d*(?:[.,]\d+)?)\*?x([+-]\d+(?:[.,]\d+)?)?$/);
      // "5+2x" também vale
      const v = m ? [m[1], m[2]] : (texto.match(/^(-?\d+(?:[.,]\d+)?)([+-]\d*(?:[.,]\d+)?)\*?x$/) || []).slice(1).reverse();
      exige(v.length === 2, 'Este desenho mostra regras como 2x + 5.');
      const num = (t) => (t === '' || t === '+' || t === undefined ? 1 : t === '-' ? -1 : +t.replace(',', '.'));
      const a = num(v[0]);
      const b = v[1] === undefined ? 0 : num(v[1]);
      exige(Math.abs(a) <= 100 && Math.abs(b) <= 1000, 'Este desenho vai até 100x + 1.000.');
      const nome = (t) => (typeof t === 'string' ? t.trim().slice(0, 14) : '');
      return { a, b, entra: nome(p.entra), sai: nome(p.sai) };
    }

    const regra = (a, b) => `${a === 1 ? '' : a === -1 ? '−' : escreve(a)}x${b ? ` ${b < 0 ? '−' : '+'} ${escreve(Math.abs(b))}` : ''}`;
    // 0, 5, 10, 15: marcas redondas para o eixo
    const passoRedondo = (total) => {
      const bruto = total / 5;
      const dez = 10 ** Math.floor(Math.log10(bruto));
      return [1, 2, 5, 10].find((k) => k * dez >= bruto) * dez;
    };

    function faz(mesa, p) {
      const y = (x) => limpa(p.a * x + p.b);
      const ALTO = 270;
      const [menor, maior] = [Math.min(0, y(0), y(ATE)), Math.max(0, y(0), y(ATE), 1)];
      const passo = passoRedondo(maior - menor);
      const [baixo, alto] = [Math.floor(menor / passo) * passo, Math.ceil(maior / passo) * passo];
      const maquina = el('div', 'dz-maq');
      const [entra, sai] = [el('b'), el('b')];
      const caixa = (nome, dentro) => {
        const c = el('div');
        c.append(el('small', '', nome), dentro);
        return c;
      };
      maquina.append(
        caixa(p.entra ? `entra (${p.entra})` : 'entra (x)', entra),
        el('span', '', '→'),
        caixa('a regra', el('b', 'regra', regra(p.a, p.b))),
        el('span', '', '→'),
        caixa(p.sai ? `sai (${p.sai})` : 'sai (y)', sai),
      );
      mesa.palco.append(maquina);
      const { q, largura } = quadro(mesa, ALTO, `Gráfico de y = ${regra(p.a, p.b)}`);
      const margem = { e: 14 + 8 * Math.max(escreve(alto).length, escreve(baixo).length), d: 14, c: 24, b: 40 };
      const px = (x) => margem.e + (x / ATE) * (largura - margem.e - margem.d);
      const py = (v) => margem.c + ((alto - v) / (alto - baixo)) * (ALTO - margem.c - margem.b);
      for (let v = baixo; v <= alto + passo / 2; v = limpa(v + passo)) {
        q.append(
          svg('path', { d: `M${px(0)} ${py(v)}H${px(ATE)}`, class: v === 0 ? 'dz-eixo0' : 'dz-grade' }),
          svg('text', { x: px(0) - 7, y: py(v) + 4, class: 'dz-peq', 'text-anchor': 'end' }, escreve(v)),
        );
      }
      for (let x = 0; x <= ATE; x++) q.append(svg('text', { x: px(x), y: ALTO - 23, class: 'dz-peq', 'text-anchor': 'middle' }, x));
      q.append(
        svg('path', { d: `M${px(0)} ${margem.c}V${ALTO - margem.b}`, class: 'dz-eixo0' }),
        svg('text', { x: px(ATE), y: ALTO - 5, class: 'dz-peq', 'text-anchor': 'end' }, `${p.entra || 'x'} →`),
        svg('text', { x: 2, y: 12, class: 'dz-peq' }, `↑ ${p.sai || 'y'}`),
      );
      const reta = svg('path', { d: `M${px(0)} ${py(y(0))}L${px(ATE)} ${py(y(ATE))}`, class: 'dz-reta', pathLength: 1 });
      const guia = svg('path', { class: 'dz-guia' });
      const pontos = svg('g');
      const agora = svg('circle', { r: 8, class: 'dz-agora' });
      q.append(reta, guia, pontos, agora);

      const puxa = el('input', 'dz-puxa');
      Object.assign(puxa, { type: 'range', min: 0, max: ATE, step: 1, value: 0 });
      puxa.setAttribute('aria-label', p.entra || 'x');
      mesa.palco.append(puxa);

      const vistos = new Set();
      let ligou = false;
      function vai(x) {
        const novo = !vistos.has(x);
        vistos.add(x);
        puxa.value = x;
        entra.textContent = x;
        sai.textContent = escreve(y(x));
        agora.style.transform = `translate(${px(x)}px,${py(y(x))}px)`;
        guia.setAttribute('d', `M${px(x)} ${py(Math.max(baixo, 0))}V${py(y(x))}H${px(0)}`);
        if (novo) pontos.append(svg('circle', { cx: px(x), cy: py(y(x)), r: 5, class: 'dz-ponto' }));
        som.toca(((y(x) - baixo) / (alto - baixo)) * 20); // a altura do som é a altura do ponto
        mostra(x);
      }
      function mostra(x) {
        const faz = `${p.a === 1 ? '' : `${escreve(p.a)} × `}${x}${p.b ? ` ${p.b < 0 ? '−' : '+'} ${escreve(Math.abs(p.b))}` : ''}`;
        const conta = `Entrou ${x}, saiu ${escreve(y(x))}${faz === String(x) ? '' : `: ${faz} = ${escreve(y(x))}`}.`;
        const degrau = p.a === 0 ? 'não muda' : `${p.a > 0 ? 'sobe' : 'desce'} sempre ${escreve(Math.abs(p.a))}`;
        mesa.diz(
          ligou
            ? `${conta} A cada 1 que entra a mais, a saída ${degrau}. Por isso os pontos fazem uma reta.`
            : vistos.size < 3 ? `${conta} Ponha outros números e veja os pontos.` : `${conta} Olhe os pontos. O que será que eles formam?`,
        );
        mesa.botoes(
          x < ATE && botao('Pôr mais 1', () => vai(x + 1), ligou ? '' : 'dz-forte'),
          !ligou && vistos.size >= 3 && botao('Ligar os pontos', () => {
            ligou = true;
            reta.classList.add('ligada');
            for (let i = 0; i <= ATE; i++) som.toca(((y(i) - baixo) / (alto - baixo)) * 20, i * 0.12);
            mostra(x);
            mesa.acabou();
          }, 'dz-forte'),
        );
      }
      puxa.oninput = () => vai(+puxa.value);
      vai(0);
    }

    registra('funcao', {
      titulo: (p) => `A regra ${regra(p.a, p.b)}`,
      som: 'A altura do som é a altura do ponto: dá para ouvir a reta subir.',
      valida,
      faz,
      resposta: ({ a, b }, x = 1) => limpa(a * x + b),
    });
  })();

  // ENGANOS: compara a resposta com a certa e, se errou, reconhece o engano pelo número que a pessoa deu.
  // "Você esqueceu o zero" ensina; "errado" não ensina.
  //   Enganos.ve(conta, '3')  ->  { certo: false, dica: '…' }
  // conta: { tipo, a, b, c?, x? }
  //   qualfracao: a resposta é a fração a/b, escrita assim
  //   divisao a÷b | porcento a% de b | desconto a% de b | fracaode a/b de c | equacao ax+b=c | funcao ax+b, com x
  const Enganos = (() => {
    const { numero, limpa, escreve } = Desenhos;

    const CERTA = {
      divisao: ({ a, b }) => Math.floor(a / b),
      porcento: ({ a, b }) => (a * b) / 100,
      desconto: ({ a, b }) => b - (a * b) / 100,
      fracaode: ({ a, b, c }) => (c / b) * a,
      equacao: ({ a, b, c }) => (c - b) / a,
      funcao: ({ a, b, x }) => a * x + b,
    };

    // [o número que esse engano dá, o que dizer]. Vale o primeiro que bater.
    const TIPICOS = {
      divisao: ({ a, b }) => {
        const q = Math.floor(a / b);
        return [
          [a % b === 0 && q % 10 === 0 && q / 10, `Quase: faltou o zero. ${escreve(q / 10)} para cada gastaria só ${escreve((q / 10) * b)}. Você tem ${escreve(a)}.`],
          [String(q).includes('0') && +String(q).replace(/0/g, ''), 'Quase: faltou um zero no meio. Quando não cabe, escreve-se 0 para segurar o lugar.'],
          [q + 1, `Perto. Mas ${escreve(q + 1)} para cada um gastaria ${escreve((q + 1) * b)}, e você só tem ${escreve(a)}.`],
          [q - 1, `Perto. Com ${escreve(q - 1)} para cada um, ainda dá para dar mais uma rodada.`],
          [a - b, 'Você tirou um do outro. Aqui é repartir: quanto cada um ganha?'],
          [a * b, 'Você multiplicou. Repartir deixa cada parte menor que o total.'],
        ];
      },
      porcento: ({ a, b }) => [
        [a, `${a}% é ${a} de cada 100. Mas aqui o total é ${escreve(b)}, não 100.`],
        [b - (a * b) / 100, `Isso é o que sobra depois de tirar os ${a}%. A pergunta é quanto valem os ${a}%.`],
        [b / a, `Você dividiu por ${a}. Isso só dá certo com 10%. Comece achando 10%: divida ${escreve(b)} por 10.`],
        [b / 10, `Isso é 10%. Falta chegar em ${a}%.`],
        [b / 100, `Isso é 1%, um quadradinho. Você quer ${a}.`],
      ],
      desconto: ({ a, b }) => [
        [(a * b) / 100, 'Isso é o tamanho do desconto. Falta tirar do preço.'],
        [b - a, `Você tirou ${a} reais. Mas é ${a} por cento: ${a} de cada 100.`],
        [b + (a * b) / 100, 'Você somou. Desconto diminui o preço.'],
      ],
      fracaode: ({ a, b, c }) => [
        [c / b, `Isso é uma parte só (1/${b}). Você quer ${a} partes.`],
        [c / a, `Você cortou em ${a}. Quem diz em quantas partes cortar é o número de baixo: ${b}.`],
        [c - (c / b) * a, 'Isso é o que sobrou. A pergunta é a parte que foi pega.'],
      ],
      equacao: ({ a, b, c }) => [
        [c - b, `Você tirou o ${escreve(b)}, certo. Mas isso é o peso de ${a} sacos. Quanto pesa um só?`],
        [(c + b) / a, `Você juntou o ${escreve(b)}. Para deixar o saco sozinho, ele tem de sair dos dois lados.`],
        [c / a, `Você repartiu antes de tirar o ${escreve(b)}. Tire primeiro o que não é saco.`],
      ],
      funcao: ({ a, b, x }) => [
        [a * x, `Você fez o ${escreve(a)} vezes ${x}. Falta somar os ${escreve(b)} fixos.`],
        [a + b + x, 'Você somou tudo. O que é "por cada um" multiplica.'],
        [(a + b) * x, `O ${escreve(b)} entra uma vez só. Ele não multiplica.`],
        [a + b, `Isso seria para 1. Aqui são ${x}.`],
      ],
    };
    const DICA = {
      divisao: ({ a, b }) => `Reparta ${escreve(a)} em ${b} partes iguais. Que número vezes ${b} dá ${escreve(a - (a % b))}?`,
      porcento: ({ b }) => `Comece por 10%: é ${escreve(b)} dividido por 10.`,
      desconto: ({ a, b }) => `Primeiro ache ${a}% de ${escreve(b)}. Depois tire do preço.`,
      fracaode: ({ b, c }) => `Primeiro reparta ${escreve(c)} em ${b} partes iguais.`,
      equacao: ({ b }) => `Primeiro tire ${escreve(b)} dos dois lados.`,
      funcao: ({ a, x }) => `Primeiro a parte que repete: ${x} vezes ${escreve(a)}.`,
    };

    const perto = (x, y) => Math.abs(x - y) < 0.006;
    // "R$ 21,00", "30 reais" e "x = 4" também são respostas
    const leia = (texto) => {
      const m = String(texto).replace(/−/g, '-').match(/-?\d[\d.,]*/);
      return m ? numero(m[0].replace(/[.,]$/, '')) : NaN;
    };
    const certa = (conta) => (conta.tipo === 'qualfracao' ? `${conta.a}/${conta.b}` : limpa(CERTA[conta.tipo](conta)));
    const dica = (conta) => (conta.tipo === 'qualfracao' ? 'Em cima, quantas partes foram pegas. Embaixo, quantas eram ao todo.' : DICA[conta.tipo](conta));
    // a resposta é uma fração: "5/12". O engano de sempre é escrever de cabeça para baixo
    function veFracao({ a, b }, texto) {
      const m = String(texto).match(/(\d+)\s*(?:\/|sobre|de)\s*(\d+)/);
      if (!m) return { certo: false, vazio: true, dica: 'Escreva assim: 1/2' };
      const [cima, baixo] = [+m[1], +m[2]];
      if (cima * b === baixo * a && baixo) return { certo: true };
      if (cima === b && baixo === a) return { certo: false, conhecido: true, dica: `Você virou a fração. Em cima vai a parte (${a}). Embaixo vai o total (${b}).` };
      if (baixo === b - a && cima === a) return { certo: false, conhecido: true, dica: `Embaixo vai o total, ${b}, e não o que sobrou.` };
      return { certo: false, dica: `Em cima, quantas partes foram pegas. Embaixo, quantas eram ao todo.` };
    }
    function ve(conta, texto) {
      if (conta.tipo === 'qualfracao') return veFracao(conta, texto);
      const deu = leia(texto);
      if (Number.isNaN(deu)) return { certo: false, vazio: true, dica: 'Escreva só o número.' };
      if (perto(deu, certa(conta))) return { certo: true };
      const engano = TIPICOS[conta.tipo](conta).find(([n]) => typeof n === 'number' && perto(n, deu));
      return { certo: false, conhecido: !!engano, dica: engano ? engano[1] : dica(conta) };
    }

    function testa(confere) {
      const casos = [
        [{ tipo: 'divisao', a: 150, b: 5 }, '30', true], [{ tipo: 'divisao', a: 150, b: 5 }, 'R$ 30,00', true], [{ tipo: 'divisao', a: 150, b: 5 }, '3', /zero/],
        [{ tipo: 'divisao', a: 612, b: 6 }, '12', /no meio/], [{ tipo: 'porcento', a: 15, b: 80 }, '15', /não 100/], [{ tipo: 'porcento', a: 15, b: 80 }, '8', /10%/],
        [{ tipo: 'desconto', a: 20, b: 60 }, '12', /Falta tirar/], [{ tipo: 'desconto', a: 20, b: 60 }, '48', true], [{ tipo: 'fracaode', a: 3, b: 4, c: 20 }, '5', /uma parte/],
        [{ tipo: 'equacao', a: 2, b: 3, c: 11 }, 'x = 4', true], [{ tipo: 'equacao', a: 2, b: 3, c: 11 }, '8', /um só/], [{ tipo: 'funcao', a: 2, b: 5, x: 3 }, '6', /fixos/],
        [{ tipo: 'qualfracao', a: 5, b: 12 }, '12/5', /virou/], [{ tipo: 'qualfracao', a: 5, b: 12 }, '5/12', true], [{ tipo: 'qualfracao', a: 2, b: 4 }, '1/2', true], [{ tipo: 'qualfracao', a: 5, b: 12 }, '5', /assim/],
        [{ tipo: 'funcao', a: 2, b: 5, x: 3 }, 'sei la', /só o número/], [{ tipo: 'funcao', a: 2, b: 5, x: 3 }, '999', /Primeiro/],
      ];
      for (const [conta, deu, quer] of casos) {
        const r = ve(conta, deu);
        confere(quer === true ? r.certo : !r.certo && quer.test(r.dica), `engano ${JSON.stringify(conta)} "${deu}": ${JSON.stringify(r)}`);
      }
    }
    return { ve, certa, dica, testa };
  })();

  // AS AULAS DO ZERO. Escritas por gente, não pela IA: o texto é curto e as contas são do programa.
  // Passo: { fala, desenho } mostra | { fala, conta, desenho } pergunta | { fala, escolhas, certa, porque, desenho } escolhe
  //        outra: { fala, desenho } é o que aparece em "Não entendi": outro exemplo, nunca o mesmo texto de novo
  // Um passo pode ser função: sorteia números novos cada vez que aparece.
  const LICOES = (() => {
    const { escreve } = Desenhos;
    const entre = (a, b) => a + Math.floor(Math.random() * (b - a + 1));
    const um = (...lista) => lista[entre(0, lista.length - 1)];

    const repartir = (a, b, fala) => ({ fala, conta: { tipo: 'divisao', a, b }, desenho: { desenho: 'divisao', a, b } });
    const reais = (n) => `R$ ${escreve(n)}`;

    return {
      divisao: {
        nome: 'Dividir',
        frase: 'Repartir em partes iguais',
        passos: [
          {
            fala: 'Dividir é repartir igual. Só isso. Aperte o botão e veja.',
            desenho: { desenho: 'divisao', a: 12, b: 3 },
            outra: { fala: 'Vamos menor. São 4 balas e 2 crianças. Uma para cada, até acabar.', desenho: { desenho: 'divisao', a: 4, b: 2 } },
          },
          () => {
            const [b, q] = [entre(2, 4), entre(2, 5)];
            return repartir(b * q, b, `Agora você: ${b * q} balas para ${b} crianças. Quantas para cada uma?`);
          },
          {
            fala: 'Às vezes não dá certinho. Veja o que acontece com a que sobra.',
            desenho: { desenho: 'divisao', a: 7, b: 2 },
            outra: { fala: 'São 5 balas e 2 crianças. A última não dá para as duas, então fica fora.', desenho: { desenho: 'divisao', a: 5, b: 2 } },
          },
          {
            fala: 'E 150 para 5? Bolinha não dá, é muita. Usamos fichas de 100, 10 e 1.',
            desenho: { desenho: 'divisao', a: 150, b: 5 },
            outra: { fala: 'Pense em dinheiro: 1 nota de 100 não dá para 4 pessoas. Você troca por 10 notas de 10.', desenho: { desenho: 'divisao', a: 120, b: 4 } },
          },
          {
            fala: 'A conta armada é a mesma coisa, só que escrita. Vá passo a passo.',
            desenho: { desenho: 'conta', conta: '150/5' },
            outra: { fala: 'Uma menor. Olhe só um passo de cada vez.', desenho: { desenho: 'conta', conta: '84/4' } },
          },
          () => {
            const [b, q] = [entre(3, 6), entre(12, 24)];
            return repartir(b * q, b, um(
              `A pizza deu ${reais(b * q)}. Vocês são ${b}. Quanto cada um paga?`,
              `Você deve ${reais(b * q)} e vai pagar em ${b} vezes iguais. De quanto é cada vez?`,
            ));
          },
          () => {
            const [b, q] = [entre(4, 8), entre(2, 6) * 10];
            return repartir(b * q, b, `Última: ${b * q} páginas para ler em ${b} dias. Quantas por dia?`);
          },
        ],
        fim: 'Você já sabe repartir, trocar fichas e armar a conta.',
      },

      fracao: {
        nome: 'Fração',
        frase: 'Um pedaço do inteiro',
        passos: [
          {
            fala: 'Fração é um pedaço. O número de baixo diz em quantas partes cortei. O de cima, quantas peguei. Arraste a barra.',
            desenho: { desenho: 'fracao', a: 3, b: 4 },
            outra: { fala: 'Pense num chocolate cortado ao meio. Você pega 1 das 2 partes: é 1/2.', desenho: { desenho: 'fracao', a: 1, b: 2 } },
          },
          () => {
            const b = um(3, 4, 5, 6);
            const a = entre(1, b - 1);
            return { fala: `Agora você. Pinte ${a}/${b} da barra.`, desenho: { desenho: 'fracao', a, b, fazer: true } };
          },
          () => {
            const b = um(8, 10, 12);
            const a = entre(2, b / 2 - 1) + (b === 12 ? 2 : 0);
            return { fala: `Uma caixa tem ${b} lápis. Você usou ${a}. Que fração da caixa você usou?`, conta: { tipo: 'qualfracao', a, b }, desenho: { desenho: 'fracao', a, b } };
          },
          {
            fala: 'Qual pedaço é maior: 1/2 ou 1/3?',
            escolhas: ['1/2', '1/3'],
            certa: 0,
            porque: 'O 3 é maior que o 2, mas corta em mais partes. Cada parte fica menor.',
            desenho: { desenho: 'fracao', a: 1, b: 2, c: 1, d: 3 },
          },
          {
            fala: 'Corte cada parte em 2 e olhe o tamanho pintado.',
            desenho: { desenho: 'fracao', a: 1, b: 2 },
            outra: { fala: 'Meia pizza em 1 pedaço ou em 2 pedaços é a mesma meia pizza.', desenho: { desenho: 'fracao', a: 1, b: 2, c: 2, d: 4 } },
          },
          () => {
            const [b, parte] = [entre(3, 5), entre(2, 6)];
            const a = entre(2, b - 1);
            return {
              fala: `Um remédio tem ${b * parte} comprimidos. Você tomou ${a}/${b}. Quantos tomou?`,
              conta: { tipo: 'fracaode', a, b, c: b * parte },
              desenho: { desenho: 'divisao', a: b * parte, b },
              ajuda: `Reparta em ${b} grupos. Depois conte ${a} grupos.`,
            };
          },
        ],
        fim: 'Você já sabe ler uma fração, comparar duas e achar a fração de um número.',
      },

      porcentagem: {
        nome: 'Porcentagem',
        frase: 'Tantos de cada 100',
        passos: [
          {
            fala: 'Por cento quer dizer "de cada 100". São 100 quadradinhos. Pinte alguns e veja.',
            desenho: { desenho: 'porcentagem', a: 15, b: 100 },
            outra: { fala: '50% é a metade: 50 de 100.', desenho: { desenho: 'porcentagem', a: 50, b: 100 } },
          },
          () => ({ fala: 'Agora você.', desenho: { desenho: 'porcentagem', a: entre(1, 9) * 10 + 5, b: 100, fazer: true } }),
          {
            fala: 'Se o total não é 100, cada quadradinho vale outra coisa. Aqui o total é R$ 80.',
            desenho: { desenho: 'porcentagem', conta: '15% de R$ 80' },
            outra: { fala: 'O truque é o 10%: uma fileira. Divida por 10. De R$ 50, dá R$ 5.', desenho: { desenho: 'porcentagem', conta: '10% de R$ 50' } },
          },
          () => {
            const b = entre(3, 9) * 20;
            return { fala: `Quanto é 10% de ${b}?`, conta: { tipo: 'porcento', a: 10, b }, desenho: { desenho: 'porcentagem', a: 10, b } };
          },
          () => {
            const [a, b] = [um(20, 30, 15), entre(2, 9) * 20];
            return { fala: `Um tênis custa ${reais(b)} e está com ${a}% de desconto. Quanto você paga?`, conta: { tipo: 'desconto', a, b }, desenho: { desenho: 'porcentagem', conta: `${a}% de R$ ${b}` }, ajuda: 'A parte pintada é o desconto. Tire do preço.' };
          },
        ],
        fim: 'Você já sabe o que é por cento, o truque do 10% e como achar um desconto.',
      },

      equacao: {
        nome: 'Equação',
        frase: 'Descobrir o número escondido',
        passos: [
          {
            fala: 'O x é só um número escondido num saco. A balança está reta: os dois lados pesam igual. Descubra o saco.',
            desenho: { desenho: 'equacao', conta: 'x+3=7' },
            outra: { fala: 'Que número mais 1 dá 3? É isso que a balança pergunta.', desenho: { desenho: 'equacao', conta: 'x+1=3' } },
          },
          () => {
            const [b, x] = [entre(2, 6), entre(2, 9)];
            return { fala: `Agora você: x + ${b} = ${x + b}. Quanto vale o x?`, conta: { tipo: 'equacao', a: 1, b, c: x + b }, desenho: { desenho: 'equacao', conta: `x+${b}=${x + b}` } };
          },
          {
            fala: '2x quer dizer dois sacos iguais. Tire o que está sobrando e depois reparta.',
            desenho: { desenho: 'equacao', conta: '2x+3=11' },
            outra: { fala: 'Primeiro sem nada junto: 2 sacos pesam 6. Quanto pesa um?', desenho: { desenho: 'equacao', conta: '2x=6' } },
          },
          () => {
            const [a, b, x] = [entre(2, 4), entre(2, 9), entre(2, 6)];
            const c = a * x + b;
            return { fala: `${a}x + ${b} = ${c}. Quanto vale o x?`, conta: { tipo: 'equacao', a, b, c }, desenho: { desenho: 'equacao', conta: `${a}x+${b}=${c}` } };
          },
          () => {
            const [a, b, x] = [entre(2, 4), entre(4, 9), entre(3, 8)];
            const c = a * x + b;
            return { fala: `O táxi cobra ${reais(b)} fixos e mais ${reais(a)} por km. Deu ${reais(c)}. Quantos km foram?`, conta: { tipo: 'equacao', a, b, c }, desenho: { desenho: 'equacao', conta: `${a}x+${b}=${c}` }, ajuda: 'Cada saco é a distância em km.' };
          },
        ],
        fim: 'Você já sabe que o x é um número escondido e que se faz igual dos dois lados.',
      },

      funcao: {
        nome: 'Função',
        frase: 'Entra um número, sai outro',
        passos: [
          {
            fala: 'Função é uma máquina com uma regra. O táxi cobra R$ 5 fixos e R$ 2 por km. Ponha os km e veja o preço.',
            desenho: { desenho: 'funcao', conta: '2x+5', entra: 'km', sai: 'reais' },
            outra: { fala: 'Mais simples: cada pão custa R$ 1 e nada mais. 3 pães, 3 reais.', desenho: { desenho: 'funcao', conta: 'x', entra: 'pães', sai: 'reais' } },
          },
          () => {
            const [a, b, x] = [2, 5, entre(3, 9)];
            return { fala: `No mesmo táxi, quanto custa andar ${x} km?`, conta: { tipo: 'funcao', a, b, x }, desenho: { desenho: 'funcao', conta: `${a}x+${b}`, entra: 'km', sai: 'reais' } };
          },
          {
            fala: 'Às vezes desce. A vela tem 20 cm e queima 2 cm por hora.',
            desenho: { desenho: 'funcao', conta: '-2x+20', entra: 'horas', sai: 'cm' },
          },
          {
            fala: 'Um táxi cobra 2x + 5. Outro cobra 4x + 5. Qual reta sobe mais rápido?',
            escolhas: ['2x + 5', '4x + 5'],
            certa: 1,
            porque: 'O número junto do x diz quanto sobe a cada passo. 4 sobe mais que 2.',
            desenho: { desenho: 'funcao', conta: '4x+5', entra: 'km', sai: 'reais' },
          },
          () => {
            const [a, b, x] = [entre(3, 8), um(20, 30, 40), entre(2, 6)];
            return { fala: `A academia cobra ${reais(b)} de matrícula e ${reais(a * 10)} por mês. Quanto você gasta em ${x} meses?`, conta: { tipo: 'funcao', a: a * 10, b, x }, desenho: { desenho: 'funcao', conta: `${a * 10}x+${b}`, entra: 'meses', sai: 'reais' } };
          },
        ],
        fim: 'Você já sabe usar uma regra, fazer os pontos e ver o que faz a reta subir.',
      },
    };
  })();

  // A AULA NA CONVERSA: um balão curto, um desenho, um botão. Nunca duas ideias na mesma tela.
  //   Aula.comeca(lugar, 'divisao')   aula escrita por gente (licoes.js)
  //   Aula.mostra(lugar, { fala, desenho, botoes }, aoEscolher)   um passo que a IA escreveu
  const Aula = (() => {
    const { el, botao } = Desenhos;

    // ---------- ouvir: a voz do próprio Windows, e só a que funciona sem internet ----------

    const voz = () => window.speechSynthesis?.getVoices().find((v) => v.localService && v.lang.toLowerCase().startsWith('pt'));
    const paraLer = (t) => t.replace(/(\d+)\/(\d+)/g, '$1 sobre $2').replace(/÷/g, 'dividido por').replace(/×/g, 'vezes').replace(/−/g, 'menos ').replace(/(\d)x/g, '$1 xis').replace(/\bx\b/g, 'xis');
    function fala(texto) {
      const v = voz();
      speechSynthesis.cancel();
      if (!v) return;
      const f = new SpeechSynthesisUtterance(paraLer(texto));
      Object.assign(f, { voice: v, lang: v.lang, rate: 0.95 });
      speechSynthesis.speak(f);
    }

    function balao(lugar, texto, dela) {
      const b = el('div', `au-b${dela ? ' dela' : ''}`);
      b.append(el('p', '', texto));
      if (!dela && voz()) {
        const ouvir = botao('Ouvir', () => fala(texto), 'dz-som');
        b.append(ouvir);
      }
      lugar.append(b);
      return b;
    }
    // o balão novo sobe para a vista; o desenho vem logo embaixo dele
    const veja = (e) => e.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth', block: 'start' });
    const fileira = (lugar, ...botoes) => {
      const f = el('div', 'dz-bts au-f');
      f.append(...botoes.filter(Boolean));
      lugar.append(f);
      return f;
    };

    function mostra(lugar, passo, aoEscolher) {
      const b = balao(lugar, passo.fala);
      // desenho impossível some sem barulho: sem desenho é melhor que desenho errado
      if (passo.desenho) Desenhos.faz(lugar, passo.desenho);
      const f = fileira(lugar, ...(passo.botoes || []).slice(0, 3).map((t, i) => botao(t, () => {
        f.remove();
        balao(lugar, t, true);
        aoEscolher?.(t);
      }, i ? '' : 'dz-forte')));
      veja(b);
    }

    const mostraCerta = (conta) => (conta.tipo === 'qualfracao' ? Enganos.certa(conta) : Desenhos.escreve(Enganos.certa(conta)));

    function comeca(lugar, nome, aoSair) {
      const licao = LICOES[nome];
      const total = licao.passos.length;
      let n = 0;
      let deprimeira = 0;
      let perguntas = 0;
      const barra = el('div', 'au-bar');
      const conta = el('span');
      const bolas = el('div', 'au-pts');
      bolas.append(...Array.from({ length: total }, () => el('i')));
      barra.append(el('b', '', licao.nome), bolas, conta, botao('Parar', () => aoSair?.(), 'dz-som'));
      const papo = el('div', 'au');
      lugar.replaceChildren(barra, papo);

      const monta = () => {
        const p = licao.passos[n];
        return typeof p === 'function' ? p() : p;
      };
      const segue = () => {
        n++;
        n < total ? passo() : fim();
      };
      function passo() {
        conta.textContent = `${n + 1} de ${total}`;
        [...bolas.children].forEach((b, i) => (b.className = i < n ? 'foi' : i === n ? 'aqui' : ''));
        const p = monta();
        const b = balao(papo, p.fala);
        if (p.conta) pergunta(p);
        else if (p.escolhas) escolha(p);
        else explica(p);
        veja(b);
      }

      // mostrar: o botão de seguir só acende depois que a pessoa mexeu no desenho
      function explica(p) {
        const seguir = botao('Entendi', () => {
          f.remove();
          balao(papo, 'Entendi', true);
          segue();
        }, 'dz-forte');
        seguir.hidden = true;
        Desenhos.faz(papo, p.desenho, () => {
          seguir.hidden = false;
          if (f.isConnected) f.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
        });
        const f = fileira(papo, seguir, p.outra && botao('Não entendi', () => {
          f.remove();
          balao(papo, 'Não entendi', true);
          const b = balao(papo, p.outra.fala);
          explica({ ...p.outra });
          veja(b);
        }), botao('Pular', () => {
          f.remove();
          segue();
        }));
      }

      function pergunta(p) {
        perguntas++;
        let tentativas = 0;
        const caixa = el('form', 'au-r');
        const campo = el('input');
        Object.assign(campo, { inputMode: p.conta.tipo === 'qualfracao' ? 'text' : 'decimal', autocomplete: 'off', placeholder: 'Sua resposta', maxLength: 20 });
        campo.setAttribute('aria-label', 'Sua resposta');
        const manda = el('button', 'dz-b dz-forte', 'Responder');
        const dica = botao('Uma dica', () => {
          tentativas++;
          dica.remove();
          veja(balao(papo, Enganos.dica(p.conta)));
          papo.append(caixa);
          campo.focus({ preventScroll: true });
        });
        caixa.append(campo, manda, dica, botao('Não sei', () => {
          balao(papo, 'Não sei', true);
          resolve('Tudo bem. Vamos ver juntos.');
        }));
        caixa.onsubmit = (ev) => {
          ev.preventDefault();
          const r = Enganos.ve(p.conta, campo.value);
          if (r.vazio) {
            campo.placeholder = r.dica;
            campo.value = '';
            return campo.focus();
          }
          balao(papo, campo.value, true);
          if (r.certo) {
            caixa.remove();
            if (!tentativas) deprimeira++;
            balao(papo, `Isso. É ${mostraCerta(p.conta)}.`);
            return seguir();
          }
          tentativas++;
          if (tentativas > 2) return resolve('Essa enganou. Vamos ver juntos.');
          const b = balao(papo, `Ainda não. ${r.dica}`);
          campo.value = '';
          papo.append(caixa);
          veja(b);
          campo.focus({ preventScroll: true });
        };
        papo.append(caixa);

        function seguir() {
          const f = fileira(papo, botao('Continuar', () => { f.remove(); segue(); }, 'dz-forte'), botao('Mais uma assim', () => { f.remove(); passo(); }));
          f.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
        }
        // depois de ver a solução, vem outra parecida: ver não é o mesmo que saber
        function resolve(texto) {
          caixa.remove();
          const b = balao(papo, `${texto} ${p.ajuda || ''}`.trim());
          Desenhos.faz(papo, p.desenho, () => {
            balao(papo, `A resposta é ${mostraCerta(p.conta)}. Agora uma parecida, com outros números.`);
            const f = fileira(papo, botao('Tentar a parecida', () => { f.remove(); passo(); }, 'dz-forte'), botao('Seguir em frente', () => { f.remove(); segue(); }));
            f.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
          });
          veja(b);
        }
      }

      function escolha(p) {
        perguntas++;
        const f = fileira(papo, ...p.escolhas.map((t, i) => botao(t, () => {
          f.remove();
          balao(papo, t, true);
          const certo = i === p.certa;
          if (certo) deprimeira++;
          const b = balao(papo, `${certo ? 'Isso.' : 'Muita gente acha isso.'} ${p.porque}`);
          Desenhos.faz(papo, p.desenho);
          const g = fileira(papo, botao('Continuar', () => { g.remove(); segue(); }, 'dz-forte'));
          veja(b);
        })));
      }

      function fim() {
        conta.textContent = 'fim';
        [...bolas.children].forEach((b) => (b.className = 'foi'));
        const b = balao(papo, `${licao.fim} De primeira, você acertou ${deprimeira} de ${perguntas}.`);
        balao(papo, 'Amanhã eu faço 3 perguntas parecidas, sem ajuda. É assim que fica na cabeça.');
        fileira(papo, botao('Escolher outra aula', () => aoSair?.(), 'dz-forte'));
        veja(b);
      }
      passo();
    }
    return { comeca, mostra, licoes: () => Object.keys(LICOES) };
  })();

  // o desenho mede a largura do lugar: por isso só se desenha depois de entrar na página
  desenho = (pedido, aoTerminar) => {
    if (!Desenhos.valida(pedido).ok) return null;
    const lugar = Desenhos.el('div', 'dz-lugar');
    let tentativas = 0;
    const tenta = () => {
      if (lugar.isConnected && lugar.clientWidth) Desenhos.faz(lugar, pedido, aoTerminar);
      else if (tentativas++ < 600) requestAnimationFrame(tenta);
    };
    tenta();
    return lugar;
  };
  aulaDeMatematica = Aula.comeca;
  aulasDeMatematica = () => Object.entries(LICOES).map(([id, l]) => ({ id, nome: l.nome, frase: l.frase }));
})();
