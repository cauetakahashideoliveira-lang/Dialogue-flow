"""Funções comuns dos scripts da abertura cinematográfica (só numpy; OpenCV/Pillow quando houver).

Tudo trabalha com imagens float32 em 0..1 (RGB) ou RGBA pré-multiplicado, com a altura primeiro (H, W, C).
"""
from __future__ import annotations

import json
import sys

import numpy as np

try:  # opcional: acelera desfoque e leitura/gravação
    import cv2  # type: ignore
except Exception:  # pragma: no cover - depende da máquina
    cv2 = None

try:
    from PIL import Image  # type: ignore
except Exception:  # pragma: no cover
    Image = None


def smoothstep(a, b, x):
    t = np.clip((np.asarray(x, np.float32) - a) / max(b - a, 1e-9), 0, 1)
    return t * t * (3 - 2 * t)


def srgb_para_linear(x):
    x = np.asarray(x, np.float32)
    return np.where(x <= 0.04045, x / 12.92, np.power((np.maximum(x, 0) + 0.055) / 1.055, 2.4)).astype(np.float32)


def linear_para_srgb(x):
    x = np.asarray(x, np.float32)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(np.maximum(x, 0), 1 / 2.4) - 0.055).astype(np.float32)


def ev(rgb, passos):
    """Exposição em passos (EV) feita em luz linear: -0,5 EV escurece sem lavar a cor."""
    if abs(passos) < 1e-6:
        return np.asarray(rgb, np.float32)
    return linear_para_srgb(srgb_para_linear(np.clip(rgb, 0, 1)) * 2.0 ** passos)


def _nucleo(sigma):
    r = max(1, int(np.ceil(3 * sigma)))
    x = np.arange(-r, r + 1, dtype=np.float32)
    k = np.exp(-(x * x) / (2 * sigma * sigma))
    return k / k.sum(), r


def desfoque(img, sigma):
    """Desfoque gaussiano. Usa o OpenCV se houver; senão, convolução separável em numpy (bordas refletidas)."""
    img = np.asarray(img, np.float32)
    if sigma <= 0:
        return img.copy()
    if cv2 is not None:
        return cv2.GaussianBlur(img, (0, 0), float(sigma), borderType=cv2.BORDER_REFLECT)
    k, r = _nucleo(sigma)
    out = img
    for eixo in (0, 1):
        pad = [(0, 0)] * out.ndim
        pad[eixo] = (r, r)
        p = np.pad(out, pad, mode="reflect" if out.shape[eixo] > r else "edge")
        acc = np.zeros_like(out)
        n = out.shape[eixo]
        for i, w in enumerate(k):
            acc += w * np.take(p, np.arange(i, i + n), axis=eixo)
        out = acc
    return out


def dilatar(mascara, raio):
    """Dilatação binária quadrada (numpy puro)."""
    m = np.asarray(mascara, bool)
    if raio <= 0:
        return m.copy()
    out = m.copy()
    for eixo in (0, 1):
        base = out
        p = np.pad(base, [(raio, raio) if e == eixo else (0, 0) for e in range(2)])
        acc = np.zeros_like(base)
        n = base.shape[eixo]
        for i in range(2 * raio + 1):
            acc |= np.take(p, np.arange(i, i + n), axis=eixo)
        out = acc
    return out


def redimensionar(img, largura, altura):
    img = np.asarray(img)
    if cv2 is not None:
        inter = cv2.INTER_AREA if largura < img.shape[1] else cv2.INTER_CUBIC
        return cv2.resize(img, (int(largura), int(altura)), interpolation=inter)
    ys = np.clip(((np.arange(altura) + 0.5) * img.shape[0] / altura).astype(int), 0, img.shape[0] - 1)
    xs = np.clip(((np.arange(largura) + 0.5) * img.shape[1] / largura).astype(int), 0, img.shape[1] - 1)
    return img[ys][:, xs]


def ler_imagem(arq):
    """Lê RGB(A) em float 0..1, respeitando a orientação EXIF quando o Pillow existe."""
    if Image is not None:
        from PIL import ImageOps  # type: ignore
        im = ImageOps.exif_transpose(Image.open(arq))
        if im.mode.startswith("I"):  # PNG de 16 bits (profundidade)
            a = np.asarray(im, np.float32)
            return a / (65535.0 if a.max() > 255 else 255.0)
        im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB")
        return np.asarray(im, np.float32) / 255.0
    if cv2 is not None:
        im = cv2.imread(arq, cv2.IMREAD_UNCHANGED)
        if im is None:
            raise FileNotFoundError(arq)
        im = cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA if im.shape[2] == 4 else cv2.COLOR_BGR2RGB)
        return im.astype(np.float32) / 255.0
    raise RuntimeError("precisa do Pillow ou do OpenCV para ler imagens")


def gravar_imagem(arq, img, qualidade=92):
    a = np.asarray(img)
    if a.dtype != np.uint8:
        a = (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    if Image is not None:
        im = Image.fromarray(a)
        if arq.lower().endswith((".jpg", ".jpeg")):
            im.convert("RGB").save(arq, quality=qualidade)
        else:
            im.save(arq)
        return arq
    if cv2 is not None:
        conv = cv2.COLOR_RGBA2BGRA if a.ndim == 3 and a.shape[2] == 4 else cv2.COLOR_RGB2BGR
        cv2.imwrite(arq, cv2.cvtColor(a, conv), [cv2.IMWRITE_JPEG_QUALITY, qualidade])
        return arq
    raise RuntimeError("precisa do Pillow ou do OpenCV para gravar imagens")


def responder(dados, codigo=0):
    """Saída padrão dos scripts: um JSON no stdout (como as capacidades do repositório)."""
    print(json.dumps(dados, ensure_ascii=False, indent=1))
    sys.exit(codigo)
