"""Servidor HTTP local: MCP para o Claude, painel do celular e API do painel.

Rotas:
* ``POST /mcp/<segredo>``      — MCP (o túnel publica só esta URL);
* ``POST /mcp`` + ``Authorization: Bearer <segredo>`` — alternativa por cabeçalho;
* ``GET  /painel?t=<segredo>`` — painel para o navegador do celular;
* ``GET/POST /api/...?t=<segredo>`` — ações do painel e da linha de comando;
* ``GET  /saude``               — verificação sem dados.

Escuta apenas em 127.0.0.1; o acesso externo passa pelo túnel HTTPS.
"""
from __future__ import annotations

import hmac
import ipaddress
import json
import shutil
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from . import painel as painel_mod
from .estudo_xadrez import ler_preferencias
from .mcp import ServidorMCP
from .servico import ErroUso, Servico

PAINEL = Path(__file__).with_name("painel.html")
ORIGENS_OK = ("claude.ai", "claude.com", "anthropic.com")
LIMITE_CORPO = 2_000_000
REDES_ANTHROPIC = ("160.79.104.0/21",)  # saída dos conectores do claude.ai (docs de autenticação de conectores)
REENVIO_S = 3.0  # depois de terminada, a mesma chamada repetida em até 3 s é reenvio da rede, não um pedido novo


class Reenvios:
    """Idempotência do /mcp: se a MESMA chamada de ferramenta (corpo idêntico, inclusive o id do JSON-RPC) chega de
    novo enquanto a primeira ainda roda, ou logo depois de ela terminar, é um reenvio (a resposta se perdeu no
    caminho e alguém repetiu o POST): devolve a mesma resposta em vez de executar duas vezes — tocar, digitar ou
    mandar infravermelho em dobro. Um pedido de verdade repetido pelo Claude chega bem depois (ele precisa ler a
    resposta e escrever o próximo), fora da janela."""

    def __init__(self, janela: float = REENVIO_S):
        self.janela = janela
        self.trava = threading.Lock()
        self.itens: dict[str, dict] = {}

    @staticmethod
    def chave(bruto: bytes, corpo) -> str | None:
        msgs = corpo if isinstance(corpo, list) else [corpo]
        if not any(isinstance(m, dict) and m.get("method") == "tools/call" for m in msgs):
            return None  # só chamadas de ferramenta têm efeito; o resto pode repetir à vontade
        import hashlib
        return hashlib.sha256(bruto).hexdigest()

    def executar(self, chave: str | None, fazer):
        """(status, resposta, era_reenvio)."""
        if chave is None:
            return (*fazer(), False)
        agora = time.time()
        with self.trava:
            for k in [k for k, v in self.itens.items() if v["fim"] and agora - v["fim"] > self.janela]:
                del self.itens[k]
            item = self.itens.get(chave)
            dono = item is None
            if dono:
                item = self.itens[chave] = {"pronto": threading.Event(), "fim": 0.0, "resposta": None}
        if not dono:
            item["pronto"].wait(300)
            if item["resposta"] is not None:
                return (*item["resposta"], True)
            return (*fazer(), False)  # a primeira falhou sem resposta: executa esta
        try:
            item["resposta"] = fazer()
            return (*item["resposta"], False)
        finally:
            item["fim"] = time.time()
            item["pronto"].set()


class Origens:
    """De onde vêm as chamadas ao /mcp pelo túnel (X-Forwarded-For). Modo 'observar' só registra;
    'exigir' recusa (403) o que estiver fora das redes permitidas. Chamadas locais (sem o cabeçalho) passam."""

    def __init__(self, pasta: Path, ler_config=None):
        self.arq = Path(pasta) / "origens.json"
        self.ler_config = ler_config or (lambda: {})
        self.trava = threading.Lock()

    def politica(self) -> dict:
        p = dict(self.ler_config() or {})
        p.setdefault("modo", "observar")
        p.setdefault("redes", list(REDES_ANTHROPIC))
        return p

    @staticmethod
    def dentro(ip: str, redes) -> bool:
        try:
            a = ipaddress.ip_address(ip)
            return any(a in ipaddress.ip_network(r, strict=False) for r in redes)
        except ValueError:
            return False

    def verificar(self, xff: str | None) -> bool:
        if not xff:
            return True
        # o proxy confiável (ngrok/Cloudflare) acrescenta o IP real no FIM; o começo vem do próprio cliente
        ip = xff.split(",")[-1].strip()
        pol = self.politica()
        ok = self.dentro(ip, pol["redes"])
        with self.trava:
            try:
                d = json.loads(self.arq.read_text())
            except (OSError, ValueError):
                d = {}
            e = d.setdefault(ip, {"n": 0, "permitida": ok})
            e["n"] += 1
            e["ultima"] = time.strftime("%d/%m %H:%M:%S")
            if len(d) > 200:
                d = dict(sorted(d.items(), key=lambda kv: -kv[1]["n"])[:200])
            self.arq.write_text(json.dumps(d, indent=1))
        return ok or pol["modo"] != "exigir"


class Notificador:
    """Anuncia cada envio no celular: número falado em voz alta, linha grande no
    Termux e notificação persistente com o botão “Reagiu — pausar”."""

    def __init__(self, comando_cli: str = "controle-ir", voz: bool = True, console: bool = True):
        self.ok = bool(shutil.which("termux-notification"))
        self.voz = voz and bool(shutil.which("termux-tts-speak"))
        self.console = console
        self.cli = comando_cli
        self.ultimo = 0.0
        self.trava = threading.Lock()

    def _rodar(self, args, sempre=False):
        if not (self.ok or sempre):
            return
        try:
            subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            if not sempre:
                self.ok = False

    def falar(self, texto: str):
        if self.voz:
            self._rodar(["termux-tts-speak", "-l", "pt", "-r", "1.2", texto], sempre=True)

    def __call__(self, ev: dict):
        tipo = ev.get("tipo")
        if tipo in ("teste", "reteste", "distincao"):
            n = ev["n"]
            if tipo == "teste":
                marcas = ", ".join(ev.get("marcas") or [])[:60]
                txt = f"Nº {n} · candidato {ev['posicao']}/{ev['total']}"
                if ev.get("funcao"):
                    txt += f" · {ev['funcao']}"
                if marcas:
                    txt += f" · {marcas}"
                if ev.get("status") == "erro":
                    txt += " · ERRO no envio"
                fala = str(n) if ev.get("status") != "erro" else f"{n}, erro"
            elif tipo == "reteste":
                txt = f"Nº {n} · reteste do nº {ev['repete']}"
                fala = f"{n}, reteste do {ev['repete']}"
            else:
                txt = f"Nº {n} · distinção {ev.get('teste')} — variante {ev.get('variante')}"
                fala = f"{n}, variante {ev.get('variante')}"
            self.falar(fala)
            if self.console:
                print(f"  ▶ {n:>3}   {txt}", flush=True)
            with self.trava:
                agora = time.monotonic()
                if tipo == "teste" and agora - self.ultimo < 0.8:
                    return
                self.ultimo = agora
            self._rodar(["termux-notification", "--id", "controle-ir-busca", "--title", f"Controle IR — nº {n}",
                         "--content", txt, "--ongoing", "--alert-once", "--priority", "high",
                         "--button1", "Reagiu — pausar", "--button1-action", f"{self.cli} pausar",
                         "--button2", "Painel", "--button2-action", f"{self.cli} painel"])
        elif tipo == "alerta":
            if self.console:
                print(f"  ⚠ {ev.get('texto')}", flush=True)
            self._rodar(["termux-notification", "--id", "controle-ir-alerta", "--title", "Controle IR",
                         "--content", str(ev.get("texto"))[:300], "--priority", "high"])
        elif tipo == "exec_aprovacao":
            ident = ev["id"]
            self.falar("pedido para executar")
            if self.console:
                print(f"  ⚑ tarefa {ident} ({ev.get('classe')}) aguarda aprovação: {ev.get('comando', '')[:120]}",
                      flush=True)
            txt = (ev.get("motivo") + " — " if ev.get("motivo") else "") + ev.get("comando", "")
            self._rodar(["termux-notification", "--id", f"controle-ir-exec-{ident}", "--title",
                         f"Claude quer executar ({ev.get('classe')})", "--content", txt[:300], "--priority", "high",
                         "--button1", "Executar", "--button1-action", f"{self.cli} exec aprovar {ident}",
                         "--button2", "Negar", "--button2-action", f"{self.cli} exec negar {ident}",
                         "--button3", "Liberar 30 min", "--button3-action",
                         f"{self.cli} exec liberar 30 --aprovar {ident}"])
        elif tipo == "capacidade_proposta":
            nome = ev["nome"]
            self.falar("nova capacidade para aprovar")
            if self.console:
                print(f"  ★ capacidade proposta: {nome} — aprove com  controle-ir capacidade aprovar {nome}",
                      flush=True)
            self._rodar(["termux-notification", "--id", f"controle-ir-cap-{nome}", "--title",
                         f"Nova capacidade: {nome}", "--content", (ev.get("descricao") or "")[:200],
                         "--priority", "high",
                         "--button1", "Aprovar", "--button1-action",
                         f"{self.cli} capacidade aprovar {nome} --sha {ev.get('sha256', '')[:16]}",
                         "--button2", "Ver código", "--button2-action", f"{self.cli} capacidade ver {nome} --abrir",
                         "--button3", "Recusar", "--button3-action", f"{self.cli} capacidade recusar {nome}"])
        elif tipo in ("pausado", "lote", "concluido"):
            txt = {"pausado": "Busca pausada. Diga ao Claude qual número funcionou.",
                   "lote": f"Lote concluído ({ev.get('testados')}/{ev.get('total')}). Nada reagiu?",
                   "concluido": "Todos os candidatos foram testados."}[tipo]
            self.falar({"pausado": "pausado", "lote": "fim do lote", "concluido": "fim dos testes"}[tipo])
            if self.console:
                print(f"  ■ {txt}", flush=True)
            self._rodar(["termux-notification", "--id", "controle-ir-busca", "--title", "Controle IR",
                         "--content", txt, "--button1", "Continuar", "--button1-action", f"{self.cli} retomar",
                         "--button2", "Painel", "--button2-action", f"{self.cli} painel"])

    def limpar(self):
        if shutil.which("termux-notification-remove"):
            self._rodar(["termux-notification-remove", "controle-ir-busca"])

    def servico_ativo(self, url: str | None, encerrar: bool = False):
        """Notificação fixa enquanto o serviço roda em segundo plano (sem console no Termux)."""
        if encerrar:
            if shutil.which("termux-notification-remove"):
                self._rodar(["termux-notification-remove", "controle-ir-servico"])
            return
        host = urlparse(url).hostname if url else None
        txt = f"Conector pronto ({host})" if host else "Servidor local ativo (sem túnel)"
        self._rodar(["termux-notification", "--id", "controle-ir-servico", "--title", "Controle IR ativo",
                     "--content", f"{txt} · em segundo plano", "--ongoing", "--alert-once", "--priority", "low",
                     "--button1", "Painel", "--button1-action", f"{self.cli} painel",
                     "--button2", "Travar", "--button2-action", f"{self.cli} exec travar",
                     "--button3", "Desligar", "--button3-action", f"{self.cli} desligar"])


CABECALHOS_TUNEL = ("X-Forwarded-For", "X-Forwarded-Host", "Forwarded", "Cf-Connecting-Ip", "X-Real-Ip")


def criar_servidor(servico: Servico, segredo: str, porta: int = 8765, host: str = "127.0.0.1", log=None,
                   politica_origens=None, token_local: str | None = None):
    log = log or (lambda *a: None)
    mcp = ServidorMCP(servico, log)
    origens = Origens(servico.pasta, politica_origens)
    reenvios = Reenvios()

    def token_ok(t: str | None) -> bool:
        return bool(t) and hmac.compare_digest(str(t).encode(), segredo.encode())

    local = token_local or segredo

    def local_ok(handler, t: str | None) -> bool:
        """Painel e /api (aprovar, pausar, travar…): só no próprio celular — token local e nada vindo do túnel."""
        if any(handler.headers.get(h) for h in CABECALHOS_TUNEL):
            return False
        return bool(t) and hmac.compare_digest(str(t).encode(), local.encode())

    def rota_local(dados):
        args = {"acao": "navegar", "pacote": dados["pacote"]}
        if dados.get("nome"):
            args.update(nome=dados["nome"], iniciar={"abrir": True})
        else:
            args["mostrar"] = True
        envelope = mcp.chamar("cap_tela", args)["structuredContent"]
        return envelope.get("resultado", envelope)

    # Um novo pedido local ou o botão Parar invalida um início que ainda aguarda o tabuleiro.
    pedido_stockfish = 0
    trava_stockfish = threading.Lock()

    def stockfish_local(dados):
        nonlocal pedido_stockfish
        acao = dados.get("acao")
        with trava_stockfish:
            if acao == "preparar":
                pedido_stockfish += 1
                return {"pedido": pedido_stockfish}
            if acao not in ("parar", "iniciar"):
                return {"erro": "Ação de xadrez inválida."}
            if acao == "parar":
                pedido_stockfish += 1
            elif dados.get("pedido") != pedido_stockfish:
                return {"mensagem": "Início do piloto cancelado."}

            def chamar(**args):
                envelope = mcp.chamar("cap_tela", dict(acao="piloto", **args))["structuredContent"]
                return envelope.get("resultado", envelope)

            estado = chamar()
            if "erro" in estado:
                return {"erro": estado["erro"]}
            if estado.get("rodando"):
                if estado.get("cfg", {}).get("modo") != "xadrez":
                    return {"mensagem": "Outro piloto está ativo."}
                if acao == "iniciar":
                    return {"mensagem": estado.get("estado") or "Stockfish já está ativo."}
                final = chamar(parar=True)
                if final.get("erro") or final.get("rodando"):
                    return {"erro": final.get("erro") or "O piloto ainda está encerrando."}
                return {"mensagem": "Piloto de xadrez desligado."}
            if acao == "parar":
                return {"mensagem": "Piloto de xadrez desligado."}
            prefs = ler_preferencias(servico.pasta)
            resposta = chamar(iniciar={"modo":"xadrez", "app":"com.chess", "cerebros":["memoria"], "tabuleiro_local":True,
                                       "nivel":prefs.nivel, "ms_lance":prefs.ms_lance or 200,
                                       "tempo_fixo":prefs.ms_lance is not None, "threads":2, "hash_mb":64,
                                       "minha_vez":dados.get("minha_vez") is True})
            if "atividade" in resposta and resposta.get("erro"):
                return {"aguardar_tabuleiro": True}
            if resposta.get("rodando"):
                return {"mensagem": "Stockfish ativo. Abra ou retome o tabuleiro no Chess.com."}
            return {"erro": resposta.get("erro") or resposta.get("estado") or "Falha ao iniciar o piloto."}

    def sincronizar_local(_):
        if servico.sinc:
            servico.sinc.acordar()
        if servico.canal:
            servico.canal.acordar()
        return {"solicitado": bool(servico.sinc)}

    acoes = {
        "sincronizar": sincronizar_local,
        "rota": rota_local,
        "stockfish": stockfish_local,
        "pausar": lambda d: servico.pausar(origem=d.get("origem", "painel")),
        "retomar": lambda d: servico.retomar(d.get("intervalo"), d.get("a_partir_de")),
        "retestar": lambda d: servico.retestar([int(d["numero"])], d.get("intervalo")),
        "confirmar": lambda d: servico.confirmar(int(d["numero"]), bool(d.get("funcionou", True))),
        "intervalo": lambda d: servico.desc.ajustar_intervalo(float(d["intervalo"])),
        "tecla": lambda d: servico.controlar(d["aparelho"], teclas=[d["tecla"]]),
        "importar": lambda d: servico.importar(d["conteudo"], d.get("nome"), d.get("categoria"), d.get("marca")),
        "exec_decidir": lambda d: servico.exec.decidir(str(d["id"]), bool(d.get("aprovar"))),
        "exec_parar_todas": lambda d: {"paradas": servico.exec.parar_todas()},
    }

    class Manipulador(BaseHTTPRequestHandler):
        server_version = "controle-ir"
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt, *args):  # silencioso: não registra URLs com segredo
            return

        def _json(self, status: int, obj=None, extra: dict | None = None):
            corpo = b"" if obj is None else json.dumps(obj, ensure_ascii=False, default=str).encode()
            self.send_response(status)
            if obj is not None:
                self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.send_header("Cache-Control", "no-store")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            if corpo:
                self.wfile.write(corpo)

        def _origem_ok(self) -> bool:
            o = self.headers.get("Origin")
            if not o or o == "null":
                return True
            host = urlparse(o).hostname or ""
            if host in ("127.0.0.1", "localhost"):
                return True
            return any(host == d or host.endswith("." + d) for d in ORIGENS_OK)

        def _corpo(self):
            n = int(self.headers.get("Content-Length") or 0)
            if n > LIMITE_CORPO:
                raise ValueError("corpo grande demais")
            dados = self.rfile.read(n) if n else b""
            self._bruto = dados
            return json.loads(dados.decode() or "null") if dados else None

        def _rota(self):
            u = urlparse(self.path)
            partes = [p for p in u.path.split("/") if p]
            q = parse_qs(u.query)
            return u, partes, q

        def _token_req(self, q) -> str | None:
            auth = self.headers.get("Authorization", "")
            if auth.lower().startswith("bearer "):
                return auth[7:].strip()
            return (q.get("t") or [None])[0] or self.headers.get("X-Token")

        def do_GET(self):
            u, partes, q = self._rota()
            if not self._origem_ok():
                return self._json(403, {"erro": "origem não permitida"})
            if u.path in ("/", "/saude"):
                return self._json(200, {"servico": "controle-ir", "ok": True})
            if partes and partes[0] == "mcp":
                return self._json(405, {"erro": "use POST"}, {"Allow": "POST"})
            if partes == ["painel"]:
                if not local_ok(self, self._token_req(q)):
                    return self._json(401, {"erro": "segredo inválido"})
                html = PAINEL.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(html)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("Referrer-Policy", "no-referrer")
                self.end_headers()
                self.wfile.write(html)
                return
            if partes == ["api", "estado"]:
                if not local_ok(self, self._token_req(q)):
                    return self._json(401, {"erro": "segredo inválido"})
                return self._json(200, servico.estado_painel())
            return self._json(404, {"erro": "não encontrado"})

        def do_DELETE(self):
            return self._json(405, {"erro": "sem sessões para encerrar"}, {"Allow": "POST"})

        def do_OPTIONS(self):
            return self._json(204, None, {"Allow": "GET, POST"})

        def do_POST(self):
            u, partes, q = self._rota()
            if not self._origem_ok():
                return self._json(403, {"erro": "origem não permitida"})
            try:
                corpo = self._corpo()
            except (ValueError, json.JSONDecodeError):
                return self._json(400, {"jsonrpc": "2.0", "id": None,
                                        "error": {"code": -32700, "message": "JSON inválido"}})
            if partes and partes[0] == "mcp":
                t = partes[1] if len(partes) > 1 else self._token_req(q)
                if not token_ok(t):
                    time.sleep(0.5)
                    return self._json(401, {"erro": "segredo inválido"},
                                      {"WWW-Authenticate": 'Bearer realm="controle-ir"'})
                ass = self.headers.get("X-Painel-Assinatura")
                if ass is not None:  # repassada pela Central de Controle (OAuth na borda): só vale assinada por ela
                    if not painel_mod.verificar_requisicao(servico.pasta, ass, getattr(self, "_bruto", b"")):
                        servico.exec.auditar({"evento": "assinatura_do_painel_recusada"})
                        return self._json(401, {"erro": "assinatura do painel inválida ou repetida"})
                    # Uma chamada pode ultrapassar o aviso de Armar. Espere o estado assinado antes de decidir.
                    # Nunca espere para frear ou consultar, nem tente executar duas vezes.
                    seq = self.headers.get("X-Painel-Seq", "")
                    if (servico.sinc and seq.isascii() and seq.isdigit() and len(seq) <= 16
                            and isinstance(corpo, dict) and corpo.get("method") == "tools/call"
                            and isinstance(corpo.get("params"), dict)
                            and corpo["params"].get("name") not in ("travar", "consultar", "politica")
                            and not servico.sinc.aguardar_estado(int(seq))):
                        resultado = mcp._resultado({"erro": "Sincronizando com a Central. Nada foi executado. "
                                                            "Aguarde a confirmação no painel.", "pendente": True}, True)
                        return self._json(200, {"jsonrpc": "2.0", "id": corpo.get("id"), "result": resultado})
                else:
                    if servico.exec.politica.efetiva().get("so_pelo_painel"):
                        servico.exec.auditar({"evento": "chamada_direta_recusada"})
                        return self._json(403, {"erro": "este celular só aceita o Claude pela Central de Controle"})
                    if not origens.verificar(self.headers.get("X-Forwarded-For")):
                        return self._json(403, {"erro": "origem não permitida"})
                servico.ultima_requisicao_claude = time.time()
                chave = Reenvios.chave(getattr(self, "_bruto", b""), corpo)
                status, resp, repetida = reenvios.executar(chave, lambda: mcp.tratar(corpo))
                if repetida:
                    servico.exec.auditar({"evento": "reenvio_ignorado", "nota": "mesma chamada repetida pela rede: "
                                                                             "devolvida a resposta da primeira"})
                return self._json(status, resp, {"X-Reenvio": "1"} if repetida else None)
            if len(partes) == 2 and partes[0] == "api" and partes[1] in acoes:
                if not local_ok(self, self._token_req(q)):
                    return self._json(401, {"erro": "segredo inválido"})
                try:
                    return self._json(200, acoes[partes[1]](corpo or {}))
                except ErroUso as e:
                    return self._json(400, {"erro": str(e)})
                except (KeyError, TypeError, ValueError) as e:
                    return self._json(400, {"erro": f"parâmetros inválidos: {e}"})
            return self._json(404, {"erro": "não encontrado"})

    srv = ThreadingHTTPServer((host, porta), Manipulador)
    srv.daemon_threads = True
    return srv

