#!/usr/bin/env python3
"""Prepara voci e labiale giapponesi, gia' con il nome giusto per il gioco europeo.

- voci:     sound/voice/jp/... del disco giapponese  ->  sound/voice/en/...
- labiale:  ForEventJP/...     del disco europeo     ->  chara/...

I file restano nel formato SDAT in cui si trovano: vengono solo copiati.
L'elenco si ricava dalle scene, piu' i percorsi di nomi_extra.txt (voci di
battaglia e animazioni che le scene non nominano direttamente).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comune import Mself, controlla_sdat, elenca_exa, hash_nome, risorse_citate


def coppie(cartelle, extra):
    """(nome europeo, nome giapponese, disco da cui prenderlo)"""
    voci, anim = set(), set()
    for c in cartelle:
        for lingua in ("en", "jp"):
            for p in elenca_exa(c, lingua).values():
                with open(p, "rb") as f:
                    v, a = risorse_citate(f.read())
                voci |= v
                anim |= a
    for v in voci:
        yield f"sound/voice/en/{v}.scd", f"sound/voice/jp/{v}.scd", "jp"
    for a in anim:
        for est in (".pam", ".ead"):
            yield a + est, a.replace("chara/", "ForEventJP/", 1) + est, "eu"
    for n in extra:
        if n.startswith("sound/voice/en/"):
            yield n, n.replace("/en/", "/jp/", 1), "jp"
        elif n.startswith("chara/"):
            yield n, n.replace("chara/", "ForEventJP/", 1), "eu"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("europeo", help="bbs.mself europeo originale")
    p.add_argument("giapponese", help="bbs.mself giapponese originale")
    p.add_argument("uscita", help="cartella dove mettere gli SDAT")
    p.add_argument("scene", nargs="+", help="cartelle con le scene decriptate (europee e/o convertite)")
    p.add_argument("--nomi", help="altri percorsi europei, uno per riga",
                   default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "nomi_extra.txt"))
    a = p.parse_args()
    with open(a.nomi, encoding="utf-8") as f:
        extra = [r.strip() for r in f if r.strip()]
    dischi = {"eu": Mself(a.europeo), "jp": Mself(a.giapponese)}
    os.makedirs(a.uscita, exist_ok=True)
    fatti, uguali, mancano = {"jp": 0, "eu": 0}, 0, []
    for dest, orig, disco in sorted(set(coppie(a.scene, extra))):
        if hash_nome(dest) not in dischi["eu"].per_hash:
            continue
        nuovo = dischi[disco].leggi_nome(orig)
        if nuovo is None:
            mancano.append(dest)
            continue
        controlla_sdat(nuovo, orig)
        if nuovo == dischi["eu"].leggi_nome(dest):
            uguali += 1
            continue
        with open(os.path.join(a.uscita, hash_nome(dest) + ".sdat"), "wb") as f:
            f.write(nuovo)
        fatti[disco] += 1
    print(f"{fatti['jp']} voci, {fatti['eu']} file di labiale e animazione, {uguali} gia' uguali")
    if mancano:
        print(f"{len(mancano)} senza versione giapponese (restano quelli europei):")
        for m in mancano[:20]:
            print("  ", m)


if __name__ == "__main__":
    main()
