// ESCOLHAS DA PESSOA: moram na pasta do programa; o navegador é só a cópia rápida. Roda antes de tudo.
(() => {
  const E = window.ESCOLHAS;
  if (!E) return;
  const DA_CONVERSA = ['ey-cid', 'ey-cv', 'ey-cvid', 'ey-filas', 'ey-depois', 'ey-casa'];
  const minhas = () => Object.keys(localStorage).filter((k) => k.startsWith('ey-') && !DA_CONVERSA.includes(k));
  try {
    // outro programa usou este endereço, ou o navegador foi limpo: valem as desta instalação
    if (localStorage.getItem('ey-casa') !== E.casa && E.valem) {
      Object.keys(localStorage).filter((k) => k.startsWith('ey-')).forEach((k) => localStorage.removeItem(k));
      Object.entries(E.valem).forEach(([k, v]) => localStorage.setItem(k, v));
    }
    localStorage.setItem('ey-casa', E.casa);
  } catch {
    return;
  }
  let espera = 0;
  let ultimo = '';
  const manda = () => {
    clearTimeout(espera);
    espera = 0;
    const corpo = JSON.stringify({ escolhas: Object.fromEntries(minhas().map((k) => [k, localStorage.getItem(k)])) });
    if (corpo === ultimo) return;
    ultimo = corpo;
    fetch('/escolhas', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: corpo, keepalive: corpo.length < 60000 }).catch(() => (ultimo = ''));
  };
  const logo = () => {
    clearTimeout(espera);
    espera = setTimeout(manda, 700);
  };
  for (const nome of ['setItem', 'removeItem']) {
    const era = Storage.prototype[nome];
    Storage.prototype[nome] = function (k, ...resto) {
      era.call(this, k, ...resto);
      if (this === localStorage && String(k).startsWith('ey-') && !DA_CONVERSA.includes(k)) logo();
    };
  }
  addEventListener('pagehide', () => espera && manda()); // fechou logo depois de mudar
  if (!E.valem) logo(); // quem já usava: leva para a pasta o que estava só no navegador
})();
