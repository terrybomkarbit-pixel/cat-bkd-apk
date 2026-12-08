"""Pembersih teks soal: membuang metadata generator yang bocor ke tampilan.

Yang dibuang (bukan bagian isi soal):
  1. Awalan penanda set/batch, mis. "[Set #492] " atau "[Batch500 #467] ".
  2. Nomor ID pada kata "modul", mis. "evaluasi modul #607" -> "evaluasi modul".
     (Nomor itu selalu sama dengan nomor penanda set pada soal yang sama,
     jadi ia hanya salinan ID, bukan isi soal.)
  3. Kata ganda di akhir soal sinonim/antonim, mis.
     "... dengan INOVASI adalah... INOVASI?" -> "... dengan INOVASI adalah..."

Fungsi bersifat idempoten: memanggilnya berulang tidak mengubah hasil.
"""
import re

_TAG = re.compile(r"^\s*\[[^\]\n]*#\d+\]\s*")
_MODUL = re.compile(r"(\bmodul)\s+#\d+", re.IGNORECASE)
_DUP_TAIL = re.compile(r"\b(\w+)(\s+adalah\.\.\.)\s+\1\?\s*$")


def clean(text):
    if not isinstance(text, str) or not text:
        return text
    out = _TAG.sub("", text)
    out = _MODUL.sub(r"\1", out)
    out = _DUP_TAIL.sub(r"\1\2", out)
    return out.strip()
