"""IAs por API, com a chave da propria pessoa. Mesma forma de uso da conversa.chama; as respostas saem no formato do Ollama.
A chave fica cifrada pelo Windows (DPAPI, so este usuario abre) e so vai no cabecalho para o endereco do servico, sem seguir redirecionamento."""

import base64
import ctypes
import http.client
import io
import json
import os
import re
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import problemas as PB

ARQ = Path(__file__).resolve().parents[2] / 'bancos/nuvem.json'
ESPERA, TOTAL, MAXIMO = (
    180,
    600,
    16 << 20,
)  # segundos sem chegar nada, segundos no total, bytes por resposta
TRAVA = threading.Lock()


def _S(id, nome, url_base, site, modelos, ve, gratis=''):
    return dict(
        gratis=gratis,
        id=id,
        nome=nome,
        url_base=url_base,
        site_da_chave=site,
        modelos_sugeridos=modelos,
        ve_imagem=ve,
    )


# Enderecos e nomes conferidos na documentacao oficial em 26/12/2026. ve_imagem vale para o primeiro modelo sugerido.
SERVICOS = [
    # https://developers.openai.com/api/docs/models  e  .../api/reference/resources/chat/subresources/completions/methods/create
    _S(
        'openai',
        'OpenAI',
        'https://api.openai.com/v1',
        'https://platform.openai.com/api-keys',
        ['gpt-6-luna', 'gpt-6.1-terra', 'gpt-6.2-sol', 'gpt-6.3-astra'],
        True,
    ),
    # https://platform.claude.com/docs/en/models/overview  .../api/versioning  .../build-with-claude/structured-outputs
    _S(
        'anthropic',
        'Anthropic (Claude)',
        'https://api.anthropic.com/v1',
        'https://platform.claude.com/settings/keys',
        ['claude-sonnet-5-6', 'claude-haiku-5-5', 'claude-opus-5-6'],
        True,
    ),
    # https://aistudio.google.com/docs/models  .../docs/structured-output?generate-content=true  .../docs/thinking?generate-content=true
    _S(
        'gemini',
        'Google Gemini',
        'https://generativelanguage.googleapis.com/v1beta',
        'https://aistudio.google.com/apikey',
        ['gemini-3.8-flash', 'gemini-3.5-flash-lite', 'gemini-4-neon'],
        True,
        'Tem plano grátis no gemini-3.8-flash, com limite. No grátis, o Google pode ler e usar o que você manda para melhorar os produtos dele: não mande nada pessoal. Só para maiores de 18 anos.',
    ),
    # https://openrouter.ai/docs/quickstart  e  https://openrouter.ai/api/v1/models
    _S(
        'openrouter',
        'OpenRouter',
        'https://openrouter.ai/api/v1',
        'https://openrouter.ai/settings/keys',
        [
            'openrouter/free',
            'openai/gpt-6-luna',
            'google/gemini-3.8-flash',
            'anthropic/claude-sonnet-5.6',
        ],
        True,
        'O modelo openrouter/free é grátis: até 50 pedidos por dia, o que dá umas 10 perguntas. O cuidado com os dados muda de um modelo para outro.',
    ),
    # https://console.groq.com/docs/vision  .../docs/models  .../docs/structured-outputs  (so o qwen ve imagem)
    _S(
        'groq',
        'Groq',
        'https://api.groq.com/openai/v1',
        'https://console.groq.com/keys',
        ['qwen/qwen3.8-27b', 'openai/gpt-oss-120b', 'openai/gpt-oss-20b'],
        True,
        'Tem plano grátis, com limite por dia: na nossa conta, umas 20 a 30 perguntas. A Groq diz que, por padrão, não guarda o que você manda.',
    ),
    # https://api-docs.deepseek.com/quick_start/pricing  .../guides/json_mode  .../guides/thinking_mode  (o v4-pro nao ve imagem)
    _S(
        'deepseek',
        'DeepSeek',
        'https://api.deepseek.com',
        'https://platform.deepseek.com/api_keys',
        ['deepseek-flash', 'deepseek-v4-pro'],
        True,
    ),
    # https://docs.mistral.ai/studio-api/conversations/vision  .../api/endpoint/chat
    _S(
        'mistral',
        'Mistral',
        'https://api.mistral.ai/v1',
        'https://console.mistral.ai/api-keys',
        ['mistral-small-2506', 'mistral-large-4-0', 'ministral-14b-2512'],
        True,
    ),
    _S('outro', 'Outro (compatível com OpenAI)', '', '', [], True),
]


def _servico(id):
    return next((s for s in SERVICOS if s['id'] == id), None)


AVISOS = dict(  # motivo: (tipo que a tela ja conhece, texto)
    chave=(
        'outro',
        'A chave não foi aceita. Confira se copiou inteira ou crie outra no site do serviço.',
    ),
    credito=(
        'outro',
        'A conta está sem crédito ou bateu o limite de gasto. Veja no site do serviço.',
    ),
    limite=('demora', 'Muitos pedidos em pouco tempo. Espere um minuto e tente de novo.'),
    modelo=('semia', 'Esse modelo não existe ou a sua chave não tem acesso a ele.'),
    semnet=('semnet', 'Não consegui chegar no serviço. Confira a internet.'),
    local=('outro', 'O servidor neste PC não respondeu. Confira se ele está aberto.'),
    certificado=('outro', 'Não consegui conferir o certificado do serviço, então não mandei nada.'),
    demora=('demora', 'O serviço demorou demais para responder.'),
    fora=('demora', 'O serviço está com problema agora. Tente de novo daqui a pouco.'),
    cortou=('cortou', 'A resposta parou no meio.'),
    grande=('outro', 'O pedido ou a resposta ficou grande demais.'),
    desvio=('outro', 'O serviço tentou mandar o pedido para outro endereço. Parei por segurança.'),
    imagem=('imagem', 'O serviço recusou a imagem. Esse modelo talvez só leia texto.'),
    recusou=('vazio', 'O serviço não quis responder a esse pedido.'),
    chaveiro=('outro', 'Não consegui abrir a chave guardada. Grave a chave de novo.'),
    pedido=('outro', 'O serviço recusou o pedido.'),
)


class Erro(PB.Falha):
    """str(e) e e.aviso: texto em portugues. e.tipo: um dos tipos do problemas.py. Nunca leva a chave nem o texto do servico."""

    def __init__(s, motivo):
        t, s.aviso = AVISOS[motivo]
        super().__init__(t)
        s.motivo, s.args = motivo, (s.aviso,)


# ---------- chaveiro ----------
class _Blob(ctypes.Structure):
    _fields_ = [('n', ctypes.c_uint32), ('p', ctypes.c_void_p)]


def _dpapi(dados, abrir=False):
    c, k = ctypes.WinDLL('crypt32', use_last_error=True), ctypes.WinDLL('kernel32')
    k.LocalFree.argtypes = [ctypes.c_void_p]
    b = ctypes.create_string_buffer(dados, len(dados))
    e, s = _Blob(len(dados), ctypes.cast(b, ctypes.c_void_p)), _Blob()
    f = c.CryptUnprotectData if abrir else c.CryptProtectData
    if not f(ctypes.byref(e), None, None, None, None, 1, ctypes.byref(s)):
        raise Erro('chaveiro')  # 1: sem janela; escopo do usuario
    try:
        return ctypes.string_at(s.p, s.n)
    finally:
        k.LocalFree(s.p)


def _le():
    try:
        d = json.loads(ARQ.read_text('utf-8'))
    except OSError, ValueError:
        return {}
    return d if isinstance(d, dict) else {}


def _grava(d):
    ARQ.parent.mkdir(parents=True, exist_ok=True)
    n = ARQ.with_suffix('.novo')
    n.write_text(json.dumps(d, ensure_ascii=False, indent=1), 'utf-8')
    os.replace(n, ARQ)


LOCAIS = ('localhost', '127.0.0.1', '::1')


def _url(u):
    """So https, ou http neste PC. Sem usuario, consulta nem ancora."""
    u = str(u).strip().rstrip('/')
    try:
        p = urllib.parse.urlsplit(u)
        _ = p.port  # le a porta so para recusar numero invalido
    except ValueError:
        p = None
    if (
        not p
        or not p.hostname
        or '@' in p.netloc
        or p.query
        or p.fragment
        or re.search(r'[^!-~]|\\', u)
        or not (p.scheme == 'https' or p.scheme == 'http' and p.hostname in LOCAIS)
    ):
        raise ValueError('O endereço precisa começar com https:// (http:// só vale para este PC).')
    return u[: -len('/chat/completions')] if u.endswith('/chat/completions') else u


def guarda(servico, chave, modelo, url_base=''):
    """Grava e devolve o id. Erros saem como ValueError com texto para a pessoa."""
    s = _servico(servico)
    chave, modelo = str(chave).strip(), str(modelo).strip()
    if not s:
        raise ValueError('Serviço desconhecido.')
    if not re.fullmatch(r'[\w.:/@\[\]+-]{1,200}', modelo) or '..' in modelo:
        raise ValueError('Nome de modelo inválido.')
    if not re.fullmatch(r'[!-~]{8,500}', chave) and not (servico == 'outro' and not chave):
        raise ValueError('A chave parece incompleta ou tem espaço ou acento no meio.')
    url = (
        _url(url_base) if servico == 'outro' else ''
    )  # nos servicos conhecidos o endereco e fixo: a chave nao vai para outro lugar
    i = f'nuvem/{servico}/{modelo}'
    with TRAVA:
        _grava(
            {
                **_le(),
                i: dict(
                    servico=servico,
                    modelo=modelo,
                    url=url,
                    final='…' + chave[-4:] if len(chave) >= 8 else '',
                    chave=base64.b64encode(_dpapi(chave.encode())).decode(),
                ),
            }
        )
    return i


def lista():
    return [
        dict(
            id=i,
            nome=_servico(c['servico'])['nome'],
            modelo=c['modelo'],
            final=c['final'],
            url=c['url'] or _servico(c['servico'])['url_base'],
        )
        for i, c in _le().items()
        if _servico(c.get('servico'))
    ]


def apaga(id):
    with TRAVA:
        d = _le()
        if d.pop(id, None) is not None:
            _grava(d)


def nomes():
    return [x['id'] for x in lista()]


# ---------- montagem do pedido ----------
def _mime(b64):
    return 'image/png' if base64.b64decode(b64[:12]).startswith(b'\x89PNG') else 'image/jpeg'


def _limpo(e):
    """Esquema aceito pelos modos estritos: todo objeto fechado e com tudo obrigatorio, sem limites de tamanho."""
    if isinstance(e, list):
        return [_limpo(x) for x in e]
    if not isinstance(e, dict):
        return e
    o = {
        k: (
            {n: _limpo(v) for n, v in v.items()}
            if k in ('properties', '$defs')
            else v
            if k in ('enum', 'const', 'required')
            else _limpo(v)
        )
        for k, v in e.items()
        if k not in ('maxItems', 'minItems', 'maxLength', 'minLength', 'minimum', 'maximum')
    }
    if o.get('type') == 'object':
        o.update(additionalProperties=False, required=list(o.get('properties', {})))
    return o


def _pedido(sv, modelo, msgs, n, fluxo, esq, pensa, nivel):
    """(caminho, cabecalhos sem a chave, corpo). nivel 0: completo; 1: JSON pedido no texto; 2: so o basico."""
    nativo = esq and nivel == 0 and not (sv == 'groq' and fluxo)
    extra = nivel < 2
    forca = 'medium' if pensa else 'low'
    sis = [m['content'] for m in msgs if m['role'] == 'system']
    if esq and (not nativo or sv == 'deepseek'):
        sis.append(
            'Responda só com um JSON válido, sem cercas e sem texto em volta, que siga este JSON Schema:\n'
            + json.dumps(esq, ensure_ascii=False)
        )
    sis = '\n\n'.join(sis)
    conv = [
        (m['role'], m.get('content') or '', m.get('images') or [])
        for m in msgs
        if m['role'] != 'system'
    ]
    teto = n + (1500 if pensa else 0)  # folga: o rascunho dos modelos que pensam conta no limite
    teto += dict(mistral=0, deepseek=4000 if pensa else 0, groq=2000).get(sv, 4000)
    if sv == 'anthropic':
        d = dict(
            model=modelo,
            max_tokens=teto,
            stream=fluxo,
            messages=[
                dict(
                    role=r,
                    content=[
                        dict(type='image', source=dict(type='base64', media_type=_mime(i), data=i))
                        for i in im
                    ]
                    + [dict(type='text', text=t or '(vazio)')],
                )
                for r, t, im in conv
            ],
        )
        if sis:
            d['system'] = sis
        o = dict(effort=forca) if extra else {}
        if nativo:
            o['format'] = dict(type='json_schema', schema=_limpo(esq))
        if o:
            d['output_config'] = o
        return '/messages', {'anthropic-version': '2026-10-21'}, d
    if sv == 'gemini':
        d = dict(
            contents=[
                dict(
                    role='model' if r == 'assistant' else 'user',
                    parts=[dict(inlineData=dict(mimeType=_mime(i), data=i)) for i in im]
                    + [dict(text=t or '(vazio)')],
                )
                for r, t, im in conv
            ]
        )
        if sis:
            d['systemInstruction'] = dict(parts=[dict(text=sis)])
        g = dict(maxOutputTokens=teto)
        if extra:
            g['thinkingConfig'] = dict(thinkingLevel=forca)
        if nativo:
            g['responseFormat'] = dict(text=dict(mimeType='APPLICATION_JSON', schema=esq))
        d['generationConfig'] = g
        m = urllib.parse.quote(modelo.removeprefix('models/'), safe='')
        return (
            f"/models/{m}:{'streamGenerateContent?alt=sse' if fluxo else 'generateContent'}",
            {},
            d,
        )
    L = [dict(role='system', content=sis)] if sis else []
    for r, t, im in conv:
        if im:
            t = [dict(type='text', text=t or '(imagem)')] + [
                dict(type='image_url', image_url=dict(url=f'data:{_mime(i)};base64,{i}'))
                for i in im
            ]
        L.append(dict(role=r, content=t))
    d = dict(model=modelo, messages=L, stream=fluxo)
    d['max_completion_tokens' if sv in ('openai', 'groq') else 'max_tokens'] = teto
    if extra:
        if sv in ('groq', 'mistral', 'outro'):
            d['temperature'] = 0 if esq else 0.3
        if sv == 'openai' or sv == 'groq' and 'gpt-oss' in modelo:
            d['reasoning_effort'] = forca
        if sv == 'deepseek' and not pensa:
            d['thinking'] = dict(type='disabled')
    if nativo:
        d['response_format'] = (
            dict(type='json_object')
            if sv == 'deepseek'
            else dict(
                type='json_schema',
                json_schema=dict(name='resposta', strict=True, schema=_limpo(esq)),
            )
        )
    return '/chat/completions', {}, d


# ---------- rede ----------
class _SemDesvio(urllib.request.HTTPRedirectHandler):
    def redirect_request(s, *a):
        return None


def _classifica(cod, corpo, imagem):
    x = corpo.lower()
    if 300 <= cod < 400:
        return 'desvio'
    if (
        cod == 401
        or 'api_key_invalid' in x
        or 'invalid_api_key' in x
        or 'incorrect api key' in x
        or 'api key not valid' in x
    ):
        return 'chave'
    if cod == 402 or any(
        k in x
        for k in (
            'insufficient_quota',
            'credit_balance',
            'credit balance',
            'spend_limit',
            'spend limit',
            'insufficient balance',
            'insufficient credit',
            'billing_error',
            'usage_limit_exceeded',
        )
    ):
        return 'credito'
    if cod == 429:
        return 'limite'
    if cod == 413:
        return 'grande'
    if cod >= 500:
        return 'fora'
    if (
        'model_not_found' in x
        or 'model_decommissioned' in x
        or cod in (400, 404)
        and 'model' in x
        and re.search(r'not.found|does not exist|invalid.model|not a valid model|decommission', x)
    ):
        return 'modelo'
    if cod == 403:
        return 'chave'
    if cod == 404:
        return 'modelo'
    if imagem and cod in (400, 415, 422) and ('image' in x or 'vision' in x):
        return 'imagem'
    return 'pedido'


def _abre(url, cab, corpo):
    local = urllib.parse.urlsplit(url).hostname in LOCAIS

    def vai(ctx):
        o = urllib.request.build_opener(
            _SemDesvio,
            *([urllib.request.ProxyHandler({})] if local else []),
            *([urllib.request.HTTPSHandler(context=ctx)] if ctx else []),
        )
        return o.open(urllib.request.Request(url, corpo, cab), timeout=ESPERA)

    try:
        try:
            return vai(None)
        except urllib.error.URLError as e:  # certificado vencido guardado no Windows: tenta so com as raizes, sem desligar a conferencia
            if isinstance(e, urllib.error.HTTPError) or not isinstance(
                e.reason, ssl.SSLCertVerificationError
            ):
                raise
            import bases

            return vai(bases.contexto_raiz())
    except urllib.error.HTTPError:
        raise
    except (OSError, ValueError, ImportError, http.client.HTTPException) as e:
        r = getattr(e, 'reason', e)
        raise Erro(
            'certificado'
            if isinstance(r, ssl.SSLError)
            else 'demora'
            if isinstance(r, TimeoutError)
            else 'local'
            if local
            else 'semnet'
        ) from None


def _manda(c, msgs, n, fluxo, esq, pensa):
    sv = c['servico']
    base = c['url'] or _servico(sv)['url_base']
    try:
        chave = _dpapi(base64.b64decode(c['chave']), True).decode('ascii')
    except ValueError, KeyError:
        raise Erro('chaveiro') from None
    imagem = any(m.get('images') for m in msgs)
    niveis = (0, 1, 2) if esq else (0, 2)
    for nivel in niveis:
        caminho, cab, d = _pedido(sv, c['modelo'], msgs, n, fluxo, esq, pensa, nivel)
        cab.update({'Content-Type': 'application/json', 'User-Agent': 'ElefanteY/1.0'})
        if chave:
            cab.update(
                {'x-api-key': chave}
                if sv == 'anthropic'
                else {'x-goog-api-key': chave}
                if sv == 'gemini'
                else {'Authorization': 'Bearer ' + chave}
            )
        try:
            return _abre(base + caminho, cab, json.dumps(d).encode())
        except urllib.error.HTTPError as e:
            try:
                corpo = e.read(8000).decode('utf-8', 'replace')
            except OSError, http.client.HTTPException:
                corpo = ''
            e.close()
            motivo = _classifica(e.code, corpo, imagem)
            if (
                motivo not in ('pedido', 'imagem')
                or e.code not in (400, 422)
                or nivel == niveis[-1]
            ):
                raise Erro(motivo) from None


# ---------- resposta ----------
def _interpreta(sv, d):
    """De um pedaco (fluxo) ou da resposta inteira: (texto, acabou, recusou). Erro dentro do corpo vira Erro."""
    if not isinstance(d, dict):
        raise Erro('cortou')
    if d.get('error') or d.get('type') == 'error':
        m = _classifica(0, json.dumps(d), False)
        er = d.get('error')
        k = str(er.get('type', '')) + str(er.get('code', '')) if isinstance(er, dict) else ''
        raise Erro(
            m
            if m != 'pedido'
            else 'limite'
            if 'rate_limit' in k or '429' in k
            else 'fora'
            if 'overloaded' in k or 'api_error' in k
            else 'cortou'
        )
    if sv == 'anthropic':
        t = d.get('type')
        x = d.get('delta') or {}
        if t == 'message':
            return (
                ''.join(b.get('text', '') for b in d.get('content', []) if b.get('type') == 'text'),
                True,
                d.get('stop_reason') == 'refusal',
            )
        return (
            x.get('text', '') if x.get('type') == 'text_delta' else '',
            t == 'message_stop',
            x.get('stop_reason') == 'refusal',
        )
    if sv == 'gemini':
        if (d.get('promptFeedback') or {}).get('blockReason'):
            raise Erro('recusou')
        k = (d.get('candidates') or [{}])[0]
        fim = k.get('finishReason')
        return (
            ''.join(
                p.get('text', '')
                for p in (k.get('content') or {}).get('parts', [])
                if not p.get('thought')
            ),
            bool(fim),
            fim in ('SAFETY', 'RECITATION', 'PROHIBITED_CONTENT', 'BLOCKLIST'),
        )
    if not d.get('choices'):
        return '', False, False
    k = d['choices'][0]
    m = k.get('delta') or k.get('message') or {}
    t = m.get('content') or ''
    if isinstance(t, list):
        t = ''.join(
            p.get('text', '') for p in t if p.get('type') == 'text'
        )  # Mistral que pensa manda lista
    return (
        t,
        bool(k.get('finish_reason')),
        bool(m.get('refusal')) or k.get('finish_reason') == 'content_filter',
    )


def _json_limpo(t):
    t = re.sub(r'^```\w*\s*|\s*```$', '', t.strip())
    if t[:1] not in ('{', '['):
        m = re.search(r'[{\[].*[}\]]', t, re.S)
        if m:
            t = m[0]
    return t


def _inteira(r):
    b = bytearray()
    ate = time.time() + TOTAL
    while k := r.read1(1 << 16):
        b += k
        if len(b) > MAXIMO:
            raise Erro('grande')
        if time.time() > ate:
            raise Erro('demora')
    return json.loads(b)


def _eventos(r):
    total, ate = 0, time.time() + TOTAL
    while l := r.readline(1 << 20):
        total += len(l)
        if total > MAXIMO:
            raise Erro('grande')
        if time.time() > ate:
            raise Erro('demora')
        if l.startswith(b'data:') and l.endswith(b'\n'):
            x = l[5:].strip().decode('utf-8', 'replace')
            if x == '[DONE]':
                yield None
                return
            if x:
                yield json.loads(x)


def _linhas(sv, r, esq):
    """Linhas no formato do Ollama. Com esquema, junta tudo para poder tirar a cerca."""

    def linha(**k):
        return (json.dumps(k, ensure_ascii=False) + '\n').encode()

    def fala(t):
        return linha(message=dict(role='assistant', content=t), done=False)

    tudo, fim, nao, veio = '', False, False, False
    try:
        for d in _eventos(r):
            if d is None:
                fim = True
                break
            t, acabou, recusa = _interpreta(sv, d)
            fim |= acabou
            nao |= recusa
            if not t:
                continue
            veio = True
            if esq:
                tudo += t
            else:
                yield fala(t)
        if not fim:
            raise Erro('cortou')
        if nao and not veio:
            raise Erro('recusou')
        if tudo:
            yield fala(_json_limpo(tudo))
        yield linha(message=dict(role='assistant', content=''), done=True)
    except Erro as e:
        yield linha(error=e.aviso, done=True)
    except TimeoutError:
        yield linha(error=AVISOS['demora'][1], done=True)
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        IndexError,
        http.client.HTTPException,
    ):
        yield linha(error=AVISOS['cortou'][1], done=True)
    finally:
        r.close()


class _Fluxo:
    def __init__(s, g, r):
        s.g, s.r = g, r

    def __iter__(s):
        return s.g

    def __enter__(s):
        return s

    def __exit__(s, *a):
        s.close()

    def close(s):
        s.g.close()
        s.r.close()


def chama(ia, msgs, n, fluxo, esq=None, pensa=False):
    """Igual a conversa.chama. Falha antes de responder levanta Erro; no meio do fluxo chega uma linha com "error"."""
    c = _le().get(ia)
    if not c or not _servico(c.get('servico')):
        raise Erro('modelo')
    r = _manda(c, msgs, n, fluxo, esq, pensa)
    if fluxo:
        return _Fluxo(_linhas(c['servico'], r, esq), r)
    try:
        with r:
            t, _, nao = _interpreta(c['servico'], _inteira(r))
    except TimeoutError:
        raise Erro('demora') from None
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        IndexError,
        http.client.HTTPException,
    ):
        raise Erro('cortou') from None
    if nao and not t:
        raise Erro('recusou')
    return io.BytesIO(
        json.dumps(
            dict(message=dict(role='assistant', content=_json_limpo(t) if esq else t), done=True),
            ensure_ascii=False,
        ).encode()
    )


def testa(id):
    """Uma pergunta minima, para saber se a chave e o modelo funcionam."""
    try:
        chama(id, [dict(role='user', content='Responda só: ok')], 16, False)
    except Erro as e:
        return dict(ok=False, aviso=e.aviso if id in _le() else 'Essa IA não está guardada.')
    return dict(ok=True, aviso='Funcionou: a chave e o modelo foram aceitos.')
