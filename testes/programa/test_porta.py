"""A janela de um programa nunca pode ser a de outro que está na mesma porta."""

import http.server
import json
import threading

import porta


def servidor(corpo):
    class A(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(corpo)

        def log_message(self, *_):
            pass

    s = http.server.HTTPServer(('127.0.0.1', 0), A)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def test_quem():
    for corpo, certo in (
        (json.dumps({'casa': 'minha'}).encode(), 'eu'),
        (json.dumps({'casa': 'dele'}).encode(), 'outro'),
        (b'{"modo": "junto"}', 'outro'),  # o programa antigo não dizia de quem é
        (b'<html>', 'outro'),
        (b'[]', 'outro'),
    ):
        s = servidor(corpo)
        assert porta.quem(s.server_port, 'minha') == certo
        s.shutdown()
        s.server_close()
    assert porta.quem(s.server_port, 'minha') == 'livre'


def test_escolhe(tmp_path):
    donos = {8770: 'outro', 8771: 'outro'}
    olha = lambda n: donos.get(n, 'livre')  # noqa: E731
    assert porta.escolhe(8770, tmp_path, olha) == 8772
    donos.clear()
    assert porta.escolhe(8770, tmp_path, olha) == 8772  # fica: as escolhas da tela moram na porta
    donos[8772] = 'outro'
    assert porta.escolhe(8770, tmp_path, olha) == 8771
    assert porta.guardada(tmp_path) == 8771


def test_sem_vizinho_nao_guarda_nada(tmp_path):
    assert porta.escolhe(8770, tmp_path, lambda n: 'livre') == 8770
    assert not porta.guardada(tmp_path)
