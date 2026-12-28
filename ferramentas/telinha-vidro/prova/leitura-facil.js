// LEITURA: resposta comprida aparece aos poucos, e a pergunta do fim vira um cartão com botões.
// O texto inteiro continua guardado em m.r: aqui só se esconde o que vem depois, até a pessoa pedir.
(() => {
  const PRIMEIRA = 420; // letras à vista antes do primeiro "Continuar"
  const CADA = 650; // letras a mais por clique
  const SOBRA = 260; // sobrou pouco? mostra logo, sem pedir mais um clique

  // o plano da aba Estudar é feito pelo programa, que não erra dia nem conta
  const PLANO = /(plano|cronograma|rotina|calend[aá]rio)[^.?!]{0,30}(estud|prova|enem|concurso|vestibular)|especialista em .+ em \d+ (semana|m[eê]s)/i;
  const inteira = (m) => m.ferr === 'documento' || +$('nl2').value > 8; // a pessoa pediu texto longo
  const perguntaDoFim = (blocos) => {
    const ultimo = blocos.at(-1);
    return blocos.length > 1 && ultimo.matches('p, div') && /\?\s*$/.test(ultimo.textContent) && ultimo.textContent.length < 320
      ? ultimo
      : null;
  };

  function dobra(r, m) {
    r.querySelector(':scope > .mais-texto')?.remove();
    const blocos = [...r.querySelectorAll(':scope > .bl')];
    blocos.forEach((b) => (b.hidden = false));
    if (inteira(m)) return;
    const pergunta = m.fim ? perguntaDoFim(blocos) : null;
    pergunta?.classList.add('pergunta');
    const texto = blocos.filter((b) => b !== pergunta);
    const limite = PRIMEIRA + (m.lidas || 0) * CADA;
    let letras = 0;
    let corte = texto.length;
    for (let i = 0; i < texto.length; i++) {
      if (i && letras >= limite && !texto[i - 1].matches('h3')) {
        corte = i;
        break;
      }
      letras += texto[i].textContent.length;
    }
    const resto = texto.slice(corte);
    const falta = resto.reduce((soma, b) => soma + b.textContent.length, 0);
    if (!falta || (m.fim && falta < SOBRA)) return;
    resto.forEach((b) => (b.hidden = true));
    const mais = el('button', 'mais-texto', 'Continuar lendo');
    mais.type = 'button';
    mais.onclick = () => {
      m.lidas = (m.lidas || 0) + 1;
      dobra(r, m);
      resto[0].tabIndex = -1;
      resto[0].focus({ preventScroll: true });
    };
    texto[corte - 1].after(mais);
  }

  // o mesmo desenho volta quando a resposta é redesenhada: a pessoa não perde o que já mexeu
  const DESENHADOS = new WeakMap();
  function poeDesenho(r, m) {
    if (!m.desenho) return;
    if (!DESENHADOS.has(m)) DESENHADOS.set(m, desenho(m.desenho));
    const d = DESENHADOS.get(m);
    if (!d || r.contains(d)) return;
    const pergunta = r.querySelector(':scope > .pergunta');
    if (pergunta) pergunta.before(d);
    else r.append(d);
  }

  function botoes(r, m) {
    if (!m.fim) return;
    poeDesenho(r, m);
    if (PLANO.test(m.q) && !$('abe').hidden && !r.querySelector('.abre-plano')) {
      const b = el('button', 'b abre-plano', 'Montar no calendário');
      b.type = 'button';
      b.title = 'Abre a aba Estudar, com dias para marcar e revisão na hora certa';
      b.onclick = () => abrePlano(m.q);
      r.append(b);
    }
    document.querySelectorAll('#pr .respostas').forEach((x) => x.remove()); // só a última mensagem tem
    if (!m.respostas?.length || CV.at(-1) !== m) return;
    const linha = el('div', 'respostas');
    linha.append(
      ...m.respostas.map((resposta) => {
        const b = el('button', 'op1', resposta);
        b.type = 'button';
        b.onclick = () => {
          linha.remove();
          manda1(resposta);
        };
        return b;
      }),
    );
    const outra = el('button', 'x', 'Escrever outra coisa');
    outra.type = 'button';
    outra.onclick = () => $('pq').focus();
    linha.append(outra);
    r.append(linha);
    fundo();
  }

  // citas redesenha a resposta inteira, às vezes depois do fim: os botões voltam junto
  const citas0 = citas;
  citas = (r, m) => {
    citas0(r, m);
    dobra(r, m);
    botoes(r, m);
  };
  const pe0 = pe;
  pe = (m, z) => {
    pe0(m, z);
    const r = z.previousElementSibling;
    if (!m.fim || !r) return;
    dobra(r, m);
    botoes(r, m);
  };
})();
