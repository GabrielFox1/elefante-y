"""O elefante nítido na barra de tarefas.

A janela do programa é do Edge, que só entrega um ícone de 16 pontos: o Windows estica e ele fica borrado. Aqui o
servidor acha a janela pelo título exato e põe o desenho do .ico no tamanho da tela da pessoa. O ícone vive enquanto o
servidor vive, por isso quem põe é ele, e não o abridor, que fecha logo.
"""

import ctypes
import threading
import time
from ctypes import wintypes
from pathlib import Path

ICO = Path(__file__).with_name('elefante-y.ico')
POE, PEGA, PEQUENO, GRANDE = 0x80, 0x7F, 0, 1
PRONTOS = {}
LIGADO = False
ANDANDO = threading.Lock()


def _u():
    u = ctypes.WinDLL('user32', use_last_error=True)
    u.LoadImageW.restype = wintypes.HANDLE
    u.LoadImageW.argtypes = [
        wintypes.HINSTANCE,
        wintypes.LPCWSTR,
        wintypes.UINT,
        ctypes.c_int,
        ctypes.c_int,
        wintypes.UINT,
    ]
    u.SendMessageTimeoutW.argtypes = [
        wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM, wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_size_t),
    ]  # fmt: skip
    return u


def desenho(u, lado):
    if lado not in PRONTOS:
        PRONTOS[lado] = u.LoadImageW(
            None, str(ICO), 1, lado, lado, 0x10
        )  # 1: ícone; 0x10: de arquivo
    return PRONTOS[lado]


def janelas(u, titulo):
    """Só janela de programa do Edge ou Chrome com este título, sem mais nada. Aba comum tem o nome do navegador junto."""
    achadas = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def olha(h, _):
        nome, classe = ctypes.create_unicode_buffer(120), ctypes.create_unicode_buffer(60)
        u.GetWindowTextW(h, nome, 120)
        if nome.value == titulo and u.IsWindowVisible(h):
            u.GetClassNameW(h, classe, 60)
            if classe.value.startswith('Chrome_WidgetWin'):
                achadas.append(h)
        return True

    u.EnumWindows(olha, 0)
    return achadas


def poe(titulo):
    """Quantas janelas receberam o ícone."""
    u, quantas = _u(), 0
    for h in janelas(u, titulo):
        try:
            escala = u.GetDpiForWindow(h) / 96
        except AttributeError:  # Windows antigo
            escala = 1
        for qual, lado in ((GRANDE, 32), (PEQUENO, 16)):
            icone, saida = desenho(u, round(lado * (escala or 1))), ctypes.c_size_t()
            u.SendMessageTimeoutW(h, PEGA, qual, 0, 2, 300, ctypes.byref(saida))
            if icone and saida.value != icone:
                u.SendMessageTimeoutW(h, POE, qual, icone, 2, 300, ctypes.byref(saida))
                quantas += qual == GRANDE
    return quantas


def cuida(titulo, segundos=15):
    """Chamado quando a página abre. O Edge põe o dele de novo quando termina de carregar, então insiste um pouco."""

    def anda():
        if not ANDANDO.acquire(blocking=False):
            return
        try:
            fim = time.monotonic() + segundos
            while time.monotonic() < fim:
                poe(titulo)
                time.sleep(0.4 if time.monotonic() < fim - segundos + 5 else 1.5)
        except OSError, AttributeError, ctypes.ArgumentError:
            pass  # é só enfeite: sem isto, o programa abre igual
        finally:
            ANDANDO.release()

    threading.Thread(target=anda, daemon=True).start()
