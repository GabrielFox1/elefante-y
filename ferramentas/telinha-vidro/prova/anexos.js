// ARQUIVOS NA CONVERSA: PDF, Word, planilha, código, áudio… O servidor lê (anexos.py) e a tela guarda só o nome e o número.
// O arquivo continua valendo para as próximas perguntas, até a pessoa tirar ou começar outra conversa.
var ANEXOS = []; // { id, nome } ou { nome, lendo: true }
var anexa = () => {};

if (MODO !== 'guardador')
  (() => {
    const MAIS = 5;
    let espera = false; // a pessoa apertou Enter antes de o arquivo terminar
    const MAIOR = 50e6;
    const diz = (texto) => ($('pt').textContent = texto);

    const cartoes = () => {
      $('anx').replaceChildren(
        ...ANEXOS.map((a) => {
          const cartao = el('div', a.lendo ? 'lendo' : a.falha ? 'falha' : '');
          const tirar = el('button', 'q', 'Tirar');
          tirar.type = 'button';
          tirar.setAttribute('aria-label', 'Tirar o arquivo ' + a.nome);
          tirar.onclick = () => {
            ANEXOS = ANEXOS.filter((x) => x !== a);
            cartoes();
            $('pq').focus();
          };
          cartao.append(el('b', '', a.nome), el('span', '', a.falha || (a.lendo ? 'Lendo…' : 'Pode perguntar')), tirar);
          return cartao;
        }),
      );
    };

    const emBase64 = (arquivo) =>
      new Promise((certo, errado) => {
        const leitor = new FileReader();
        leitor.onload = () => certo(leitor.result.split(',')[1] || '');
        leitor.onerror = errado;
        leitor.readAsDataURL(arquivo);
      });

    anexa = async (arquivo) => {
      ANEXOS = ANEXOS.filter((a) => !a.falha);
      if (ANEXOS.length >= MAIS) return diz('No máximo ' + MAIS + ' arquivos por conversa. Tire um para pôr outro.');
      if (arquivo.size > MAIOR) return diz('“' + arquivo.name + '” é grande demais. O limite é 50 MB.');
      const cartao = { nome: arquivo.name, lendo: true };
      ANEXOS.push(cartao);
      cartoes();
      let r;
      try {
        r = await manda('/anexo', { nome: arquivo.name, dados: await emBase64(arquivo) });
      } catch {
        r = { ok: false, aviso: 'Não consegui ler “' + arquivo.name + '”. Tente de novo.' };
      }
      if (!ANEXOS.includes(cartao)) return; // a pessoa tirou enquanto lia
      if (r.ok) {
        Object.assign(cartao, { id: r.id, lendo: false });
        diz(r.aviso || 'Li “' + r.nome + '”. Pergunte o que quiser sobre ele.');
      } else {
        Object.assign(cartao, { lendo: false, falha: r.aviso }); // aviso grande, no lugar do cartão
        diz('');
      }
      cartoes();
      if (espera && !ANEXOS.some((a) => a.lendo)) {
        espera = false;
        if (r.ok) $('pf').requestSubmit();
      }
    };

    $('ba').hidden = false;
    $('ba').onclick = () => $('ia1').click();
    $('ia1').onchange = (e) => {
      [...e.target.files].forEach((f) => foto(f)); // foto() passa para cá o que não é imagem
      e.target.value = '';
      $('pq').focus();
    };

    // colar um arquivo copiado no Windows também vale, mesmo quando a IA não vê imagem
    const cola0 = $('pq').onpaste;
    $('pq').onpaste = (e) => {
      const arquivos = [...e.clipboardData.files].filter((f) => !f.type.startsWith('image/'));
      if (!arquivos.length || e.clipboardData.getData('text/plain')) return cola0(e);
      e.preventDefault();
      arquivos.forEach((f) => anexa(f));
    };

    const manda0 = $('pf').onsubmit;
    $('pf').onsubmit = (e) => {
      if (ANEXOS.some((a) => a.lendo)) {
        e.preventDefault();
        espera = true; // vai sozinha quando terminar de ler
        return diz('Lendo o arquivo. A sua pergunta vai sozinha assim que eu terminar.');
      }
      ANEXOS = ANEXOS.filter((a) => a.id); // o cartão vermelho do que não deu para ler já foi visto
      cartoes();
      const jaFoi = CV.at(-1)?.anexos?.some((a) => a.id === ANEXOS.at(-1)?.id);
      if (ANEXOS.length && !jaFoi && !$('pq').value.trim() && !fotos.length) {
        $('pq').value = ANEXOS.length > 1 ? 'Resuma estes arquivos.' : 'Resuma este arquivo.';
      }
      return manda0(e);
    };

    const daConversa = () => {
      ANEXOS = (CV.at(-1)?.anexos || []).map((a) => ({ ...a }));
      cartoes();
    };
    const nova0 = $('nv').onclick;
    $('nv').onclick = (e) => {
      ANEXOS = [];
      cartoes();
      return nova0(e);
    };
    const mostra0 = window.mostra;
    window.mostra = async (mensagens) => {
      await mostra0(mensagens);
      if (!ANEXOS.length) daConversa();
    };
    daConversa(); // depois de recarregar a página
  })();
