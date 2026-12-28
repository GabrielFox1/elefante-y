// ACESSÍVEL: teclado, leitor de tela e gente que enxerga pouco. Medido em testes-rapidos/usuario/ACESSIBILIDADE.md
(() => {
  // o leitor de tela ouve a resposta uma vez, no fim, e não cada pedaço dela
  $('pr').removeAttribute('aria-live');
  const voz = el('p', 'vh');
  voz.setAttribute('role', 'status');
  document.body.append(voz);
  let lida = null;
  const pe0 = pe;
  pe = (m, z) => {
    pe0(m, z);
    if (!m.fim || m === lida || enviando !== m) return;
    lida = m;
    voz.textContent = 'Resposta: ' + (z.previousElementSibling?.querySelector('.bl')?.textContent || m.r).slice(0, 400);
  };

  // janela que se abriu de dentro de Opções: ao fechar, o foco volta para o botão Opções
  document.querySelectorAll('dialog').forEach((d) =>
    d.addEventListener('close', () =>
      setTimeout(() => {
        if (document.activeElement === document.body) ($('qa').hidden ? document.querySelector('.barra nav button') : $('bo')).focus();
      }, 30),
    ),
  );

  // Ajustes do mapa e lista de conversas na janela estreita: o foco entra, e Esc fecha
  $('en').addEventListener('click', () => {
    if (!$('aj').hidden) $('aj').querySelector('button, input, select')?.focus();
  });
  $('cs')?.addEventListener('click', () => {
    if (!larga.matches) setTimeout(() => $('nv').offsetParent && $('nv').focus(), 60);
  });
  document.addEventListener('keydown', (e) => {
    if (e.key !== 'Escape' || document.querySelector('dialog[open], :popover-open')) return;
    if (!$('m').hidden && !$('aj').hidden) {
      $('en').click();
      $('en').focus();
    } else if (!larga.matches && $('cp').contains(document.activeElement)) {
      gaveta(false, 0);
      $('cs')?.focus();
    }
  });

  // "Abrir" sozinho não diz o quê; e a barra de baixar também precisa de nome
  const nomeia = () => {
    document.querySelectorAll('#r button').forEach((b) => {
      if (b.textContent !== 'Abrir' || b.hasAttribute('aria-label')) return;
      const nome = b.closest('details, .fo, .gr, article, div')?.querySelector('b, h3')?.textContent;
      if (nome) b.setAttribute('aria-label', 'Abrir ' + nome);
    });
    document.querySelectorAll('progress:not([aria-label])').forEach((p) => {
      p.setAttribute('aria-label', 'Baixando ' + (p.closest('.adi, #faixa')?.querySelector('b')?.textContent || ''));
    });
  };
  new MutationObserver(nomeia).observe(document.querySelector('main'), { childList: true, subtree: true });

  // a lista de ferramentas é refeita a cada segundo enquanto baixa: o foco volta para o mesmo botão
  let focado = null;
  document.addEventListener('focusin', (e) => (focado = e.target.closest?.('#fr button')?.getAttribute('aria-label') || null));
  new MutationObserver(() => {
    if (!focado || document.activeElement !== document.body) return;
    [...document.querySelectorAll('#fr button')].find((b) => b.getAttribute('aria-label') === focado)?.focus({ preventScroll: true });
  }).observe($('fr'), { childList: true, subtree: true });
})();
