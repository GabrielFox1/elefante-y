// Desenhos das ferramentas, em vetor. Cada um e feito de placas: a de tras na cor do programa, a da frente de vidro.
// As cores vem do cartas.css (seguem --ac e o tema); aqui ficam so as formas. CARTAF(nome) devolve {el}.
const CARTAF = (() => {
  const folha = (x, y, l, a, dobra, classe) =>
    `<path class="${classe}" d="M${x + 7} ${y}H${x + l - dobra}L${x + l} ${y + dobra}V${y + a - 7}a7 7 0 0 1-7 7H${x + 7}a7 7 0 0 1-7-7V${y + 7}a7 7 0 0 1 7-7Z"/>`;
  const placa = (x, y, l, a, r, classe, mais = '') => `<rect class="${classe}" x="${x}" y="${y}" width="${l}" height="${a}" rx="${r}" ${mais}/>`;
  const traco = (d, classe = 'cf-l') => `<path class="${classe}" d="${d}"/>`;
  const bola = (x, y, r, classe) => `<circle class="${classe}" cx="${x}" cy="${y}" r="${r}"/>`;
  const grupo = (classe, dentro) => `<g class="${classe}">${dentro}</g>`;
  // o Y da marca do programa, num quadrado de 200 (sem a orelha: nesse tamanho ela vira borrao)
  const marca = (x, y, lado) =>
    `<path class="cf-y" transform="translate(${x} ${y}) scale(${lado / 200})" d="M46 44 100 106 154 44M100 106V142C100 164 122 170 142 160"/>`;

  const FORMAS = {
    documento: () =>
      grupo('cf-tras', folha(33, 13, 44, 58, 0, 'cf-cor')) +
      grupo('cf-frente', folha(21, 23, 46, 60, 14, 'cf-vidro') + traco('M53 23v8a6 6 0 0 0 6 6h8', 'cf-borda') + traco('M31 39h12', 'cf-l cf-forte') + traco('M31 50h26M31 60h26M31 70h17')),
    arquivo: () =>
      grupo('cf-tras', folha(24, 12, 46, 60, 14, 'cf-vidro') + traco('M56 12v8a6 6 0 0 0 6 6h8', 'cf-borda') + traco('M34 33h14M34 44h26M34 55h12')) +
      grupo('cf-frente', bola(64, 66, 18, 'cf-cor') + traco('M64 57v17M56.5 67 64 74.5 71.5 67', 'cf-claro cf-seta')),
    mapa: () =>
      traco('M48 48 23 27M48 48 74 24M48 48 77 66M48 48 27 74', 'cf-l cf-fio') +
      grupo('cf-tras', bola(23, 27, 9, 'cf-vidro') + bola(74, 24, 11, 'cf-vidro') + bola(77, 66, 8, 'cf-vidro') + bola(27, 74, 10.5, 'cf-vidro')) +
      grupo('cf-frente', bola(48, 48, 16.5, 'cf-cor') + bola(48, 48, 5.5, 'cf-miolo')),
    imagem: () =>
      grupo('cf-tras', placa(15, 16, 66, 50, 10, 'cf-vidro') + bola(33, 32, 6, 'cf-cor') + `<path class="cf-cor" d="M21 60 40 41a4 4 0 0 1 5.6 0L54 49.5 60 43.500a4 4 0 0 1 5.6 0L75 53V57a4 4 0 0 1-4 4H23Z"/>`) +
      grupo('cf-frente', placa(31, 56, 52, 26, 8, 'cf-cheio') + traco('M40 65h34M40 73.500h20', 'cf-claro')),
    biblioteca: () =>
      placa(17, 24, 17, 56, 4.5, 'cf-vidro') + traco('M22.5 35h6M22.5 69h6') +
      placa(36, 16, 22, 64, 4.5, 'cf-cor') + marca(33, 26, 28) + traco('M42 70h10', 'cf-claro') +
      grupo('cf-livro', placa(61, 25, 15, 55, 4.5, 'cf-vidro') + traco('M66 36h5M66 69h5')),
    fundo: () =>
      grupo('cf-tras', placa(14, 17, 48, 14, 7, 'cf-vidro') + placa(14, 37, 40, 14, 7, 'cf-vidro') + placa(14, 57, 34, 14, 7, 'cf-vidro')) +
      grupo('cf-frente', traco('M70 70 81 81', 'cf-cabo') + bola(56, 55, 20, 'cf-lente') + traco('M47.5 55.500l6 6 11-12', 'cf-certo')),
    adicionar: () =>
      placa(17, 17, 28, 28, 9, 'cf-cor') + placa(51, 17, 28, 28, 9, 'cf-vidro') + placa(17, 51, 28, 28, 9, 'cf-vidro') +
      grupo('cf-frente', placa(51, 51, 28, 28, 9, 'cf-vaga') + traco('M65 58.500v13M58.5 65h13', 'cf-l cf-mais')),
  };

  let vez = 0; // cada desenho tem o seu degrade, mesmo se o mesmo aparecer duas vezes
  return (nome) => {
    const grad = 'cf-' + nome + ++vez;
    const el = document.createElement('div');
    el.className = 'figf figf-' + nome;
    el.innerHTML = `<svg viewBox="0 0 96 96" focusable="false"><defs><linearGradient id="${grad}" x1="0" y1="0" x2=".7" y2="1"><stop class="cf-g1"/><stop class="cf-g2" offset="1"/></linearGradient></defs>${FORMAS[nome]()}</svg>`;
    el.style.setProperty('--grad', `url(#${grad})`);
    return { el };
  };
})();
