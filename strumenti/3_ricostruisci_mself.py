#!/usr/bin/env python3
"""Ricostruisce bbs.mself con i file sostituiti e aggiorna index.dat.

E' la correzione che serviva: sostituendo i file dentro bbs.mself senza rifare
la tabella, quelli piu' lunghi vengono tagliati, e basta un file fuori posto per
far scorrere tutti i successivi (voci e labiali scambiati fra una scena e
l'altra). Qui ogni file e' abbinato per nome, la tabella viene riscritta da
capo, e in index.dat finisce la dimensione vera di ogni file cambiato.

I file nuovi sono SDAT chiamati con il loro hash, per esempio 33FA7A36FF6B6DAA.sdat
"""
import argparse
import os
import shutil
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comune import ALLINEAMENTO, PIEDE, Mself, controlla_sdat, hash_nome, lunghezza_originale


def da_sostituire(cartelle):
    nuovi = {}
    for c in cartelle:
        for d, _, files in os.walk(c):
            for f in sorted(files):
                if not f.lower().endswith(".sdat"):
                    continue
                h = f[:-5].upper()
                if len(h) != 16 or any(k not in "0123456789ABCDEF" for k in h):
                    # nome vero: si calcola l'hash dal percorso
                    h = hash_nome(os.path.relpath(os.path.join(d, f), c).replace(os.sep, "/")[:-5])
                if h in nuovi:
                    raise SystemExit(f"{h} compare due volte: {nuovi[h]} e {os.path.join(d, f)}")
                nuovi[h] = os.path.join(d, f)
    return nuovi


def ricostruisci(sorgente, indice, uscita, cartelle):
    src, nuovi = Mself(sorgente), da_sostituire(cartelle)
    ignoti = sorted(set(nuovi) - set(src.per_hash))
    if ignoti:
        raise SystemExit("File che nel gioco europeo non esistono: " + ", ".join(ignoti[:10]))
    with open(indice, "rb") as f:
        idx = bytearray(f.read())
    pos = {idx[o:o + 8].hex().upper(): o for o in range(0, len(idx), 16)}
    if set(pos) != set(src.per_hash):
        raise SystemExit("index.dat e bbs.mself non sono della stessa versione del gioco.")

    os.makedirs(uscita, exist_ok=True)
    dst, dst_idx = os.path.join(uscita, "bbs.mself"), os.path.join(uscita, "index.dat")
    for s, d in ((sorgente, dst), (indice, dst_idx)):
        if os.path.exists(d) and os.path.samefile(s, d):
            raise SystemExit("La cartella di uscita non puo' essere quella dell'originale.")
    tabella, cur = bytearray(src.tabella), src.voci[0][1]
    with open(dst + ".parziale", "wb") as g:
        g.write(src.testa + src.tabella)
        g.write(b"\0" * (cur - g.tell()))
        for i, (nome, _, _) in enumerate(src.voci):
            h = nome[:16].upper()
            if h in nuovi:
                with open(nuovi[h], "rb") as f:
                    dati = f.read()
                controlla_sdat(dati, nuovi[h])
                struct.pack_into(">I", idx, pos[h] + 8, lunghezza_originale(dati) - 16)
            else:
                dati = src.leggi(i)
                if dati[:4] != b"NPD\0" or dati[-16:] != PIEDE:
                    raise SystemExit(f"{nome}: tagliato gia' nell'archivio di partenza. "
                                     "Riparti dal bbs.mself europeo originale.")
            g.write(b"\0" * (cur - g.tell()))
            g.write(dati)
            struct.pack_into(">QQ", tabella, 64 * i + 32, cur, len(dati))
            fine = cur + len(dati)
            cur = (fine + ALLINEAMENTO - 1) // ALLINEAMENTO * ALLINEAMENTO
        testa = bytearray(src.testa)
        struct.pack_into(">Q", testa, 8, fine)
        g.seek(0)
        g.write(testa + tabella)
    src.chiudi()
    verifica(sorgente, dst + ".parziale", nuovi)
    os.replace(dst + ".parziale", dst)
    with open(dst_idx, "wb") as f:
        f.write(idx)
    return len(nuovi)


def verifica(sorgente, creato, nuovi):
    """Rilegge tutto: ogni voce deve essere l'originale o il file sostituito."""
    a, b = Mself(sorgente), Mself(creato)
    if struct.unpack(">Q", b.testa[8:16])[0] != os.path.getsize(creato):
        raise SystemExit("Verifica fallita: dimensione dell'archivio")
    for i, (nome, inizio, _) in enumerate(b.voci):
        h = nome[:16].upper()
        if h in nuovi:
            with open(nuovi[h], "rb") as f:
                atteso = f.read()
        else:
            atteso = a.leggi(i)
        if inizio % ALLINEAMENTO or b.leggi(i) != atteso:
            raise SystemExit(f"Verifica fallita: {nome}")
    a.chiudi()
    b.chiudi()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("europeo", help="bbs.mself europeo originale (non viene modificato)")
    p.add_argument("indice", help="index.dat europeo originale (non viene modificato)")
    p.add_argument("uscita", help="cartella per i due file nuovi")
    p.add_argument("sdat", nargs="+", help="cartelle con gli SDAT da inserire")
    a = p.parse_args()
    serve = os.path.getsize(a.europeo) * 1.05
    os.makedirs(a.uscita, exist_ok=True)
    if shutil.disk_usage(a.uscita).free < serve:
        raise SystemExit(f"Spazio insufficiente: servono circa {serve / 1e9:.1f} GB liberi.")
    n = ricostruisci(a.europeo, a.indice, a.uscita, a.sdat)
    print(f"Fatto: {n} file sostituiti, archivio riletto e verificato.")


if __name__ == "__main__":
    main()
