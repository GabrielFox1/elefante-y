"""Erros de disco: reconhecer disco cheio e insistir quando outro programa segura o arquivo."""

import errno
import http.client
import os
import ssl
import time
import urllib.error

CHEIO = 'O disco está cheio. Libere espaço e tente de novo.'
PRESO = (
    'Outro programa, talvez o antivírus, está segurando um arquivo. '
    'Espere um pouco e tente de novo.'
)
SEM_ESPACO_NO_WINDOWS = 112
ERROS_DE_REDE_DO_WINDOWS = range(10000, 12000)
DE_REDE = (
    urllib.error.URLError,
    http.client.HTTPException,
    ssl.SSLError,
    ConnectionError,
    TimeoutError,
)


def cheio(erro):
    return isinstance(erro, OSError) and (
        erro.errno in (errno.ENOSPC, SEM_ESPACO_NO_WINDOWS)
        or getattr(erro, 'winerror', None) == SEM_ESPACO_NO_WINDOWS
    )


def de_rede(erro):
    """Os erros de internet também são OSError: separa para não culpar a internet pelo disco."""
    return isinstance(erro, DE_REDE) or getattr(erro, 'winerror', None) in ERROS_DE_REDE_DO_WINDOWS


def troca(novo, lugar, segundos=2):
    """Põe o arquivo (ou a pasta) novo no lugar. O antivírus costuma soltar em instantes: insiste."""
    fim = time.monotonic() + segundos
    while True:
        try:
            return os.replace(novo, lugar)
        except PermissionError:
            if time.monotonic() > fim:
                raise
            time.sleep(0.1)
