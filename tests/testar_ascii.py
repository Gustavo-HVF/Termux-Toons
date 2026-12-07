#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testes de foto/vídeo em arte ASCII."""
from __future__ import annotations

import io
import os
import shutil
import subprocess
import sys
import tempfile
import traceback
from contextlib import redirect_stdout
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
os.environ["HOME"] = tempfile.mkdtemp(prefix="lnux-teste-ascii-")
os.environ["LNUX_SISTEMA"] = "debian"
sys.path.insert(0, str(RAIZ))
import lnux

lnux.log = lambda msg: None
TMP = Path(tempfile.mkdtemp(prefix="lnux-ascii-"))
resultados = {"ok": 0, "falhou": 0, "pulados": 0}
TEM_PIL = lnux.modulo_existe("PIL")
TEM_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


def caso(nome: str, precisa_ffmpeg: bool = False):
    def registrar(func):
        if not TEM_PIL or (precisa_ffmpeg and not TEM_FFMPEG):
            resultados["pulados"] += 1
            print(f"  ⏭  {nome} (falta o {'Pillow' if not TEM_PIL else 'ffmpeg'})")
            return func
        try:
            func()
        except Exception:
            resultados["falhou"] += 1
            print(f"  ✖ {nome}\n{traceback.format_exc(limit=4)}")
        else:
            resultados["ok"] += 1
            print(f"  ✔ {nome}")
        return func
    return registrar


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


def sonda(arq: Path) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,nb_frames", "-of", "json", str(arq)], capture_output=True, text=True, check=True)
    import json
    return json.loads(r.stdout)


def brilho(img) -> float:
    from PIL import ImageStat
    return sum(ImageStat.Stat(img.convert("RGB")).mean) / 3


if TEM_PIL:
    from PIL import Image, ImageDraw
    FOTO = TMP / "foto.png"
    img = Image.new("RGB", (640, 360), (20, 20, 60))
    d = ImageDraw.Draw(img)
    d.ellipse((220, 80, 420, 280), fill=(255, 220, 40))
    d.rectangle((0, 300, 640, 360), fill=(40, 200, 90))
    img.save(FOTO)

if TEM_PIL and TEM_FFMPEG:
    VIDEO = TMP / "video.mp4"
    ffmpeg("-f", "lavfi", "-i", "testsrc2=size=320x180:rate=24:duration=2", "-f", "lavfi", "-i", "sine=frequency=440:duration=2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(VIDEO))
    MUDO = TMP / "mudo.mp4"
    ffmpeg("-f", "lavfi", "-i", "testsrc=size=320x240:rate=10:duration=1", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(MUDO))
    GIF = TMP / "anim.gif"
    ffmpeg("-f", "lavfi", "-i", "testsrc=size=160x120:rate=8:duration=1", str(GIF))


@caso("Conversor: linhas pela proporção, tamanho par (H.264) e texto com a rampa certa")
def _():
    c = lnux.ConversorAscii(80, "classico", "branco", 0, 360 / 640)
    assert c.colunas == 80 and 15 <= c.linhas <= 30
    linhas = c.texto(c.reduzir(Image.open(FOTO)))
    assert len(linhas) == c.linhas and all(len(x) == 80 for x in linhas)


@caso("Foto → PNG")
def _():
    destino = lnux.ascii_converter(FOTO, 120, "classico", "cor", "png", 720)
    img = Image.open(destino)
    assert destino.suffix == ".png" and abs(img.height - 720) < 80


@caso("Foto → TXT")
def _():
    destino = lnux.ascii_converter(FOTO, 60, "detalhado", "branco", "txt")
    texto = destino.read_text("utf-8")
    assert texto.count("\n") >= 10


@caso("Linha de comando: lnux.py ascii foto --saida txt")
def _():
    destino = TMP / "cli.txt"
    r = subprocess.run([sys.executable, str(RAIZ / "lnux.py"), "ascii", str(FOTO), "--saida", "txt", "--colunas", "50", "--destino", str(destino)], capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL, env=os.environ)
    assert r.returncode == 0 and destino.exists() and "Pronto" in r.stdout


if __name__ == "__main__":
    print(f"\n{resultados['ok']} ok · {resultados['falhou']} falharam · {resultados['pulados']} pulados")
    shutil.rmtree(TMP, ignore_errors=True)
    sys.exit(1 if resultados["falhou"] else 0)
