"""Segundo olhar/ouvido opcional: o Gemini recebe o vídeo inteiro (imagem + som) e descreve tom, emoção, sons e o que
acontece, com tempos. Só roda com chave (GEMINI_API_KEY ou ~/.controle-ir/gemini.key) E pedido explícito
(`segundo_olhar=true`): a mídia sai do aparelho. HTTPS puro, sem SDK (funciona no Termux)."""
from __future__ import annotations

import json
import os
import time
import urllib.request

from transcrever import chave

API = "https://generativelanguage.googleapis.com"
PERGUNTA = (
    "Você é os ouvidos e olhos de outro assistente que só lê texto e imagens. Assista ao vídeo inteiro e responda em "
    "português do Brasil, com marcações de tempo [mm:ss]:\n"
    "1. TOM E EMOÇÃO DA VOZ por trecho: entonação, ênfase, ironia/sarcasmo, hesitação, riso, irritação, empolgação; "
    "diga quando a voz contradiz o texto.\n"
    "2. QUEM FALA: quantas vozes, como se distinguem (Falante A/B), mudanças de falante.\n"
    "3. SONS QUE NÃO SÃO FALA: música (clima, ritmo), efeitos, risadas, aplausos, ambiente.\n"
    "4. O QUE SE VÊ: pessoas, gestos e expressões, ações, cortes, texto na tela, produtos, lugares.\n"
    "5. INTENÇÃO: o que o vídeo quer provocar e como (gancho, chamada para ação).\n"
    "Seja factual; marque como 'incerto' o que não der para afirmar.")


def _pedir(url, corpo=None, cabecalhos=None, metodo="POST", timeout=300):
    req = urllib.request.Request(url, data=corpo, method=metodo, headers=cabecalhos or {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(), dict(r.headers)


def disponivel():
    return bool(chave("gemini", "GEMINI_API_KEY") or chave("google", "GOOGLE_API_KEY"))


def aceita_url(url):
    """O Gemini assiste direto links públicos do YouTube (sem baixar)."""
    import re
    return bool(re.match(r"https?://(www\.|m\.)?(youtube\.com/(watch|shorts|live)|youtu\.be/)", url or ""))


def _gerar(k, modelo, partes):
    corpo = {"contents": [{"parts": partes}]}
    r, _ = _pedir(f"{API}/v1beta/models/{modelo}:generateContent", json.dumps(corpo).encode(),
                  {"x-goog-api-key": k, "Content-Type": "application/json"}, timeout=900)
    d = json.loads(r)
    texto = "".join(p.get("text", "") for c in d.get("candidates", [])[:1]
                    for p in c.get("content", {}).get("parts", []))
    return {"modelo": modelo, "texto": texto.strip(), "uso": d.get("usageMetadata")}


def analisar_url(url, pergunta=PERGUNTA, modelo=None):
    """Vídeo público do YouTube assistido pelo próprio Gemini a partir do link: nada é baixado."""
    k = chave("gemini", "GEMINI_API_KEY") or chave("google", "GOOGLE_API_KEY")
    if not k:
        return {"erro": "sem chave do Gemini"}
    modelo = modelo or os.environ.get("MIDIA_GEMINI_MODELO", "gemini-flash-latest")
    return _gerar(k, modelo, [{"file_data": {"file_uri": url}}, {"text": pergunta}])


def analisar(caminho, mime="video/mp4", pergunta=PERGUNTA, modelo=None):
    k = chave("gemini", "GEMINI_API_KEY") or chave("google", "GOOGLE_API_KEY")
    if not k:
        return {"erro": "sem chave do Gemini (~/.controle-ir/gemini.key ou GEMINI_API_KEY)"}
    modelo = modelo or os.environ.get("MIDIA_GEMINI_MODELO", "gemini-flash-latest")
    tam = os.path.getsize(caminho)
    _, h = _pedir(f"{API}/upload/v1beta/files", json.dumps({"file": {"display_name": "midia"}}).encode(),
                  {"x-goog-api-key": k, "X-Goog-Upload-Protocol": "resumable", "X-Goog-Upload-Command": "start",
                   "X-Goog-Upload-Header-Content-Length": str(tam), "X-Goog-Upload-Header-Content-Type": mime,
                   "Content-Type": "application/json"})
    url = {a.lower(): b for a, b in h.items()}.get("x-goog-upload-url")
    if not url:
        return {"erro": "o Gemini não devolveu a URL de envio"}
    with open(caminho, "rb") as f:
        corpo, _ = _pedir(url, f.read(), {"Content-Length": str(tam), "X-Goog-Upload-Offset": "0",
                                         "X-Goog-Upload-Command": "upload, finalize"}, timeout=900)
    arq = json.loads(corpo)["file"]
    for _ in range(120):  # o vídeo precisa ficar ACTIVE antes da pergunta
        if arq.get("state") == "ACTIVE":
            break
        if arq.get("state") == "FAILED":
            return {"erro": "o Gemini não conseguiu processar o vídeo"}
        time.sleep(3)
        arq = json.loads(_pedir(f"{API}/v1beta/{arq['name']}", None, {"x-goog-api-key": k}, "GET")[0])
    try:
        return _gerar(k, modelo, [{"file_data": {"mime_type": mime, "file_uri": arq["uri"]}}, {"text": pergunta}])
    finally:
        try:
            _pedir(f"{API}/v1beta/{arq['name']}", None, {"x-goog-api-key": k}, "DELETE", timeout=30)
        except Exception:  # noqa: BLE001 — o Gemini apaga sozinho em 48 h
            pass
