"""Vários vídeos de uma vez: links soltos, busca (ytsearch10:tema), playlist, canal ou perfil viram uma lista e
cada item é analisado num processo próprio, N ao mesmo tempo. No fim sai um índice (lote.md) com o dossiê de
cada um, para o Claude (ou um agente por vídeo) ler.

    python principal.py lote "ytsearch10:agentes de ia" URL2 arquivo.mp4 --paralelo 4 --saida pasta
    python principal.py lote --lista links.txt --max 20

Opções desconhecidas passam direto para cada análise (ex.: --perfil fala, --sem-ocr, --max-quadros 30).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

AQUI = os.path.dirname(os.path.abspath(__file__))
LISTAS = re.compile(r"^(ytsearch(date)?\d*:)|youtube\.com/(playlist\?|@|channel/|c/|user/)|"
                    r"tiktok\.com/@[^/]+/?$|instagram\.com/[^/]+/?$|vimeo\.com/(channels|showcase|album)/")


def e_lista(fonte):
    return bool(LISTAS.search(fonte or ""))


def _ytdlp():
    import principal
    return principal._ytdlp()


def expandir(fontes, maximo=20, rodar=subprocess.run):
    """Uma lista de itens (links ou arquivos), na ordem, sem repetir. Busca/playlist/canal viram os vídeos."""
    itens = []
    for f in fontes:
        f = f.strip()
        if not f or f.startswith("#"):
            continue
        if e_lista(f):
            cmd = _ytdlp()
            if not cmd:
                raise RuntimeError("yt-dlp ausente: pip install -U \"yt-dlp[default]\"")
            if re.match(r"ytsearch(date)?:", f):  # sem número = 1 só; numa pesquisa, pega o máximo pedido
                f = f.replace(":", f"{maximo}:", 1)
            import shutil
            js = ["--js-runtimes", "node"] if shutil.which("node") else []
            r = rodar(cmd + ["--flat-playlist", "-J", "--playlist-end", str(maximo), *js, f],
                      capture_output=True, text=True, timeout=180)
            try:
                dados = json.loads(r.stdout or "{}")
            except ValueError:
                dados = {}
            for e in dados.get("entries") or []:
                u = e.get("webpage_url") or e.get("url")
                if u and not u.startswith("http") and e.get("ie_key") == "Youtube":
                    u = f"https://www.youtube.com/watch?v={u}"
                if u:
                    itens.append(u)
        else:
            itens.append(f)
    vistos, unicos = set(), []
    for i in itens:
        if i not in vistos:
            vistos.add(i)
            unicos.append(i)
    return unicos[:maximo] if len(unicos) > maximo else unicos


def paralelo_padrao():
    import transcrever
    try:
        gpu = transcrever.tem_cuda()
    except Exception:  # noqa: BLE001
        gpu = False
    return 4 if gpu else max(1, min(4, (os.cpu_count() or 2) // 2))


def _um(n, item, pasta, extra, log):
    sub = os.path.join(pasta, f"{n:02d}")
    t0 = time.time()
    cmd = [sys.executable, os.path.join(AQUI, "principal.py"), item, "--saida", sub, *extra]
    env = dict(os.environ, PYTHONIOENCODING="utf-8", **_divisao)
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=3600, env=env, encoding="utf-8",
                           errors="replace")
        ok = r.returncode == 0
        erro = (r.stderr or "").strip().splitlines()[-1:] if r.returncode else []
        if r.returncode:
            os.makedirs(sub, exist_ok=True)  # principal.py pode falhar antes de criar a pasta (L1)
            with open(os.path.join(sub, "erro.txt"), "w", encoding="utf-8") as f:  # traceback inteiro
                f.write(r.stderr or "")
    except subprocess.TimeoutExpired:
        ok, erro = False, ["passou de 1 h"]
    d = {}
    try:
        with open(os.path.join(sub, "dossie.json"), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        pass
    res = {"n": n, "fonte": item, "pasta": sub, "ok": ok and bool(d), "segundos": round(time.time() - t0, 1),
           "titulo": (d.get("fonte") or {}).get("title"), "duracao_s": (d.get("midia") or {}).get("duracao_s"),
           "modo": d.get("modo"), "falas": len(d.get("fala") or []), "quadros": len(d.get("quadros") or []),
           "erro": erro[0][:300] if erro else None}
    log(f"[{n:02d}] {'ok' if res['ok'] else 'FALHOU'} em {res['segundos']} s · {res['titulo'] or item}"
        + (f" · {res['erro']}" if res["erro"] else ""))
    return res


_divisao = {}
# opções do principal.py que levam valor; as de liga/desliga passam direto pelo parse_known_args
COM_VALOR = ("--modelo", "--motor", "--idioma", "--perfil", "--max-quadros", "--segundos")


def rodar_lote(itens, pasta, paralelo=None, extra=(), log=print):
    os.makedirs(pasta, exist_ok=True)
    paralelo = max(1, int(paralelo or paralelo_padrao()))
    _divisao["MIDIA_TRABALHADORES"] = str(max(2, (os.cpu_count() or 4) // paralelo))
    t0 = time.time()
    log(f"{len(itens)} itens, {paralelo} ao mesmo tempo → {pasta}")
    with ThreadPoolExecutor(max_workers=paralelo) as ex:
        res = list(ex.map(lambda a: _um(a[0], a[1], pasta, list(extra), log), enumerate(itens, 1)))
    total = round(time.time() - t0, 1)
    with open(os.path.join(pasta, "lote.json"), "w", encoding="utf-8") as f:
        json.dump({"itens": res, "segundos": total, "paralelo": paralelo}, f, ensure_ascii=False, indent=1)
    with open(os.path.join(pasta, "lote.md"), "w", encoding="utf-8") as f:
        f.write(indice_md(res, total, paralelo))
    return res, total


def _hms(s):
    if not s:
        return "?"
    s = int(s)
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def indice_md(res, total, paralelo):
    soma = sum(r["duracao_s"] or 0 for r in res if r["ok"])
    L = [f"# Lote de mídia — {sum(r['ok'] for r in res)}/{len(res)} prontos",
         "", f"{_hms(soma)} de mídia em {total} s ({paralelo} ao mesmo tempo).", "",
         "Leia cada `dossie.md` e abra os mosaicos de cada pasta (ou um agente por item, em paralelo).", "",
         "| # | Título | Duração | Modo | Falas | Quadros | Dossiê |", "|---|---|---|---|---|---|---|"]
    for r in res:
        if r["ok"]:
            L.append(f"| {r['n']} | {(r['titulo'] or r['fonte'])[:70]} | {_hms(r['duracao_s'])} | "
                     f"{r['modo'] or 'completo'} | {r['falas']} | {r['quadros']} | `{r['pasta']}/dossie.md` |")
    falhas = [r for r in res if not r["ok"]]
    if falhas:
        L += ["", "## Falharam", ""] + [f"- {r['fonte']}: {r['erro'] or 'sem dossiê'}" for r in falhas]
    return "\n".join(L) + "\n"


def main(argv):
    import argparse
    p = argparse.ArgumentParser(description="Analisa vários vídeos ao mesmo tempo (links, busca, playlist, canal).")
    p.add_argument("fontes", nargs="*")
    p.add_argument("--lista", help="arquivo com um link por linha")
    p.add_argument("--max", type=int, default=20, help="no máximo N itens (padrão 20)")
    p.add_argument("--paralelo", type=int, help="quantos ao mesmo tempo (padrão: 4 com GPU, metade das CPUs sem)")
    p.add_argument("--saida", help="pasta do lote")
    for opt in COM_VALOR:  # declaradas aqui para o valor não virar um "link" do lote (L1)
        p.add_argument(opt, dest="repassar_" + opt[2:].replace("-", "_"))
    o, extra = p.parse_known_args(argv)
    for opt in COM_VALOR:
        v = getattr(o, "repassar_" + opt[2:].replace("-", "_"))
        if v is not None:
            extra += [opt, v]
    fontes = list(o.fontes)
    if o.lista:
        with open(o.lista, encoding="utf-8") as f:
            fontes += f.read().splitlines()
    itens = expandir(fontes, o.max)
    if not itens:
        print("nada para assistir", file=sys.stderr)
        return 1
    import principal
    pasta = os.path.abspath(o.saida) if o.saida else os.path.join(principal.PASTA,
                                                                    "lote-" + time.strftime("%Y%m%d-%H%M%S"))
    res, total = rodar_lote(itens, pasta, o.paralelo, extra, log=lambda m: print(m, file=sys.stderr, flush=True))
    print(os.path.join(pasta, "lote.md"))
    return 0 if any(r["ok"] for r in res) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
