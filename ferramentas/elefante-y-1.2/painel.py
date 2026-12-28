"""Elefante Y: painel dos codigos pessoais. So abre neste computador (127.0.0.1); nada sai para a internet."""

import json
import secrets
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import banco

PAGINA = r"""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Elefante Y · Meus códigos</title>
<style>
:root{color-scheme:light dark;--f:#f4f5f2;--c:#fff;--t:#1d2420;--m:#5d6962;--l:#d5dbd6;--a:#14694a;--at:#fff;--r:#a52a1f;--k:#e2efe8}
@media(prefers-color-scheme:dark){:root{--f:#151917;--c:#1e2421;--t:#e8ede9;--m:#9daaa2;--l:#343d38;--a:#6fcfa5;--at:#0d1a14;--r:#ff9a8d;--k:#26372f}}
*{box-sizing:border-box}body{margin:0;background:var(--f);color:var(--t);font:16px/1.5 system-ui,"Segoe UI",sans-serif}
main{max-width:980px;margin:auto;padding:28px 18px 60px}h1{font-size:1.6rem;margin:0}h2{font-size:1.05rem;margin:0 0 12px}p{margin:4px 0 20px;color:var(--m)}
.g{display:grid;grid-template-columns:1fr 1fr;gap:18px;align-items:start}@media(max-width:760px){.g{grid-template-columns:1fr}}
section{background:var(--c);border:1px solid var(--l);border-radius:10px;padding:18px;min-width:0}
label{display:block;font-size:.88rem;color:var(--m);margin-bottom:10px}input,textarea{display:block;width:100%;margin-top:4px;padding:9px 10px;font:inherit;color:var(--t);background:var(--f);border:1px solid var(--l);border-radius:7px}
textarea{min-height:110px;resize:vertical}.f{display:grid;grid-template-columns:90px 1fr;gap:10px}
button{font:inherit;padding:8px 14px;border-radius:7px;border:1px solid var(--l);background:transparent;color:var(--t);cursor:pointer}button.p{background:var(--a);color:var(--at);border-color:var(--a);font-weight:600}button.x{color:var(--r)}
:focus-visible{outline:3px solid var(--a);outline-offset:2px}
ul{list-style:none;margin:16px 0 0;padding:0}li{display:flex;gap:10px;align-items:center;padding:9px 0;border-top:1px solid var(--l)}li b{background:var(--k);padding:2px 9px;border-radius:6px;font-family:Consolas,monospace}li span{flex:1;min-width:0;overflow-wrap:anywhere}li button{padding:4px 10px;font-size:.88rem}
.s{white-space:pre-wrap;overflow-wrap:anywhere;background:var(--f);border:1px solid var(--l);border-radius:7px;padding:10px;min-height:48px;margin:4px 0 12px}.n{font-size:.9rem;color:var(--m)}#av{min-height:1.5em;margin:10px 0 0;font-size:.93rem}#av.e{color:var(--r)}
</style><main><h1>Elefante Y · Meus códigos</h1><p>Troque nomes e frases longas por códigos curtos. O texto original nunca muda; o programa traduz na ida e na volta.</p><div class="g">
<section><h2 id="tf">Novo código</h2><form id="f"><div class="f"><label>Código<input id="c" maxlength="12" autocomplete="off" required placeholder="1"></label><label>Significa<input id="s" maxlength="200" autocomplete="off" required placeholder="José Cardoso"></label></div><button class="p" id="ok">Criar código</button> <button type="button" id="cc" hidden>Cancelar</button></form><div id="av" role="status"></div><ul id="l"></ul></section>
<section><h2>Prévia</h2><label>Antes<textarea id="t"></textarea></label><div class="n">Depois</div><div class="s" id="d"></div><div class="n" id="g"></div><p class="n" style="margin:14px 0 0">^2 = primeira letra maiúscula. ^^2 = tudo maiúsculo. \1 = o número 1 de verdade, não o código.</p></section></div></main>
<script>
const K="@@CHAVE@@",$=i=>document.getElementById(i);let troca=null,tem=[];
async function pede(u,b){const r=await fetch(u,{method:"POST",headers:{"X-Chave":K,"Content-Type":"application/json"},body:JSON.stringify(b||{})});const j=await r.json();if(!r.ok)throw Error(j.erro);return j}
function avisa(t,e){$("av").textContent=t;$("av").className=e?"e":""}
function limpa(){troca=null;$("f").reset();$("c").readOnly=false;$("tf").textContent="Novo código";$("ok").textContent="Criar código";$("cc").hidden=true}
function lista(j){tem=j.codigos;const l=$("l");l.replaceChildren();if(!tem.length){const x=document.createElement("li");x.textContent="Nenhum código ainda. Crie o primeiro acima.";l.append(x)}
for(const [c,s] of tem){const x=document.createElement("li"),b=document.createElement("b"),p=document.createElement("span"),t=document.createElement("button"),r=document.createElement("button");b.textContent=c;p.textContent=s;t.textContent="Trocar";r.textContent="Remover";r.className="x";t.setAttribute("aria-label","Trocar o código "+c);r.setAttribute("aria-label","Remover o código "+c);
t.onclick=()=>{troca=c;$("c").value=c;$("c").readOnly=true;$("s").value=s;$("tf").textContent="Trocar o significado de "+c;$("ok").textContent="Salvar troca";$("cc").hidden=false;$("s").focus()};
r.onclick=async()=>{if(!confirm("Remover o código "+c+" ("+s+")? Os textos guardados não mudam."))return;try{lista(await pede("/muda",{acao:"remover",codigo:c}));limpa();avisa("Código "+c+" removido.")}catch(e){avisa(e.message,1)}};x.append(b,p,t,r);l.append(x)}previa()}
$("f").onsubmit=async e=>{e.preventDefault();const c=$("c").value.trim(),s=$("s").value.trim();try{lista(await pede("/muda",{acao:troca?"trocar":"criar",codigo:c,texto:s}));limpa();avisa("Pronto: "+c+" = "+s);$("c").focus()}catch(x){avisa(x.message,1)}};
$("cc").onclick=()=>{limpa();avisa("")};let n=0;
async function previa(){const m=++n,t=$("t").value;try{const j=await pede("/previa",{texto:t});if(m!=n)return;$("d").textContent=j.depois;$("g").textContent=t?`${j.antes} letras viraram ${j.agora}. ${j.volta?"Conferido: volta idêntico.":"Não dá para usar códigos neste texto."}`:"Escreva um texto acima para ver como fica."}catch(e){if(m==n)$("g").textContent=e.message}}
$("t").oninput=previa;$("t").value="José Cardoso gosta de banana. Banana faz bem, e José Cardoso come 1 por dia.";pede("/lista").then(lista).catch(e=>avisa(e.message,1));
</script></html>"""


def servidor(caminho, porta=0):
    chave = secrets.token_urlsafe(16)

    class P(BaseHTTPRequestHandler):
        timeout = 20  # conexao parada nao segura o painel

        def log_message(self, *a):
            pass

        def manda(self, cod, corpo, tipo='application/json'):
            c = corpo.encode('utf-8', 'surrogatepass')
            self.send_response(cod)
            self.send_header('Content-Type', tipo + '; charset=utf-8')
            self.send_header('Content-Length', str(len(c)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Frame-Options', 'DENY')
            self.end_headers()
            self.wfile.write(c)

        def daqui(self):
            return self.headers.get('Host') == f'127.0.0.1:{self.server.server_port}'

        def do_GET(self):
            if self.daqui() and self.path == '/?' + chave:
                self.manda(200, PAGINA.replace('@@CHAVE@@', chave), 'text/html')
            else:
                self.manda(403, 'Abra o painel pelo endereco mostrado no programa.', 'text/plain')

        def do_POST(self):
            n = int(self.headers.get('Content-Length') or 0)
            if (
                not self.daqui()
                or not secrets.compare_digest(self.headers.get('X-Chave') or '', chave)
                or n > 2_000_000
            ):
                return self.manda(403, '{"erro":"Sem permissao."}')
            b = None
            try:
                p = json.loads(self.rfile.read(n))
                b = banco.Banco(caminho)
                if self.path == '/previa':
                    t = p['texto']
                    e, ok = b.codigos().seguro(t)
                    r = dict(depois=e, antes=len(t), agora=len(e), volta=ok)
                elif self.path in ('/lista', '/muda'):
                    if self.path == '/muda':
                        if p['acao'] not in ('criar', 'trocar', 'remover'):
                            raise banco.Erro('Acao desconhecida.')
                        b.muda_codigo(p['acao'], p['codigo'], p.get('texto'))
                    r = dict(versao=b.versao(), codigos=list(b.codigos().mapa.items()))
                else:
                    return self.manda(404, '{"erro":"Nao existe."}')
                self.manda(200, json.dumps(r))
            except (banco.Erro, KeyError, ValueError, TypeError, banco.sqlite3.DatabaseError) as e:
                self.manda(400, json.dumps({'erro': str(e)}))
            finally:
                if b:
                    b.fecha()

    s = ThreadingHTTPServer(('127.0.0.1', porta), P)
    return s, f'http://127.0.0.1:{s.server_port}/?{chave}'


def abre(caminho, porta, navegador):
    s, url = servidor(caminho, porta)
    print(f'Painel aberto em {url}\nPara fechar, aperte Ctrl+C.', flush=True)
    if navegador:
        webbrowser.open(url)
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        s.server_close()
