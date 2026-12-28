// SEM A IA LIGADA: o convite fica em cima, e cada cartão diz o que falta antes do clique (ele pediu em 28/12/2026).
if (MODO === 'guardador') {
  const convite = el('div', 'convite');
  const texto = el('div');
  texto.append(
    el('b', '', 'Quer conversar com uma IA?'),
    el('span', '', 'O Anacoreta responde, pesquisa na internet e usa os seus textos. Já veio no programa: é só ligar.'),
  );
  const botao = el('button', 'b', 'Ligar O Anacoreta');
  botao.type = 'button';
  const aviso = el('p', 's sob');
  aviso.setAttribute('role', 'status');
  botao.onclick = async () => {
    botao.disabled = true;
    aviso.textContent = 'Ligando…';
    const r = await manda('/adicionar', { id: 'eremita', acao: 'por' }).catch(() => null);
    if (!r || r.ok === false) {
      botao.disabled = false;
      aviso.textContent = r?.aviso || 'Não consegui ligar. Tente de novo.';
      return;
    }
    leAdd(); // quando fica pronto, a tela abre de novo já com a aba Perguntar
  };
  convite.append(texto, botao);
  $('frc').before(convite, aviso);
  for (const b of $('frc').querySelectorAll('.falta')) {
    b.append(el('span', 'pede', 'Precisa do Anacoreta'));
    b.onclick = () => {
      convite.scrollIntoView({ behavior: 'smooth', block: 'center' });
      aviso.textContent = `Para usar "${b.querySelector('b').textContent}", ligue O Anacoreta aqui.`;
      botao.focus({ preventScroll: true });
    };
  }
}
