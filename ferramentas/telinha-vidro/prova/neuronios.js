// MAPA DE NEURÔNIOS: um estilo a mais, ao lado do Normal (ele pediu em 28/12/2026: o antigo fica). Cada coluna é um neurônio grande, cada texto um menor; os ramos crescem em curva e afinam.
// O desenho grande só refaz quando algo muda. Os impulsos correm numa folha por cima, que limpa só o pedaço por onde passaram:
// é o que deixa leve num notebook sem placa de vídeo. Sem impulso no ar, nada roda.
(() => {
  const QUADRO = 1000 / 30;
  const NASCE = 1300; // ms para um neurônio novo crescer os ramos
  const MUITOS = 220; // daqui para cima, menos enfeite por ponto
  const parado = () => calma || !animado();
  const aperta = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
  const macio = (v) => ((v = aperta(v)), v * v * (3 - 2 * v));

  // ---- cores: uma família em volta da cor do programa ----
  let paleta = null;
  function matiz(cor) {
    X.fillStyle = '#000';
    X.fillStyle = cor;
    const [r, g, b] = [1, 3, 5].map((i) => parseInt(String(X.fillStyle).slice(i, i + 2), 16) / 255);
    const [M, m] = [Math.max(r, g, b), Math.min(r, g, b)], d = M - m;
    const h = !d ? 0 : M === r ? ((g - b) / d) % 6 : M === g ? (b - r) / d + 2 : (r - g) / d + 4;
    return { h: Math.round(h * 60 + 360) % 360, s: d < 0.08 ? 6 : 82 };
  }
  const VARIA = [0, 18, -18, 9, -28, 27];
  function acertaPaleta(cs, tinta) {
    const ac = cs.getPropertyValue('--ac').trim(), chave = ac + tinta + A.cores;
    if (paleta?.chave === chave) return;
    X.fillStyle = tinta;
    const claroNaTinta = parseInt(String(X.fillStyle).slice(1, 3), 16) > 128;
    paleta = { chave, escuro: claroNaTinta, base: matiz(ac), por: new Map() };
  }
  // cada coluna puxa um pouco para um lado; os textos dela seguem
  function corDe(n) {
    let c = paleta.por.get(n.cor);
    if (!c) {
      const i = Math.max(0, CORES.indexOf(n.cor)), b = A.cores ? matiz(n.cor) : paleta.base;
      c = { h: A.cores ? b.h : (b.h + (b.s > 10 ? VARIA[i % VARIA.length] : 0) + 360) % 360, s: b.s };
      paleta.por.set(n.cor, c);
    }
    return c;
  }
  const hsl = (c, l, a = 1) => `hsla(${c.h},${c.s}%,${l}%,${a})`;

  // ---- o corpo do neurônio: desenhado uma vez por jeito e tamanho, depois só copiado ----
  function braco(g, s, ang, longo, grosso) {
    const L = [], onda = s() * 6, forca = 0.1 + s() * 0.12;
    for (let i = 0; i <= 7; i++) {
      const k = i / 7, r = 0.55 + (longo - 0.55) * k, a = ang + Math.sin(onda + k * 4) * forca * k;
      L.push([Math.cos(a) * r, Math.sin(a) * r, grosso * (1 - k) ** 1.4 + 0.022]);
    }
    fita(g, L);
    return L;
  }
  // fita que afina: contorno dos dois lados de uma fila de pontos [x, y, meia largura]
  function fita(g, L) {
    const n = L.length, lado = (sinal) => {
      for (let j = 0; j < n; j++) {
        const i = sinal > 0 ? j : n - 1 - j, [x, y, w] = L[i], a = L[Math.max(0, i - 1)], b = L[Math.min(n - 1, i + 1)];
        const dx = b[0] - a[0], dy = b[1] - a[1], d = Math.hypot(dx, dy) || 1;
        g.lineTo(x - (dy / d) * w * sinal, y + (dx / d) * w * sinal);
      }
    };
    g.beginPath(); lado(1); lado(-1); g.closePath(); g.fill();
  }
  function corpo(g, c, tipo, nivel, qual) {
    const esc = paleta.escuro, s = sorteio(qual * 7919 + tipo.length * 131 + 17), bolha = tipo === 'parte';
    const halo = g.createRadialGradient(0, 0, 0.5, 0, 0, bolha ? 2.2 : 3.1), forca = (esc ? 0.3 : 0.2) + nivel * (esc ? 0.13 : 0.07);
    halo.addColorStop(0, hsl(c, esc ? 62 : 55, forca)); halo.addColorStop(0.45, hsl(c, esc ? 55 : 60, forca * 0.35)); halo.addColorStop(1, hsl(c, 55, 0));
    g.fillStyle = halo; g.beginPath(); g.arc(0, 0, 3.1, 0, 7); g.fill();
    g.fillStyle = hsl(c, esc ? 50 + nivel * 4 : 47 - nivel * 2);
    const quantos = { galho: 8, texto: 6, parte: 3 }[tipo], gira = s() * 6;
    for (let i = 0; i < quantos; i++) {
      const ang = gira + ((i + (s() - 0.5) * 0.5) / quantos) * 6.283, longo = bolha ? 1.7 : 1.75 + s() * 1.05;
      const L = braco(g, s, ang, longo, bolha ? 0.13 : 0.3);
      if (bolha) continue;
      for (const lado of [-1, 1]) {
        if (s() < 0.3) continue;
        const [x, y, w] = L[4 + (s() * 2 | 0)], a = ang + lado * (0.5 + s() * 0.5), t = 0.35 + s() * 0.4;
        fita(g, [0, 1, 2, 3].map((k) => [x + Math.cos(a - lado * k * 0.09) * t * k / 3, y + Math.sin(a - lado * k * 0.09) * t * k / 3, w * 0.75 * (1 - k / 3) + 0.018]));
      }
    }
    // corpo irregular, com a luz por dentro
    const o1 = s() * 6, o2 = s() * 6, dentro = g.createRadialGradient(-0.15, -0.18, 0.05, 0, 0, 1.05);
    dentro.addColorStop(0, esc ? hsl(c, 97) : hsl(c, 88)); dentro.addColorStop(0.32, hsl(c, esc ? 80 : 66)); dentro.addColorStop(1, hsl(c, esc ? 44 + nivel * 4 : 40 - nivel * 2));
    g.fillStyle = dentro; g.beginPath();
    for (let i = 0; i <= 40; i++) { const a = (i / 40) * 6.283, r = 0.94 + 0.07 * Math.sin(a * 3 + o1) + 0.05 * Math.sin(a * 5 + o2); g.lineTo(Math.cos(a) * r, Math.sin(a) * r); }
    g.fill();
    g.strokeStyle = hsl(c, esc ? 78 : 30, 0.75); g.lineWidth = 0.07; g.stroke();
    if (!bolha) { g.fillStyle = esc ? 'rgba(255,255,255,.92)' : hsl(c, 97, 0.95); g.beginPath(); g.arc(-0.14, -0.16, 0.24 + nivel * 0.03, 0, 7); g.fill(); }
  }
  const nivelDe = (n) => (n.g > 11 ? 3 : n.g > 5 ? 2 : n.g > 2 ? 1 : 0);
  function neuronio(n, x, y, r, p) {
    const c = corDe(n), v = (n._neu ??= semente(n.ch) % 5), k = nivelDe(n);
    copia(`n${c.h}.${c.s}${paleta.escuro}${n.tipo}${k}${v}`, r, p, 3.2, x, y, (g) => corpo(g, c, n.tipo, k, v));
  }

  // ---- os ramos: curva em S, sempre a mesma para a mesma ligação ----
  function curva(l) {
    const { a, b } = l, dx = b.x - a.x, dy = b.y - a.y;
    if (!l._ramo) { const s = sorteio(semente(a.ch + '>' + b.ch)), lado = s() < 0.5 ? -1 : 1; l._ramo = [lado * (0.1 + s() * 0.13), lado * (s() < 0.6 ? -1 : 1) * (0.08 + s() * 0.12), s() * 99 | 0]; }
    const [u, v] = l._ramo;
    return [a.x, a.y, a.x + dx * 0.33 - dy * u, a.y + dy * 0.33 + dx * u, a.x + dx * 0.68 - dy * v, a.y + dy * 0.68 + dx * v, b.x, b.y];
  }
  function noRamo(c, t) {
    const q = 1 - t, a = q * q * q, b = 3 * q * q * t, d = 3 * q * t * t, e = t * t * t;
    return [a * c[0] + b * c[2] + d * c[4] + e * c[6], a * c[1] + b * c[3] + d * c[5] + e * c[7]];
  }
  const nasceu = (n, ag) => (n._nasce === undefined ? 1 : aperta((ag - n._nasce) / NASCE));

  function ramo(l, V) {
    const c = curva(l), forte = !!l.como, pai = l.tipo === 'pai', ate = macio(Math.min(nasceu(l.a, V.ag), nasceu(l.b, V.ag)) * 1.25);
    if (ate <= 0) return;
    const meu = V.f && (l.a === V.f || l.b === V.f), luz = V.f && !meu ? 1 - 0.88 * foco.k : 1, cor = corDe(forte ? l.a : l.b), esc = paleta.escuro;
    const [ax, ay] = V.tela(l.a), [bx, by] = V.tela(l.b);
    if (Math.max(ax, bx) < -40 || Math.min(ax, bx) > V.w + 40 || Math.max(ay, by) < -40 || Math.min(ay, by) > V.h + 40) return;
    const P = (t) => { const [x, y] = noRamo(c, t); return [V.w / 2 + ox + x * z, V.h / 2 + oy + y * z]; };
    if (!pai && !forte) {
      // falam da mesma coisa: um fio fino
      X.globalAlpha = luz * (meu ? 0.85 : esc ? 0.3 : 0.34); X.strokeStyle = hsl(cor, esc ? 66 : 42); X.lineWidth = A.linha * (meu ? 1.5 : 0.8);
      const n = Math.max(2, Math.round((V.leve ? 6 : 12) * ate)); X.beginPath(); for (let i = 0; i <= n; i++) X.lineTo(...P((i / n) * ate)); X.stroke();
      return;
    }
    const grosso = A.linha * aperta(Math.sqrt(z), 0.6, 1.5) * (forte ? 2.5 : l.a.tipo === 'galho' ? 3.3 : 1.4) * (meu ? 1.35 : 1), n = V.leve ? 6 : 12;
    const parte = (de, fim, wa, wb) => fita(X, Array.from({ length: n + 1 }, (_, i) => { const k = i / n; return [...P(de + (fim - de) * k), Math.max(0.32, wb + (wa - wb) * (1 - k) ** 1.7)]; }));
    X.globalAlpha = luz * (forte ? 0.95 : meu ? 0.95 : 0.82); X.fillStyle = hsl(cor, esc ? (forte || meu ? 72 : 57) : forte || meu ? 36 : 50);
    if (!forte) {
      parte(0, ate, grosso, grosso * 0.22);
      if (!V.leve && ate === 1 && l.a.tipo === 'galho') galhinhos(l, P, grosso);
      return;
    }
    // sinapse: o botão de um lado quase encosta no outro; no meio, os grãozinhos que atravessam
    if (meu || !V.leve) { X.save(); X.globalAlpha *= 0.28; parte(0, Math.min(ate, 0.52), grosso * 2.6, grosso * 1.8); if (ate > 0.6) parte(1, 0.6, grosso * 2.6, grosso * 1.8); X.restore(); }
    parte(0, Math.min(ate, 0.52), grosso, grosso * 0.5);
    if (ate < 0.6) return;
    parte(1, 0.6, grosso, grosso * 0.5);
    const [m, o] = [P(0.52), P(0.6)], ang = Math.atan2(o[1] - m[1], o[0] - m[0]), R = grosso * 1.7;
    X.beginPath(); X.arc(m[0], m[1], R, 0, 7); X.fill();
    X.strokeStyle = X.fillStyle; X.lineWidth = Math.max(1, grosso * 0.7); X.beginPath(); X.arc(o[0] + Math.cos(ang) * R * 0.4, o[1] + Math.sin(ang) * R * 0.4, R * 1.2, ang + 1.9, ang + 4.4); X.stroke();
    X.fillStyle = esc ? '#fff' : hsl(cor, 92); X.beginPath(); X.arc(m[0], m[1], R * 0.45, 0, 7); X.fill();
  }
  // raminhos que saem do ramo e acabam numa pontinha
  function galhinhos(l, P, grosso) {
    const s = sorteio(l._ramo[2] + 5), t = aperta(Math.sqrt(z), 0.6, 1.4);
    for (const onde of [0.34, 0.6]) {
      if (s() < 0.25) continue;
      const [x, y] = P(onde), [u, v] = P(onde + 0.05), a = Math.atan2(v - y, u - x) + (s() < 0.5 ? -1 : 1) * (0.6 + s() * 0.5), T = (9 + s() * 13) * t, dobra = (s() - 0.5) * 0.9;
      const L = [0, 1, 2, 3, 4].map((k) => [x + Math.cos(a + dobra * k / 4) * T * k / 4, y + Math.sin(a + dobra * k / 4) * T * k / 4, grosso * 0.42 * (1 - k / 4) + 0.35]);
      fita(X, L); X.beginPath(); X.arc(L[4][0], L[4][1], 1.35 * t, 0, 7); X.fill();
    }
  }

  // ---- foco: o ponto apontado acende, o resto escurece aos poucos ----
  const foco = { n: null, k: 0, de: 0, t: 0 };
  function andaFoco(f, ag) {
    if (!!f !== !!foco.n) { foco.de = foco.k; foco.t = ag; }
    foco.n = f;
    foco.k = parado() ? +!!f : foco.de + (+!!f - foco.de) * macio((ag - foco.t) / 220);
  }

  // quem ainda não estava no mapa nasce crescendo; na primeira vez, as colunas vêm antes dos textos
  let conhecidos = null, vistoG = null, nascendo = 0;
  function nascimentos(ag) {
    if (vistoG !== G) {
      vistoG = G; const antes = conhecidos || new Set(Object.keys(lg('ey-pos', {})));
      if (!parado()) G.nos.forEach((n, i) => { if (!antes.has(n.ch)) n._nasce = ag + (antes.size ? 150 : { galho: 0, texto: 450, parte: 900 }[n.tipo] + (i % 12) * 45); });
      conhecidos = new Set(G.nos.map((n) => n.ch));
    }
    // "Animar", nos Ajustes, põe um ponto por vez
    if (lim < 1e9 && !parado()) vis.forEach((n) => { if (n._vez !== animada) { n._vez = animada; n._nasce = ag; } });
    nascendo = 0;
    for (const n of vis) if (n._nasce !== undefined) { if (ag - n._nasce >= NASCE) delete n._nasce; else nascendo++; }
  }
  let animada = 0;
  document.getElementById('an').addEventListener('click', () => animada++);

  // PC lento com o mapa se mexendo: os ramos viram traços simples até parar. Mede pelo tempo entre um quadro e outro
  let rapido = false, ultimo = 0, lentos = 0;
  function simples(V, ordem) {
    const jeitos = new Map();
    for (const l of lin) {
      if (ordem(l) !== 1) continue;
      const c = corDe(l.b), k = c.h + '.' + (l.a.tipo === 'galho'); let j = jeitos.get(k);
      if (!j) jeitos.set(k, (j = { c, grosso: l.a.tipo === 'galho' ? 2.6 : 1.1, L: [] })); j.L.push(l);
    }
    for (const { c, grosso, L } of jeitos.values()) {
      X.globalAlpha = 0.8 * (V.f ? 1 - 0.85 * foco.k : 1); X.strokeStyle = hsl(c, paleta.escuro ? 57 : 50); X.lineWidth = grosso * A.linha; X.beginPath();
      for (const l of L) { const [a, b] = V.tela(l.a), [d, e] = V.tela(l.b), [u] = (curva(l), l._ramo); X.moveTo(a, b); X.quadraticCurveTo((a + d) / 2 - (e - b) * u, (b + e) / 2 + (d - a) * u, d, e); }
      X.stroke();
    }
  }
  const parou = () => { if (rapido) { rapido = false; desenha(); } marca(); };
  function tudo(V) {
    const ag = performance.now(), cs = V.cs;
    if (roda && !nascendo && vis.length > 60) { if (ag - ultimo > 52 && ag - ultimo < 1500) lentos++; else lentos = Math.max(0, lentos - 0.5); if (lentos >= 2) rapido = true; } else if (!roda) rapido = false;
    ultimo = ag;
    acertaPaleta(cs, V.T); nascimentos(ag); andaFoco(V.f, ag);
    Object.assign(V, { ag, leve: vis.length > MUITOS || z < 0.4 });
    X.lineCap = 'round'; X.lineJoin = 'round';
    const f = V.f, ordem = (l) => (f && (l.a === f || l.b === f) ? 3 : l.como ? 2 : l.tipo === 'pai' ? 1 : 0);
    if (rapido) simples(V, ordem);
    for (const k of rapido ? [2, 3] : [0, 1, 2, 3]) for (const l of lin) if (ordem(l) === k) ramo(l, V);
    for (const tipo of ['parte', 'texto', 'galho']) for (const n of vis) {
      if (n.tipo !== tipo) continue;
      const [x, y] = V.tela(n), r = raio(n), k = nasceu(n, ag); if (k <= 0 || x < -r * 4 || y < -r * 4 || x > V.w + r * 4 || y > V.h + r * 4) continue;
      const perto = !f || V.vz.has(n.id); X.globalAlpha = (perto ? 1 : 1 - 0.8 * foco.k) * macio(k * 2);
      neuronio(n, x, y, r * (0.25 + 0.75 * macio(k)), V.p);
      X.strokeStyle = hsl(corDe(n), paleta.escuro ? 85 : 32); X.lineWidth = 1.6;
      if (n === f) { X.beginPath(); X.arc(x, y, r + 5, 0, 7); X.stroke(); }
      if (n.fixo) { X.setLineDash([3, 4]); X.beginPath(); X.arc(x, y, r + 9, 0, 7); X.stroke(); X.setLineDash([]); }
    }
    X.globalAlpha = 1; X.textAlign = 'center';
  }

  // ---- o que liga: depois de clicar, a palavra em comum fica escrita no meio do ramo ----
  function porque(V) {
    if (!sel || !vis.includes(sel)) return;
    X.font = '12px "Segoe UI",sans-serif'; X.textAlign = 'center';
    const nomes = NOMES.filter((p) => p.o > 0.3).map((p) => p.c), pontos = vis.filter((n) => V.vz.has(n.id)).map((n) => { const [x, y] = V.tela(n), r = raio(n) + 3; return [x - r, y - r, x + r, y + r]; }), postos = [...nomes, ...pontos];
    lin.filter((l) => (l.a === sel || l.b === sel) && l.tipo !== 'pai').sort((a, b) => !!b.como - !!a.como).slice(0, 12).forEach((l) => {
      const inteiro = l.como || (l.por || []).slice(0, 2).join(', '); if (!inteiro) return;
      const t = inteiro.length > 38 ? inteiro.slice(0, 36).trimEnd() + '…' : inteiro, meio = X.measureText(t).width / 2 + 8, c = curva(l);
      for (const [onde, sobe] of [[0.5, 0], [0.62, 0], [0.38, 0], [0.5, -22], [0.5, 24], [0.74, 0], [0.26, 0], [0.5, -40], [0.5, 42]]) {
        const [a, b] = noRamo(c, onde), x = V.w / 2 + ox + a * z, y = V.h / 2 + oy + b * z + sobe, r = [x - meio, y - 11, x + meio, y + 11];
        if (r[0] < 4 || r[2] > V.w - 4 || postos.some((q) => r[0] < q[2] && r[2] > q[0] && r[1] < q[3] && r[3] > q[1])) continue;
        postos.push(r); X.globalAlpha = 0.94; X.fillStyle = V.F; X.beginPath(); X.roundRect(r[0], r[1], meio * 2, 22, 11); X.fill();
        X.globalAlpha = 1; X.lineWidth = 1; X.strokeStyle = hsl(corDe(l.a), paleta.escuro ? 60 : 45); X.stroke(); X.fillStyle = V.T; X.fillText(t, x, y + 4); break;
      }
    });
    PORQUES = postos.slice(nomes.length + pontos.length); X.globalAlpha = 1;
  }
  let PORQUES = [];

  // ---- impulsos: uma folha por cima do mapa ----
  const folhaI = document.createElement('canvas'), I = folhaI.getContext('2d');
  folhaI.id = 'kimp'; folhaI.setAttribute('aria-hidden', 'true'); folhaI.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;pointer-events:none'; K.after(folhaI);
  let voam = [], acesos = [], sujo = [], rodaI = 0, ultI = 0, espera = 0, mexeu = performance.now();
  const visivel = () => G && EM().tudo === tudo && !$('m').hidden && !document.hidden && !parado();
  const gota = new Map();
  function luzinha(c) { // a bolinha de luz, pronta para copiar
    const k = c.h + '.' + c.s + paleta.escuro; let d = gota.get(k);
    if (!d) {
      d = document.createElement('canvas'); d.width = d.height = 48; const g = d.getContext('2d'), q = g.createRadialGradient(24, 24, 0, 24, 24, 24);
      q.addColorStop(0, paleta.escuro ? '#fff' : hsl(c, 32)); q.addColorStop(0.22, hsl(c, paleta.escuro ? 84 : 42, 0.95)); q.addColorStop(0.5, hsl(c, paleta.escuro ? 65 : 52, 0.35)); q.addColorStop(1, hsl(c, 60, 0));
      g.fillStyle = q; g.fillRect(0, 0, 48, 48); gota.set(k, d);
    }
    return d;
  }
  const saidas = (n) => lin.filter((l) => l.a === n || l.b === n);
  function solta(l, de, pulos, atraso = 0) {
    if (voam.length > 26) return;
    const c = curva(l), longe = Math.hypot(c[6] - c[0], c[7] - c[1]) * z;
    voam.push({ l, volta: l.b === de, t0: performance.now() + atraso, dura: aperta(longe * 5.5, 520, 1500), pulos });
    acordaI();
  }
  const acende = (n) => { acesos = acesos.filter((o) => o.n !== n); acesos.push({ n, t0: performance.now() }); acordaI(); };
  // o ponto apontado ou clicado dispara para todos os vizinhos de uma vez
  let ultimoTiro = [null, 0];
  function dispara(n) {
    const ag = performance.now(); mexeu = ag; if (!n || !visivel() || (ultimoTiro[0] === n && ag - ultimoTiro[1] < 900)) return;
    ultimoTiro = [n, ag]; voam = []; acende(n); saidas(n).sort((a, b) => !!b.como - !!a.como).slice(0, 18).forEach((l, i) => solta(l, n, 0, i * 18));
  }
  function acordaI() { if (!rodaI && visivel()) { ultI = 0; rodaI = requestAnimationFrame(pulsa); } }
  function limpaI() { for (const [x, y, w, h] of sujo) I.clearRect(x, y, w, h); sujo = []; }
  function pulsa(ag) {
    rodaI = 0; if (!visivel()) { voam = []; acesos = []; limpaI(); return; }
    if (ag - ultI < QUADRO - 5) { rodaI = requestAnimationFrame(pulsa); return; }
    ultI = ag; const w = K.clientWidth, h = K.clientHeight, p = Math.min(devicePixelRatio || 1, 1.5);
    if (folhaI.width !== Math.round(w * p) || folhaI.height !== Math.round(h * p)) { folhaI.width = Math.round(w * p); folhaI.height = Math.round(h * p); sujo = []; }
    I.setTransform(p, 0, 0, p, 0, 0); limpaI(); I.globalCompositeOperation = paleta.escuro ? 'lighter' : 'source-over'; const agora = performance.now();
    const poe = (c, x, y, r, a) => { if (x < -r || y < -r || x > w + r || y > h + r) return; I.globalAlpha = a; I.drawImage(luzinha(c), x - r, y - r, r * 2, r * 2); sujo.push([x - r - 2, y - r - 2, r * 2 + 4, r * 2 + 4]); };
    const tam = aperta(Math.sqrt(z), 0.75, 1.5), chegou = [];
    acesos = acesos.filter(({ n, t0 }) => { const k = (agora - t0) / 900; if (k >= 1) return false; if (k > 0) poe(corDe(n), w / 2 + ox + n.x * z, h / 2 + oy + n.y * z, raio(n) * (2 + macio(k * 2) * 1.1), 0.75 * (k < 0.18 ? k / 0.18 : 1 - (k - 0.18) / 0.82)); return true; });
    voam = voam.filter((v) => {
      const k = (agora - v.t0) / v.dura; if (k < 0) return true; if (k >= 1) { chegou.push(v); return false; }
      const c = curva(v.l), cor = corDe(v.l.b), forte = v.l.como ? 1.35 : 1;
      for (let i = 9; i >= 0; i--) { const t = k - i * 0.02; if (t < 0) continue; const [a, b] = noRamo(c, v.volta ? 1 - t : t); poe(cor, w / 2 + ox + a * z, h / 2 + oy + b * z, (10.5 - i * 0.8) * tam * forte, (1 - i / 11) * Math.min(1, k * 8, (1 - k) * 8 + 0.3)); }
      return true;
    });
    // os nomes ficam por cima da luz
    I.globalAlpha = 1; for (const c of [...NOMES.map((n) => n.c), ...PORQUES]) if (sujo.some(([x, y, a, b]) => x < c[2] && x + a > c[0] && y < c[3] && y + b > c[1])) I.clearRect(c[0] - 1, c[1] + 1, c[2] - c[0] + 2, c[3] - c[1] - 1);
    for (const v of chegou) { const n = v.volta ? v.l.a : v.l.b; acende(n); if (v.pulos > 0) { const L = saidas(n).filter((l) => l !== v.l); if (L.length) solta(L[Math.random() * L.length | 0], n, v.pulos - 1, 90); } }
    if (voam.length || acesos.length) rodaI ||= requestAnimationFrame(pulsa); else { limpaI(); marca(); }
  }
  // de vez em quando um neurônio dispara sozinho. Sem ninguém mexendo há um minuto, bem mais devagar
  function marca() {
    clearTimeout(espera); if (!visivel()) return;
    espera = setTimeout(() => {
      if (!visivel()) return; if (roda || pai || hov || !lin.length) return marca();
      const fortes = lin.filter((l) => l.como), L = fortes.length && Math.random() < 0.4 ? fortes : lin, n = vis.length > 120 ? 4 : 3;
      for (let i = 0; i < n; i++) { const l = L[Math.random() * L.length | 0], de = Math.random() < 0.5 ? l.a : l.b; acende(de); solta(l, de, 3, i * 260); }
    }, (performance.now() - mexeu > 60000 ? 7000 : 900) + Math.random() * 1200);
  }
  document.addEventListener('visibilitychange', () => { if (document.hidden) { clearTimeout(espera); } else marca(); });
  new MutationObserver(marca).observe($('m'), { attributes: true, attributeFilter: ['hidden'] });
  new MutationObserver(() => { if (parado()) { voam = []; acesos = []; I.clearRect(0, 0, 9e3, 9e3); sujo = []; } else marca(); }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-an', 'data-em'] });

  let antes = null;
  const olha = () => { mexeu = performance.now(); if (hov !== antes) { antes = hov; if (hov) dispara(hov); else marca(); liga(); } };
  K.addEventListener('pointermove', olha); K.addEventListener('pointerleave', olha);
  K.addEventListener('pointerup', () => { if (sel) { ultimoTiro = [null, 0]; dispara(sel); } });

  // ---- teclado: Page Down e Page Up andam de neurônio em neurônio; Esc larga. Enter abre, como antes ----
  K.setAttribute('aria-label', 'Mapa dos textos. Page Down e Page Up passam pelos pontos, Enter abre, setas movem, mais e menos aproximam.');
  K.addEventListener('keydown', (e) => {
    const d = { PageDown: 1, PageUp: -1 }[e.key]; if (!d && e.key !== 'Escape') return; if (!G) return;
    if (!d) { if (!sel) return; sel = null; } else {
      const L = [...vis].filter((n) => n.tipo !== 'parte' || z > 1.35).sort((a, b) => a.y - b.y || a.x - b.x), i = L.indexOf(sel);
      sel = L[(i < 0 ? (d > 0 ? 0 : L.length - 1) : i + d + L.length) % L.length];
      const x = ox + sel.x * z, y = oy + sel.y * z, mx = K.clientWidth / 2 - 90, my = K.clientHeight / 2 - 190; ox += aperta(x, -mx, mx) - x; oy += aperta(y, -my, my) - y;
    }
    e.preventDefault(); dica(); dispara(sel); liga();
  });

  // janela larga: o mapa se espalha para os lados em vez de virar uma bola
  const largo = () => (K.clientHeight ? aperta(((K.clientHeight - 230) / K.clientWidth) ** 0.8, 0.42, 1.2) : 1);
  // nome que aparece, aparece de verdade; e só depois de o neurônio brotar
  const nitido = (n, o, f) => (f ? o : Math.max(o, 0.85)) * macio(nasceu(n, performance.now()) * 1.6 - 0.6);
  const vivo = () => nascendo > 0 || (!parado() && (foco.n ? foco.k < 1 : foco.k > 0));
  ESTM.neuronios = { nome: 'Neurônios', fps: 30, fat: 1.28, largo, nitido, tudo, porque, vivo, parou };
})();
poeEstilos();
