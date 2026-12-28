// PIRIPAQUE: a pergunta e quase impossivel (passo 'maluco' do servidor). Ele estranha, rele, o olho gira, as letras fogem,
// a imagem falha, ele fica vermelho, incha, explode e sai chamuscado e decidido. Fica junto do elefantinho.js e do diretor.js.
// Nada aqui pisca: o vermelho sobe uma vez so, a explosao e um clarao so, e as falhas mexem de lugar, nao de brilho.
const MAL = (() => {
  const OLHO = 1.4, FALHA = 3, INCHA = 4.2, BUM = 5.4, FIM = 7.6, Y = 99;
  const QUENTE = { 2: '#e0202c', 3: '#ff7a6a', 4: '#96101f', 5: '#ffb0a4', 18: '#7a0d1a' };
  const FULIGEM = { 2: '#5c5a60', 3: '#8a868c', 4: '#3e3c42', 5: '#8d7f82', 18: '#35333a' };
  const LUZ = { 90: '#ff2d38', 91: '#ffffff', 92: '#ff7b66', 93: '#ffd9d2', 94: '#c20f24', 95: '#4a0710' };
  const LETRAS = { A: '010101111101101', E: '111100110100111', R: '110101110101101', K: '101101110101101', X: '101101010101101', $: '011110111011110', '?': '110001010000010', 7: FONTE3[7], 4: FONTE3[4] };
  const pele = (k) => (k < BUM ? { corpo: QUENTE, k: ate(k, INCHA - 0.3, BUM - 0.2), luz: LUZ } : { corpo: FULIGEM, k: 1, luz: LUZ });
  const suja = { corpo: FULIGEM, k: 0.85, luz: {} };
  const acaso = (n) => { const v = Math.sin(n * 91.7) * 4375.5; return v - Math.floor(v); };

  function letra(qual, x, y, c, g = 1) {
    [...LETRAS[qual]].forEach((b, i) => { if (b === '1') caixa(Math.round(x + (i % 3) * g), Math.round(y + ((i / 3) | 0) * g), g, g, c); });
  }
  // as letras saem da pagina e rodam em volta da cabeca dele
  function letrasSoltas(px, py, x, k, t, some) {
    const nomes = Object.keys(LETRAS);
    for (let i = 0; i < 15; i++) {
      const v = EASE(Math.min(1, Math.max(0, k * 1.9 - i * 0.06)));
      if (v <= 0 || i / 15 < some) continue;
      const g = i * 0.42 * 2 + t * (1.5 + (i % 3) * 0.5), r = 40 + (i % 4) * 7;
      const a = px + (x + 6 + Math.cos(g) * r - px) * v, b = py + (Y - 42 + Math.sin(g) * r * 0.62 - py) * v;
      if (a > 3 && a < EL_L - 9 && b > 2 && b < Y - 8) letra(nomes[(i + Math.floor(t * 2 + i * 0.3)) % nomes.length], a, b, i % 4 ? 16 : 7, i % 3 ? 1 : 2);
    }
  }
  function espiral([x, y, r], t, lado) {
    for (let i = 0; i < 34; i++) { const g = i * 0.42 * lado + t * 7 * lado, d = (i / 34) * (r + 0.6); ponha(Math.round(x + Math.cos(g) * d), Math.round(y + Math.sin(g) * d * 1.15), 8); }
  }
  function fumaca(x, y, t, n, forca = 1) {
    for (let i = 0; i < n; i++) { const k = (t * 0.55 + i / n) % 1, r = (1.5 + k * 4) * forca; if (r > 0.6) { oval(x + Math.sin(i * 2.3 + k * 4) * (3 + k * 7), y - k * 30, r * (1.1 - k * 0.5), r * (1 - k * 0.5)); pinta2(16, 16, 17, 0); } }
  }
  // incha: aumenta o boneco a partir do chao, sem mexer no resto do desenho
  function desenhaBoneco(p, g) {
    const antes = EL_B.slice(); EL_B.fill(0);
    const r = elefante0(p), so = EL_B.slice(); EL_B.set(antes);
    for (let y = 0; y < EL_A; y++) for (let x = 0; x < EL_L; x++) {
      const a = Math.round(p.x + (x - p.x) / g), b = Math.round(p.y + (y - p.y) / g), c = a >= 0 && b >= 0 && a < EL_L && b < EL_A ? so[b * EL_L + a] : 0;
      if (c) EL_B[y * EL_L + x] = c;
    }
    return [p.x + (r[0] - p.x) * g, p.y + (r[1] - p.y) * g];
  }
  // fatias fora do lugar e cores separadas. A posicao muda 4 vezes por segundo do relogio de verdade, mesmo com a cena apressada: assim nada pisca mais de 3 vezes por segundo
  function falha(X, f) {
    if (f <= 0) return;
    const A = X.getImageData(0, 0, EL_L, EL_A), B = X.createImageData(EL_L, EL_A), a = A.data, b = B.data, q = Math.floor(seg() * 4), cor = Math.round(1 + f * 3);
    for (let y = 0; y < EL_A; y++) {
      const n = Math.floor((y + (q % 3) * 3) / 9), s = acaso(q * 3.1 + n) < 0.55 * f ? Math.round((acaso(q + n * 7.7) - 0.5) * 44 * f) : 0;
      for (let x = 0; x < EL_L; x++) {
        const o = (y * EL_L + x) * 4, le = (d) => { const u = x - s + d; return u < 0 || u >= EL_L ? -1 : (y * EL_L + u) * 4; }, r = le(cor), m = le(0), z = le(-cor);
        const ar = r < 0 ? 0 : a[r + 3], am = m < 0 ? 0 : a[m + 3], az = z < 0 ? 0 : a[z + 3];
        b[o + 3] = am || Math.max(ar, az) * 0.75; if (!b[o + 3]) continue;
        b[o] = ar ? a[r] : am ? a[m] * 0.4 : 0; b[o + 1] = am ? a[m + 1] : az ? a[z + 1] * 0.8 : 0; b[o + 2] = az ? a[z + 2] : am ? a[m + 2] * 0.6 : 0;
        if (!am) { if (ar) b[o] = 255; else { b[o + 1] = 210; b[o + 2] = 230; } }
      }
    }
    X.putImageData(B, 0, 0);
  }
  // t: segundos da cena; lendo: 'livro' na biblioteca ou 'carta' no comeco. devolve a legenda
  function cena(X, t, lendo, cor, esc) {
    EL_B.fill(0); SUPER = 0;
    const C = CARA, naLivraria = lendo === 'livro', x = naLivraria ? 158 : 84, rele = t < OLHO, gira = ate(t, OLHO, OLHO + 0.5), f = ate(t, FALHA, FALHA + 0.35) * (1 - ate(t, INCHA, INCHA + 0.5));
    const raiva = ate(t, INCHA - 0.3, BUM), foi = t >= BUM, depois = t - BUM, lev = foi ? pulo(depois, 0, 0.7) * 20 : 0;
    PELE = pele(t); CHAM = foi ? 1 : 0;
    caixa(0, Y, EL_L, 1, 17); estante2(226, Y, naLivraria ? 3 : 0);
    if (!foi) {
      const lin = (t * 1.5) % 1, treme = Math.sin(t * 17) * (0.5 * gira + 1.5 * raiva), pg = naLivraria ? [202, Y - 14] : [x + 40, Y - 40];
      const cara = rele
        ? { ...C.curioso, oculos: 1, ab: t > 0.7 ? 0.72 : 1, ox: t < 0.55 ? 1 : -1 + lin * 2, oy: naLivraria ? 1.2 : 0.5, so: [-3, t > 0.7 ? 0.3 : -0.1], bo: 'reta', tr: naLivraria ? [1.35, -0.28] : [0.35, -0.13], ca: 0.1 }
        : { ...C.surpreso, ox: 0, oy: 0, so: [raiva > 0.3 ? 0 : -4, raiva > 0.3 ? 0.4 : -0.3], bo: raiva > 0.3 ? 'reta' : 'aberta', tr: [0.5 - raiva * 0.9, -0.1 - raiva * 0.12], or: 0.6 + raiva * 0.4 };
      OLHOS.length = 0;
      const g = 1 + raiva * 0.3 + Math.sin(t * 15) * 0.015 * raiva, p = { x: x + treme, y: Y, cara, am: -raiva * 0.05 + Math.sin(t * 3) * 0.012, ca: rele ? pulo(t, 0.55, 1.3) * 0.12 : Math.sin(t * 9) * 0.08 * (1 - raiva), ol: Math.sin(t * 12) * 0.25 * gira, rabo: 0.3 + raiva + Math.sin(t * 13) * 0.4 * gira, tl: Math.sin(t * 8) * 0.25 * gira * (1 - raiva), pisca: 0 };
      if (naLivraria) livro(202, Y - 13, rele ? 0 : (t * 2.2) % 1, 13);
      const ponta = desenhaBoneco(p, g);
      if (!naLivraria) { carta(x + 72, Y - 7); if (raiva < 0.6) folhaAberta(ponta[0] + 7, ponta[1] + 9, 1); }
      if (!rele) OLHOS.forEach(([a, b, r], i) => { const q = [p.x + (a - p.x) * g, p.y + (b - p.y) * g, r * g]; oval(q[0] + 0.5, q[1] + 0.5, q[2], q[2] * 1.2); pinta2(7, 7, 7, 1); if (raiva < 0.75) espiral(q, t, i ? -1 : 1); else { oval(q[0] + 0.5, q[1] + 0.5, 1.2, 1.4); pinta2(8, 8, 8, 0); } });
      if (rele && t > 0.6) letra('?', x + 14, Y - 72 - ate(t, 0.6, 0.85) * 8, 7, 3);
      if (!rele) letrasSoltas(pg[0], pg[1], x, ate(t, OLHO, FALHA), t, raiva * 1.2);
      if (raiva > 0.2) { fumaca(x - 14, Y - 50 * g, t * 1.8, 4, raiva); fumaca(x + 32, Y - 52 * g, t * 1.8 + 0.4, 4, raiva); }
      if (raiva > 0.5) raios(x + 6, Y - 32, 46, 3, t * 0.4);
    } else {
      const k = ate(depois, 0, 0.75), firme = ate(depois, 0.95, 1.3);
      // um clarao so: cresce branco, vira anel vermelho e some
      if (k < 1) {
        for (let i = 0; i < 48; i++) { const g = i * 0.131, r = 12 + k * 150 * (0.6 + (i * 7 % 5) * 0.12), l = (1 - k) * 40, a = x + 4 + Math.cos(g) * r, b = Y - 32 + Math.sin(g) * r * 0.62, c = a + Math.cos(g) * l, d = b + Math.sin(g) * l * 0.62; if ([a, c].every((q) => q > 2 && q < EL_L - 3) && [b, d].every((q) => q > 2 && q < Y - 1)) { risco(a, b, c, d, [90, 91, 92, 94][i % 4]); risco(a, b + 1, c, d + 1, i % 2 ? 91 : 90); } }
        const r = 46 * (1 - ate(depois, 0.12, 0.6)); if (r > 3) { oval(x + 4, Y - 32, r * 1.25, r * 0.8); pinta2(91, 91, 93, 90); }
        for (const m of [0, 0.18]) { const u = Math.max(0, k - m) * 170; if (u > 5) for (let g = 0; g < 6.283; g += 0.012) { const a = x + 4 + Math.cos(g) * u, b = Y - 30 + Math.sin(g) * u * 0.55; if (a > 1 && b > 1 && a < EL_L - 2 && b < Y) ponha(a, b, m ? 90 : 91); } }
      }
      if (depois > 0.1) {
        const tonto = 1 - firme;
        elefante0({ x: x + Math.sin(depois * 6) * 2 * tonto, y: Y - lev, cara: firme > 0.5 ? { ...C.concentrado, oculos: 0, ab: 0.85, ox: 1, oy: 0, so: [0, 0.4], bo: 'reta', tr: [0.2, -0.16], or: 0.25 } : { ...C.surpreso, tr: [1.2, -0.05], or: 0.7 }, am: pulo(depois, 0.68, 0.9) * 0.18 - pulo(depois, 1, 1.35) * 0.05, ca: Math.sin(depois * 6) * 0.07 * tonto, ol: Math.sin(depois * 5) * 0.12, rabo: 0.4 + firme * 0.6, pisca: depois > 0.72 && depois < 0.9 });
        fumaca(x + 14, Y - 58 - lev, depois + 0.3, 5, 0.8); fumaca(x - 16, Y - 40 - lev, depois + 0.1, 3, 0.6);
      }
      // cinza e pedacinhos caindo
      for (let i = 0; i < 16; i++) { const v = 40 + acaso(i) * 90, g = -0.3 - acaso(i + 9) * 2.5, a = x + Math.cos(g) * v * depois, b = Y - 30 + Math.sin(g) * v * depois + 90 * depois * depois; if (b < Y - 2 && a > 2 && a < EL_L - 4 && b > 1) caixa(Math.round(a), Math.round(b), 2, 2, i % 3 ? 17 : 90); }
      caixa(x + 34, Y - 2, 14, 2, 17); caixa(x + 38, Y - 4, 6, 2, 17);
    }
    mostra2(X, cor, esc, 0); falha(X, f);
    return t < OLHO ? 'Peraí… é isso mesmo?' : t < FALHA ? 'Isso n4o f4z s3nt1do…' : t < INCHA ? 'D3u t1lt n3le!' : t < BUM ? 'Ele vai explodir…' : t < BUM + 1 ? 'CABUM!' : 'Quase impossível? Vou tentar!';
  }
  // sem animacao: uma careta e a cor, parado
  function careta(X, cor, esc) {
    EL_B.fill(0); SUPER = 0; CHAM = 0; PELE = { corpo: QUENTE, k: 0.75, luz: LUZ };
    caixa(0, Y, EL_L, 1, 17); estante2(226, Y, 0);
    elefante0({ x: 84, y: Y, cara: { ...CARA.surpreso, so: [-1, 0.4], bo: 'reta', tr: [0.3, -0.2] }, rabo: 0.6 });
    letra('?', 104, Y - 82, 7, 3); mostra2(X, cor, esc, 0);
    return 'Quase impossível? Vou tentar!';
  }

  // ---- fora do desenho: a borda da janela, as pecas que saem do lugar e os estilhacos ----
  let fora = [];
  function borda(ms) {
    const d = document.createElement('div'); d.className = 'pulso brava'; d.setAttribute('aria-hidden', 'true'); document.body.append(d); fora.push(d);
    const sobe = ms * 0.5 / (ms + 1300);
    d.animate([{ opacity: 0 }, { opacity: 0.55, offset: sobe }, { opacity: 0.9, offset: ms / (ms + 1300) + 0.04 }, { opacity: 0 }], { duration: ms + 1300, easing: 'linear' }).onfinish = () => d.remove();
  }
  // o campo de pergunta fica parado: e la que esta o Parar
  function pecas(ms) {
    for (const e of document.querySelectorAll('.barra nav,#rap,#cl2>*,#nv,.bus,#np,#iasb,#cfb,.fcard')) {
      const K = Array.from({ length: 7 }, (_, i) => ({ translate: i % 6 ? `${Math.round((Math.random() - 0.5) * 14)}px 0` : '0 0', easing: 'steps(1)' }));
      e.animate(K, { duration: ms });
    }
  }
  function estilhacos(cx, cy) {
    const c = document.createElement('canvas'), X = c.getContext('2d'), W = innerWidth, H = innerHeight, p = 0.7; c.className = 'pdf'; c.id = 'pdm'; c.setAttribute('aria-hidden', 'true'); c.width = W * p; c.height = H * p; X.scale(p, p); c.popover = 'manual'; document.body.append(c); fora.push(c); try { c.showPopover(); } catch {}
    const L = Math.max(W, H) * 0.7, S = Array.from({ length: 80 }, (_, i) => ({ a: Math.random() * 6.283, v: (0.25 + Math.random()) * L, r: 3 + Math.random() * 9, g: Math.random() * 6, w: (Math.random() - 0.5) * 16, c: ['#ff2d38', '#ffffff', '#c20f24', '#ff7b66'][i % 4] })), t0 = performance.now();
    const f = (n) => {
      const t = Math.max(0, (n - t0) / 1000); if (t > 1.6 || !c.isConnected) return c.remove();
      X.clearRect(0, 0, W, H); const v = 1 - Math.exp(-t * 3);
      for (const [at, q] of [[0, '#ffffff'], [0.1, '#ff2d38']]) { const u = t - at; if (u <= 0 || u > 1) continue; X.globalAlpha = 1 - u; X.strokeStyle = q; X.lineWidth = 7 * (1 - u) + 1; X.beginPath(); X.arc(cx, cy, L * 1.1 * (1 - Math.exp(-u * 2.6)), 0, 7); X.stroke(); }
      for (const s of S) { const x = cx + Math.cos(s.a) * s.v * v, y = cy + Math.sin(s.a) * s.v * v + t * t * 160, g = s.g + s.w * t, a = Math.cos(g) * s.r, b = Math.sin(g) * s.r; X.globalAlpha = Math.max(0, 1 - t / 1.6); X.fillStyle = s.c; X.beginPath(); X.moveTo(x + a, y + b); X.lineTo(x - b * 0.6, y + a * 0.6); X.lineTo(x - a, y - b); X.fill(); }
      requestAnimationFrame(f);
    };
    requestAnimationFrame(f);
  }
  // som feito em codigo: chiado que desafina e um baque. So quando ha chave de som a vista e ela esta ligada
  let AC = null;
  function som(tipo, seg) {
    const chave = document.getElementById('smp'); if (!chave || chave.hidden || !somLig) return;
    try {
      AC ??= new AudioContext(); const t = AC.currentTime, v = AC.createGain(); v.connect(AC.destination);
      if (tipo === 'falha') { const o = AC.createOscillator(); o.type = 'square'; for (let i = 0; i < 9; i++) o.frequency.setValueAtTime(90 + acaso(i + 3) * 520, t + (i * seg) / 9); v.gain.setValueAtTime(0.035, t); v.gain.linearRampToValueAtTime(0, t + seg); o.connect(v); o.start(t); o.stop(t + seg); return; }
      const b = AC.createBuffer(1, AC.sampleRate, AC.sampleRate), d = b.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * Math.exp(-i / d.length * 7);
      const r = AC.createBufferSource(), q = AC.createBiquadFilter(); r.buffer = b; q.type = 'lowpass'; q.frequency.setValueAtTime(1800, t); q.frequency.exponentialRampToValueAtTime(90, t + 0.7); v.gain.value = 0.3; r.connect(q).connect(v); r.start(t);
    } catch {}
  }
  function limpa() { fora.forEach((e) => e.remove()); fora = []; }

  // ---- o relogio da cena. Com o texto chegando, o que falta passa em 2,6 s ----
  const calmo = () => CALMA.matches || !animado();
  const comeca = (lendo) => ({ quem: MAL, sujo: calmo() ? 0 : 1, t: 0, v: 1, lendo, calmo: calmo(), fim: calmo() ? 2.6 : FIM });
  function anda(M, d, apressa, e) {
    const aVista = e.ve, canvas = e.X.canvas;
    if (apressa && !M.pressa) { M.pressa = 1; M.v = Math.max(1, (M.fim - M.t) / 2.6); }
    const antes = M.t; M.t += d * M.v; const passou = (q) => antes < q && M.t >= q;
    if (M.calmo) return M.t >= M.fim;
    if (passou(FALHA)) { som('falha', (INCHA - FALHA) / M.v); if (aVista) pecas(((INCHA - FALHA) * 1000) / M.v); }
    if (passou(INCHA) && aVista) borda(((BUM - INCHA) * 1000) / M.v);
    if (passou(BUM)) { som('bum'); if (aVista) { const r = canvas.getBoundingClientRect(), w = r.width / EL_L; estilhacos(r.left + (M.lendo === 'livro' ? 162 : 88) * w, r.top + (Y - 32) * w); } }
    return M.t >= M.fim;
  }
  const desenha = (M, X, cor, esc) => (M.calmo ? careta(X, cor, esc) : cena(X, M.t, M.lendo, cor, esc));
  const estado = (M) => (M.calmo ? '' : M.t >= OLHO && M.t < INCHA ? 'tilt' : M.t >= INCHA && M.t < BUM + 1 ? 'brava' : '');
  return { comeca, anda, desenha, estado, limpa, suja, cena, careta, FIM };
})();
