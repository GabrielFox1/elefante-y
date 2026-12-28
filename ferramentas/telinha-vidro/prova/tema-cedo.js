// TEMA: Automático segue o Windows; Claro e Escuro valem sobre ele. Roda antes da primeira pintura, para não piscar.
var TEMA = 'auto';
var pintaTema;
(() => {
  const real = window.matchMedia.bind(window);
  const ouvem = [];
  const guardado = (k, v) => {
    try {
      return JSON.parse(localStorage.getItem(k)) || v;
    } catch {
      return v;
    }
  };
  const escuroNoWindows = real('(prefers-color-scheme:dark)');
  const estaEscuro = () => (TEMA === 'auto' ? escuroNoWindows.matches : TEMA === 'escuro');
  // quem pergunta ao navegador se está escuro recebe a escolha da pessoa
  window.matchMedia = (q) => {
    if (!q.includes('prefers-color-scheme')) return real(q);
    const querEscuro = q.includes('dark');
    return {
      media: q,
      get matches() {
        return estaEscuro() === querEscuro;
      },
      addEventListener: (_, f) => ouvem.push(f),
      removeEventListener: (_, f) => ouvem.splice(ouvem.indexOf(f) >>> 0, 1),
    };
  };
  const avisa = () => ouvem.slice().forEach((f) => f({ matches: estaEscuro() }));
  escuroNoWindows.addEventListener('change', () => TEMA === 'auto' && avisa());

  const regras = new Map(); // regra do CSS -> como ela era
  // há regra de cor dentro de outra regra (o vidro): entra em todas
  const junta = (lista) =>
    [...lista].forEach((r) => {
      if (r.media?.mediaText.includes('prefers-color-scheme')) regras.set(r, regras.get(r) || r.media.mediaText);
      if (r.media) junta(r.cssRules);
    });
  pintaTema = (tema) => {
    TEMA = ['claro', 'escuro'].includes(tema) ? tema : 'auto';
    [...document.styleSheets].forEach((folha) => junta(folha.cssRules));
    regras.forEach((era, r) => {
      const vale = era.includes('dark') === (TEMA === 'escuro');
      r.media.mediaText = TEMA === 'auto' ? era : vale ? 'all' : 'not all';
    });
    document.documentElement.style.colorScheme = { claro: 'light', escuro: 'dark' }[TEMA] || '';
    avisa();
  };
  pintaTema(guardado('ey-tema', 'auto'));
  const cor = guardado('ey-cor', 'azul');
  if (cor !== 'azul') document.documentElement.dataset.cor = cor;
})();
