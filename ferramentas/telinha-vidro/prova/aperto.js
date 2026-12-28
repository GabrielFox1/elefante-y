// APERTO: a pessoa esta com o prazo curto de verdade (passo 'aperto'). Ele leva um susto, sua, corre e fuca em tudo ate achar.
// A graca e com ele, nunca com a pessoa: as falas acalmam. A procura pode durar 1 minuto: varia em 4 momentos e vai acalmando.
const APERTO = (() => {
  const Y = 99, SUSTO = 1.7, CHEGA = 3, ACHOU = 1.5, VOLTA = 9.6;
  const GOTA = { corpo: {}, k: 0, luz: { 90: '#6fc3ff', 91: '#ffffff' } };
  const acaso = (n) => { const v = Math.sin(n * 127.1) * 43758.5; return v - Math.floor(v); };

  function gota(x, y, r = 1.6) { if (y > 3 && y < Y - 2 && x > 3 && x < EL_L - 4) { oval(x, y, r, r * 1.35); pinta2(90, 91, 90, 0); } }
  // gotas que saltam da cabeca para os lados
  function sua(x, y, t, n, forca) {
    for (let i = 0; i < n; i++) { const k = (t * 0.8 + i / n) % 1, lado = i % 2 ? 1 : -1; if (k < 0.75) gota(x + lado * (8 + k * 24 * forca), y - Math.sin(k * 3.4) * 13 * forca + k * 9, 1.8 - k * 0.8); }
  }
  // folhas que ele joga para tras: sobem, giram, caem e ficam um pouco no chao
  function folhasVoando(t, n, de) {
    for (let i = 0; i < 9; i++) {
      const per = 4.6, u = t / per + i / 9, k = (u % 1), s = Math.floor(u) * 9 + i;
      if (acaso(s + 0.5) > n) continue;
      const fim = 24 + acaso(s) * 92, v = Math.min(1, k / 0.42), x = de + (fim - de) * v, y = Y - 12 + 8 * v - Math.sin(v * Math.PI) * (40 + acaso(s + 3) * 32);
      if (v < 1) girado(x, y, 3.6 + Math.abs(Math.cos(t * 3 + i)) * 2, 5, t * 2.4 + i, 7);
      else { const w = Math.round(12 * (1 - ate(k, 0.85, 1))); if (w > 2) { caixa(Math.round(fim - w / 2), Y - 3, w, 3, 1); caixa(Math.round(fim - w / 2) + 1, Y - 2, w - 2, 1, 7); } }
    }
  }
  function monte(x, t, mexe) {
    for (let i = 0; i < 11; i++) { const a = x + (acaso(i + 70) - 0.5) * 34, b = Y - 3 - (i % 4) * 4 - (mexe ? Math.max(0, Math.sin(t * 4 + i * 2)) * 1.4 : 0); girado(a, b, 6.5, 3, (acaso(i + 30) - 0.5) * 0.9, i % 4 === 3 ? CAPA(i) : 7); }
  }
  // o que ja serviu, empilhado: uma folha por fonte de verdade
  function servem(n) {
    const k = Math.min(9, n); for (let i = 0; i < k; i++) { caixa(12 + (i % 2), Y - 3 - i * 3, 18, 4, 1); caixa(13 + (i % 2), Y - 2 - i * 3, 16, 2, i % 3 ? 7 : 26); }
    if (n) numero2(n, n > 9 ? 13 : 18, Y - 17 - k * 3, 17);
  }

  function susto(t, x0) {
    const pulo1 = pulo(t, 0.12, 0.6), treme = t > 0.6 ? Math.sin(t * 17) * 1.1 : 0, x = x0 + treme;
    elefante({ x, y: Y - pulo1 * 13, cara: { ...CARA.surpreso, ab: 1.1, so: [-4, -0.35], bo: t < 1 ? 'o' : 'reta', or: 0.9, tr: [0.7 - pulo1 * 0.9, -0.12] }, am: -pulo1 * 0.08 + pulo(t, 0.58, 0.8) * 0.14, ol: pulo1 * 0.5 + (t > 0.6 ? Math.sin(t * 15) * 0.08 : 0), rabo: 0.9, tl: treme * 0.1, patas: pulo1 ? [[-5, 0], [-4, 0], [5, 0], [6, 0]] : undefined });
    sua(x + 14, Y - 48 - pulo1 * 13, t, 5, ate(t, 0.2, 0.8));
    if (t < 0.9) { const k = ate(t, 0.1, 0.35); for (const g of [-2.3, -1.57, -0.85]) risco(x + 14 + Math.cos(g) * 34, Y - 34 + Math.sin(g) * 32, x + 14 + Math.cos(g) * (34 + 9 * k), Y - 34 + Math.sin(g) * (32 + 9 * k), 8); }
  }
  function corrida(t, x0) {
    const k = EASEC(Math.min(1, t / (CHEGA - SUSTO))), x = x0 + (150 - x0) * k, vel = 1 - ate(k, 0.85, 1);
    elefante(corre(x, Y, t, vel, { cara: { ...CARA.surpreso, mini: 0, ox: 1, so: [-2, 0.2], bo: 'aberta', tr: [0.3, -0.16] } })); sua(x + 8, Y - 48, t * 1.3, 4, 1);
    for (const i of [0, 1, 2]) { const q = (t * 2 + i / 3) % 1; if (vel > 0.3) { oval(x - 24 - q * 12, Y - 2 - q * 6, 3 * (1 - q), 3 * (1 - q)); pinta2(16, 16, 16, 0); } }
  }
  // t: segundos procurando. Depois de uns 20 s ele fica mais calmo e joga menos folha
  function procura(t, liv) {
    const calma = ate(t, 12, 28), u = t % VOLTA, n = Math.floor(t / VOLTA), resp = Math.sin(t * 2.6) * 0.014, cava = u < 4, livroNaMao = u >= 4 && u < 6, le = u >= 6 && u < 8.6;
    monte(192, t, cava); folhasVoando(t, 0.95 - calma * 0.45, 176);
    if (cava) {
      const w = t * 5.4, p = pulo(u, 3.4, 4);
      elefante({ x: 150 + Math.sin(w * 0.5) * 1.5, y: Y, cara: { ...CARA.concentrado, oculos: 0, ab: 1, ox: 1, oy: 1.6, so: [-2, 0.15], bo: 'aberta', tr: [0.75 + Math.sin(w) * 0.22 - p * 0.6, 0.02], or: 0.3, ca: 0.2 - p * 0.2 }, inc: 0.13 - p * 0.1, am: resp + Math.max(0, Math.sin(w)) * 0.03, ol: Math.sin(w - 1) * 0.14, rabo: 0.8 + Math.sin(w * 0.7) * 0.3, patas: [[0, 0], [0, 0], [6 + Math.sin(w) * 5, Math.max(0, Math.cos(w)) * 6], [6 - Math.sin(w) * 5, Math.max(0, -Math.cos(w)) * 6]] });
      sua(162, Y - 46, t * 0.8, calma > 0.5 ? 1 : 3, 0.7);
    } else if (livroNaMao) {
      const v = u - 4, joga = ate(v, 1.15, 1.45), voa = ate(v, 1.35, 1.95), p = elefante({ x: 150, y: Y, cara: { ...CARA.curioso, ox: v < 1.1 ? 1 : -1, oy: 0.4, tr: [0.35 - joga * 1.7 + voa * 1.1, -0.13 + joga * 0.16 - voa * 0.1], bo: 'reta' }, am: resp - joga * 0.04 * (1 - voa), inc: -pulo(v, 1.15, 1.9) * 0.12, ol: pulo(v, 1.15, 1.9) * 0.4, rabo: 0.5 });
      const c = CAPA(n + 1); if (v < 1.15) livro(p[0] + 14, p[1] - 5, ((v * 1.8) % 1) / 0.8, c); else if (voa < 1) girado(178 - voa * 116, Y - 62 - Math.sin(voa * Math.PI) * 22 + voa * voa * 58, 8, 5, -voa * 5, c);
    } else if (le) {
      const v = u - 6, lin = (v * 0.7) % 1, p = elefante({ x: 150, y: Y, cara: { ...CARA.concentrado, oculos: 1, ox: 0.2 + lin * 0.8, oy: 0.4, tr: [0.35, -0.13], bo: v > 2 ? 'sorriso' : 'reta' }, am: resp, ca: pulo(v, 2, 2.5) * 0.08, ol: Math.sin(t * 1.5) * 0.05, rabo: 0.3 + Math.sin(t * 2) * 0.2 });
      folhaAberta(p[0] + 7, p[1] + 9, 1);
    } else {
      const v = u - 8.6; elefante({ x: 150, y: Y, cara: { ...CARA.calmo, pisca: v > 0.3 && v < 0.75, so: [-3, -0.2], bo: 'o', tr: [-0.5, -0.16] }, am: resp + pulo(v, 0.2, 0.9) * 0.05, rabo: 0.3 }); gota(176, Y - 44 + v * 26, 1.8);
      const q = ate(v, 0.35, 0.95); oval(174 + q * 12, Y - 30 - q * 3, 3 * (1 - q) + 0.5, 2.4 * (1 - q) + 0.5); pinta2(16, 16, 16, 0);
    }
    servem(liv);
  }
  function achou(t, liv) {
    const h = pulo(t, 0.05, 0.5) + pulo(t, 0.5, 0.85) * 0.5; monte(192, 0, false);
    const p = elefante({ x: 150, y: Y - h * 8, cara: { ...CARA.feliz, tr: [-0.25, -0.12] }, am: -h * 0.06 + pulo(t, 0.46, 0.6) * 0.1, ol: h * 0.3, rabo: 0.8 + Math.sin(t * 12) * 0.3 });
    folhaAberta(p[0] + 5, p[1] + 6, 1); const r = 15 + ate(t, 0, 0.5) * 6;
    for (let i = 0; i < 9; i++) { const g = i * 0.7 + 0.2, a = p[0] + 5 + Math.cos(g) * r, b = p[1] - 4 + Math.sin(g) * r; if (b > 6 && b < Y - 6) risco(a, b, a + Math.cos(g) * 5, b + Math.sin(g) * 5, 90); }
    servem(liv);
  }

  // fases: 'susto', 'corrida', 'procura', 'achou'. x0: onde ele estava. sujo: veio do piripaque
  const comeca = (lendo, { sujo = 0, direto = 0 } = {}) => ({ quem: APERTO, t: 0, fase: direto ? 'procura' : 'susto', x0: lendo === 'livro' ? 150 : 84, sujo, calmo: CALMA.matches || !animado() });
  const vai = (M, fase) => { M.fase = fase; M.t = 0; };
  function anda(M, d, apressa, e) {
    const pronto = apressa || e.alvo > 1, v = apressa ? 1.7 : 1; M.t += d * v;
    if (M.fase === 'susto') { if (M.t >= (apressa ? 0.9 : SUSTO)) vai(M, apressa || M.x0 === 150 ? 'procura' : 'corrida'); }
    else if (M.fase === 'corrida') { if (M.t >= CHEGA - SUSTO) vai(M, 'procura'); }
    else if (M.fase === 'procura') { if (pronto && M.t > (apressa ? 0.2 : 1.6)) vai(M, 'achou'); }
    else return M.t >= ACHOU;
    return false;
  }
  function fala(M, e) {
    if (M.fase === 'susto') return 'Eita! Deixa comigo.'; if (M.fase === 'corrida') return 'Vou correr atrás disso';
    if (M.fase === 'achou') return e.liv.length ? 'Achei coisa boa!' : 'Já sei por onde começar';
    const k = e.m.P.at(-1)?.[0], n = e.liv.length; return k === 'lendo' && n ? 'Lendo: ' + e.liv[Math.floor(M.t / 4) % n] : k === 'relatos' ? 'Vendo como outras pessoas resolveram' : k === 'filtra' ? 'Separando o que serve' : 'Fuçando em tudo';
  }
  function cena(X, fase, t, x0, liv, sujo, cor, esc) {
    EL_B.fill(0); SUPER = 0; PELE = sujo ? { ...MAL.suja, luz: GOTA.luz } : GOTA; CHAM = sujo ? 1 : 0;
    caixa(0, Y, EL_L, 1, 17); estante2(226, Y, fase === 'procura' || fase === 'achou' ? 9 : 2);
    if (fase === 'susto') susto(t, x0); else if (fase === 'corrida') corrida(t, x0); else if (fase === 'procura') procura(t, liv); else achou(t, liv);
    mostra2(X, cor, esc, 0);
  }
  // parado: o quadro so muda quando a fala muda
  const POSE_AP = { susto: 0.9, corrida: 0.5, procura: 7, achou: 0.9 };
  function desenha(M, X, cor, esc, e) {
    const s = fala(M, e); if (M.calmo && M.ult === s) return s; M.ult = s;
    cena(X, M.calmo && M.fase === 'corrida' ? 'procura' : M.fase, M.calmo ? POSE_AP[M.fase] : M.t, M.x0, e.liv.length, M.sujo, cor, esc); return s;
  }
  return { comeca, anda, desenha, cena, estado: () => '' };
})();
