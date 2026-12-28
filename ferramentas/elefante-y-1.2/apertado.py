"""Compactador proprio, bem apertado e bem lento: adivinha cada bit pelo que veio antes (mistura de contextos)
e grava so a surpresa (codigo aritmetico). So numeros inteiros, entao volta igual em qualquer maquina."""

from array import array

# curva "S" so com inteiros: 33 pontos fixos, ligados por reta. Entra -2047..2047, sai chance de 0 a 65535
_K = [
    22,
    35,
    58,
    95,
    157,
    258,
    424,
    697,
    1141,
    1862,
    3018,
    4838,
    7625,
    11695,
    17230,
    24206,
    32768,
    41329,
    48305,
    53840,
    57910,
    60697,
    62517,
    63673,
    64394,
    64838,
    65111,
    65277,
    65378,
    65440,
    65477,
    65500,
    65513,
]


def _sq(d):
    d += 2048
    i = d >> 7
    f = d & 127
    return (_K[i] * (128 - f) + _K[min(i + 1, 32)] * f) >> 7


SQ = [_sq(i - 2048) for i in range(4096)]
ST = []
_x = 0
for _v in range(4096):
    while _x < 4095 and SQ[_x] < _v * 16 + 8:
        _x += 1
    ST.append(_x - 2048)
NC = 9
RT = 14
LIMITE = 40


def _modelo(dados, n, z, aprende):
    """dados!=None: compacta e devolve bytes. Senao: abre n bytes de z. aprende = texto lido antes, sem gravar."""
    B = 16
    while B < 22 and 1 << B < (n + len(aprende)) * 6:
        B += 1
    M = (1 << B) - 1
    P = [array('H', [32768]) * (1 << B) for _ in range(NC)]
    N = [bytearray(1 << B) for _ in range(NC)]
    W = [[11000] * NC for _ in range(256 * 3)]
    DT = [int(65536 / (i + 1.6)) for i in range(256)]
    LIM = LIMITE
    fonte = aprende + (dados or b'')
    hist = bytearray()
    lo = 0
    hi = 0xFFFFFFFF
    out = bytearray()
    x = 0
    pz = 0
    if dados is None:
        x = int.from_bytes(z[:4].ljust(4, b'\0'), 'big')
        pz = 4
    na = len(aprende)
    tot = na + n
    c4 = 0
    c8 = 0
    pal = 0
    pal2 = 0
    ult = {}
    mp = 0
    ml = 0
    for pos in range(tot):
        cod = pos >= na
        c = fonte[pos] if (not cod or dados is not None) else -1
        h = [
            0,
            (c4 & 0xFF) * 0x2F0B4C47 + 1,
            (c4 & 0xFFFF) * 0x3D4D51CB + 2,
            (c4 & 0xFFFFFF) * 0x2C1B3C6D + 3,
            (c4 & 0xFFFFFFFF) * 0x297A2D39 + 4,
            (pal * 0x1B873593) + 5,
            (c4 * 0x2F0B4C47 ^ c8 * 0x9E3779B1) + 6,
            (pal * 0x1B873593 + pal2 * 0x3C6EF372) + 7,
        ]
        h = [(v ^ (v >> 15)) & M for v in h]
        # contexto longo: ultima vez que apareceram os mesmos 5 bytes
        if ml and mp < len(hist):
            pass
        else:
            ml = 0
        esp = hist[mp] | 256 if ml else 0
        c0 = 1
        T0, T1, T2, T3, T4, T5, T6, T7, T8 = P
        ws = (0 if not ml else 1 if ml < 12 else 2) * 256
        for b in range(7, -1, -1):
            k = c0 * 0x9E35
            i0 = c0
            i1 = (h[1] + k) & M
            i2 = (h[2] + k) & M
            i3 = (h[3] + k) & M
            i4 = (h[4] + k) & M
            i5 = (h[5] + k) & M
            i7 = (h[6] + k) & M
            i8 = (h[7] + k) & M
            s0 = ST[T0[i0] >> 4]
            s1 = ST[T1[i1] >> 4]
            s2 = ST[T2[i2] >> 4]
            s3 = ST[T3[i3] >> 4]
            s4 = ST[T4[i4] >> 4]
            s5 = ST[T5[i5] >> 4]
            s7 = ST[T7[i7] >> 4]
            s8 = ST[T8[i8] >> 4]
            if esp and (esp >> (b + 1)) == c0:
                eb = (esp >> b) & 1
                i6 = (min(ml, 31) << 1) | eb
                s6 = ST[T6[i6] >> 4]
            else:
                i6 = -1
                s6 = 0
            w = W[ws + c0]
            d = (
                w[0] * s0
                + w[1] * s1
                + w[2] * s2
                + w[3] * s3
                + w[4] * s4
                + w[5] * s5
                + w[6] * s6
                + w[7] * s7
                + w[8] * s8
            ) >> 16
            p = SQ[d + 2048] if -2048 < d < 2048 else (65513 if d > 0 else 22)
            if cod:
                m = lo + ((hi - lo) >> 16) * p
                if dados is not None:
                    bit = (c >> b) & 1
                else:
                    bit = 1 if x <= m else 0
                if bit:
                    hi = m
                else:
                    lo = m + 1
                while not (lo ^ hi) & 0xFF000000:
                    if dados is not None:
                        out.append(hi >> 24)
                    else:
                        x = (x << 8) & 0xFFFFFFFF | (z[pz] if pz < len(z) else 0)
                        pz += 1
                    lo = (lo << 8) & 0xFFFFFFFF
                    hi = (hi << 8) & 0xFFFFFFFF | 255
            else:
                bit = (c >> b) & 1
            e = ((bit << 16) - p) * RT >> 4
            w[0] += (s0 * e + 32768) >> 16
            w[1] += (s1 * e + 32768) >> 16
            w[2] += (s2 * e + 32768) >> 16
            w[3] += (s3 * e + 32768) >> 16
            w[4] += (s4 * e + 32768) >> 16
            w[5] += (s5 * e + 32768) >> 16
            w[7] += (s7 * e + 32768) >> 16
            w[8] += (s8 * e + 32768) >> 16
            y = 65535 if bit else 0
            for T, Q, i in (
                (T0, N[0], i0),
                (T1, N[1], i1),
                (T2, N[2], i2),
                (T3, N[3], i3),
                (T4, N[4], i4),
                (T5, N[5], i5),
                (T7, N[7], i7),
                (T8, N[8], i8),
            ):
                q = Q[i]
                T[i] += ((y - T[i]) * DT[q]) >> 16
                if q < LIM:
                    Q[i] = q + 1
            if i6 >= 0:
                w[6] += (s6 * e + 32768) >> 16
                T6[i6] += (y - T6[i6]) >> 6
            c0 = c0 << 1 | bit
        c = c0 & 255
        hist.append(c)
        c8 = (c8 << 8 | c4 >> 24) & 0xFFFF
        c4 = (c4 << 8 | c) & 0xFFFFFFFF
        if ml and mp < len(hist) - 1 and hist[mp] == c:
            mp += 1
            ml += 1
        else:
            ml = 0
        if len(hist) >= 5:
            kk = bytes(hist[-5:])
            if not ml:
                mp = ult.get(kk, 0)
                if mp:
                    ml = 1
                    while ml < 32 and mp - ml - 1 >= 0 and hist[mp - 1 - ml] == hist[-1 - ml]:
                        ml += 1
            ult[kk] = len(hist)
        if c > 127 or 65 <= (c & 0xDF) <= 90:
            pal = (pal * 0x2F0B + (c | 32 if c < 128 else c) + 1) & 0xFFFFFFFF
        elif pal:
            pal2 = pal
            pal = 0
    if dados is not None:
        out += (
            bytes(((lo >> 24) + 1 if lo & 0xFFFFFF else lo >> 24,))
            if (lo >> 24) < (hi >> 24)
            else hi.to_bytes(4, 'big')
        )
        return bytes(out)
    return bytes(hist[na:])


def compacta(t, aprende=b''):
    return _modelo(t, len(t), None, aprende)


def abre(z, n, aprende=b''):
    return _modelo(None, n, z, aprende)
