"""O ícone nítido na barra, e os endereços de onde ele sai."""

import icone_janela
import servidor


def test_nao_mexe_em_janela_nenhuma_durante_teste():
    assert icone_janela.LIGADO is False


def test_so_a_janela_com_o_titulo_exato():
    assert icone_janela.janelas(icone_janela._u(), 'Um titulo que nao existe 7291') == []


def test_desenho_sai_do_ico_em_qualquer_tamanho():
    u = icone_janela._u()
    assert all(icone_janela.desenho(u, lado) for lado in (16, 20, 24, 32, 40, 48, 64))


def test_icone_grande_e_um_png():
    b = (
        servidor.icone_grande(None).conteudo
        if hasattr(servidor.icone_grande(None), 'conteudo')
        else servidor.icone_grande(None)[0]
    )
    assert b[:4] == b'\x89PNG' and int.from_bytes(b[16:20]) == 256
