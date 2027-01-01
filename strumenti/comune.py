"""Funzioni condivise: nomi/hash dei file e archivio bbs.mself."""
import hashlib
import os
import re
import struct

PIEDE = b"SDATA 4.0.0.W\0\0\0"
ALLINEAMENTO = 4096


def hash_nome(nome):
    """Il gioco identifica i file con i primi 8 byte dell'MD5 del loro percorso."""
    return hashlib.md5(nome.encode()).digest()[:8].hex().upper()


class Mself:
    """Lettura di un archivio MSF (bbs.mself). Non decripta nulla."""

    def __init__(self, percorso):
        self.percorso = percorso
        self.f = open(percorso, "rb")
        testa = self.f.read(0x40)
        if testa[:4] != b"MSF\0":
            raise SystemExit(f"{percorso}: non e' un archivio MSF")
        self.numero, self.passo = struct.unpack(">II", testa[16:24])
        if self.passo != 64:
            raise SystemExit(f"{percorso}: formato della tabella non previsto")
        self.testa = testa
        self.tabella = self.f.read(self.numero * self.passo)
        self.voci = []
        for i in range(self.numero):
            r = self.tabella[64 * i:64 * i + 64]
            nome = r[:32].split(b"\0")[0].decode("latin1")
            inizio, dim = struct.unpack(">QQ", r[32:48])
            self.voci.append((nome, inizio, dim))
        self.per_hash = {n[:16].upper(): i for i, (n, _, _) in enumerate(self.voci)}

    def leggi(self, i):
        _, inizio, dim = self.voci[i]
        self.f.seek(inizio)
        dati = self.f.read(dim)
        if len(dati) != dim:
            raise SystemExit(f"{self.percorso}: voce {i} troncata")
        return dati

    def leggi_nome(self, nome):
        i = self.per_hash.get(hash_nome(nome))
        return None if i is None else self.leggi(i)

    def chiudi(self):
        self.f.close()


def controlla_sdat(dati, etichetta):
    """Un SDAT intero inizia con NPD e finisce con il suo piede: se manca, e' tagliato."""
    if dati[:4] != b"NPD\0":
        raise SystemExit(f"{etichetta}: non e' un file SDAT")
    if dati[-16:] != PIEDE:
        raise SystemExit(f"{etichetta}: SDAT tagliato o in un formato non previsto")


def lunghezza_originale(sdat):
    """Dimensione del contenuto, scritta in chiaro nell'intestazione SDAT."""
    return struct.unpack(">Q", sdat[0x88:0x90])[0]


def elenca_exa(cartella, lingua):
    """{'cd/cd_101.exa': percorso} per event/<lingua>/"""
    base = os.path.join(cartella, "event", lingua)
    trovati = {}
    for d, _, files in os.walk(base):
        for f in files:
            if f.lower().endswith(".exa"):
                p = os.path.join(d, f)
                trovati[os.path.relpath(p, base).replace(os.sep, "/").lower()] = p
    return trovati


RE_VOCE = re.compile(rb"([\w\-]{4,17})\0+sound/voice/(?:en|jp)/([\w/]*)")
RE_ANIM = re.compile(rb"([\w\-]{5,15})\0+(?:_FM/)?(chara/[\w/]+/)\0")


def risorse_citate(exa):
    """Voci e animazioni nominate dentro una scena: (insieme voci, insieme animazioni).

    Il nome puo' avere davanti un paio di byte di dati che sembrano lettere:
    per questo si provano anche le versioni senza i primi caratteri.
    """
    voci, anim = set(), set()
    for m in RE_VOCE.finditer(exa):
        n, d = m[1].decode(), m[2].decode()
        d = d if not d or d.endswith("/") else d + "/"
        voci.update(d + n[k:] for k in range(3))
    for m in RE_ANIM.finditer(exa):
        n, d = m[1].decode(), m[2].decode()
        anim.update(d + n[k:] for k in range(3))
    return voci, anim
