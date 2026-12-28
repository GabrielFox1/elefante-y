"""O que é deste PC nunca passa pelo proxy do Windows; o que é da internet continua passando.

Com proxy ligado (escola, empresa, algumas VPNs), o Python manda para ele até os pedidos a 127.0.0.1,
mesmo com "não usar em endereços locais" marcado, e o Ollama aberto parece fechado. Basta importar.
"""

import urllib.parse
import urllib.request

DESTE_PC = ('127.0.0.1', 'localhost', '::1')
regra_do_windows = urllib.request.proxy_bypass


def sem_proxy(host, *resto):
    """host pode vir com a porta: 127.0.0.1:11434."""
    if urllib.parse.urlsplit('//' + host).hostname in DESTE_PC:
        return True
    return regra_do_windows(host, *resto)


urllib.request.proxy_bypass = sem_proxy
