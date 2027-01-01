#!/usr/bin/env python3
"""Crea le scene (EXA) dell'undub: regia e tempi giapponesi, sottotitoli europei.

Le scene giapponesi hanno una sola traccia di sottotitoli, quelle europee sei
(giapponese, inglese, francese, italiano, tedesco, spagnolo). Qui si tiene la
scena giapponese e vi si innestano le tracce europee, spostando ogni riga sul
momento in cui la frase viene detta in giapponese.
"""
import argparse
import collections
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comune import elenca_exa

LINGUE = ["jp", "en", "fr", "it", "de", "es"]
# Scena lasciata com'e': la struttura giapponese non corrisponde a quella europea.
ESCLUSE = {"dp/dp_407.exa"}
VICINO = 60  # fotogrammi entro i quali due righe si considerano della stessa frase

U = struct.unpack_from
P = struct.pack


# ---------------------------------------------------------------- lettura file

def versione(x):
    return round(U(">f", x, 0x14)[0], 2)


def elenco_ctd(x):
    """(posizione, numero) dei file di testo citati nell'intestazione."""
    m = re.search(rb"message/|_FM/message/", x)
    if not m:
        return None, 0
    o, k = m.start(), 0
    while x[o + k * 48:o + k * 48 + 48].find(b".ctd") > 0:
        k += 1
    return o, k


def nomi_ctd(x):
    o, k = elenco_ctd(x)
    return [x[o + 48 * i:o + 48 * i + 48].split(b"\0")[0].decode() for i in range(k)]


def base_ctd(p):
    """Nome del file di testo senza la lingua."""
    q = p.replace("_FM/", "").split("/")
    return (q[1] if q[2] == "jp" else q[2]) + "|" + "/".join(q[3:])


def leggi_ctd(x):
    """{identificativo riga: testo}"""
    righe, _, tab, fine = U(">HHII", x, 0x1C)
    r = {}
    for k in range(righe):
        p = 16 + tab + 12 * k
        if p + 12 > 16 + fine:
            break
        ident, off, _ = U(">III", x, p)
        r[ident] = x[16 + off:x.find(b"\0", 16 + off)]
    return r


class Testi:
    def __init__(self, cartella):
        self.file, self.ident = {}, collections.defaultdict(set)
        base = os.path.join(cartella, "message")
        for d, _, files in os.walk(base):
            for f in files:
                if f.lower().endswith(".ctd"):
                    p = os.path.join(d, f)
                    nome = "message/" + os.path.relpath(p, base).replace(os.sep, "/")
                    with open(p, "rb") as h:
                        dati = h.read()
                    if dati[16:20] != b"@CTD":
                        raise SystemExit(f"{p}: non e' un CTD decriptato")
                    self.file[nome] = leggi_ctd(dati)
                    self.ident[base_ctd(nome)] |= set(self.file[nome])

    def prefissi(self, *scene):
        """Parte alta degli identificativi usati da queste scene."""
        return {i >> 16 for x in scene for p in nomi_ctd(x) for i in self.ident.get(base_ctd(p), ())}

    def righe(self, scena, lingua):
        r = {}
        for p in nomi_ctd(scena):
            if f"/{lingua}/" in p and p in self.file:
                r.update(self.file[p])
        return r


# ------------------------------------------------------- tracce dei sottotitoli
# Una traccia = 4 contatori a 16 bit + righe da 10 interi:
# inizio, fine dissolvenza, fine, identificativo del testo, ...

def righe(x, o):
    n = sum(U(">4H", x, o))
    return [list(U(">10I", x, o + 8 + 40 * i)) for i in range(n)]


def gruppi(x, o):
    conta, tutte, g, i = U(">4H", x, o), righe(x, o), [], 0
    for k in conta:
        g.append(tutte[i:i + k])
        i += k
    return g


def impacchetta(g):
    return P(">4H", *[len(k) for k in g]) + b"".join(P(">10I", *r) for k in g for r in k)


def prova_traccia(x, o, pref):
    """Numero di righe se in o c'e' una traccia plausibile, altrimenti None."""
    if o + 8 > len(x):
        return None
    m = sum(U(">4H", x, o))
    if m > 300 or o + 8 + 40 * m > len(x):
        return None
    for i in range(m):
        r = U(">10I", x, o + 8 + 40 * i)
        if r[3] >> 16 not in pref or r[0] > 99999 or r[2] > 99999:
            return None
    return m


def cerca_tracce(x, pref):
    trovate, o = [], 0x30
    while o < len(x) - 48:
        m = prova_traccia(x, o, pref)
        if m:
            trovate.append((o, m))
            o += 8 + 40 * m
        else:
            o += 2
    return trovate


def sei_tracce(x, pref):
    """(posizioni delle 6 tracce consecutive, posizione finale)"""
    meglio = None
    for o, _ in cerca_tracce(x, pref):
        pos, piene = [], 0
        for _ in range(6):
            m = prova_traccia(x, o, pref)
            if m is None:
                break
            pos.append(o)
            piene += m > 0
            o += 8 + 40 * m
        if len(pos) == 6 and (meglio is None or piene > meglio[0]):
            meglio = (piene, pos, o)
    return meglio and (meglio[1], meglio[2])


# -------------------------------------------------------- spostamento dei tempi

def minuscola(a, r):
    """Riga giapponese lampo a fronte di una riga europea vera: non e' un riferimento."""
    return a[2] - a[0] <= 5 and r[2] - r[0] >= 20


def sposta_tempi(jg, eg):
    """Righe europee con i tempi giapponesi. Ritorna (gruppi, id giapponesi non usati)."""
    er = [r for g in eg for r in g]
    js = sorted((r for g in jg for r in g), key=lambda r: (r[0], r[1]))
    per_id = collections.defaultdict(list)
    for r in js:
        per_id[r[3]].append(r)
    quante = collections.Counter(r[3] for r in er)
    ordine = sorted(er, key=lambda r: (r[0], r[1]))
    if sorted(r[3] for r in er) == sorted(r[3] for r in js):
        return [[list(r) for r in g] for g in jg], []
    if not er:
        return [[list(r) for r in g] for g in eg], [r[3] for r in js]

    # 1. stessa riga, presente una volta sola in entrambe le versioni
    coppia = {}
    for r in ordine:
        if quante[r[3]] == 1 and len(per_id[r[3]]) == 1 and not minuscola(per_id[r[3]][0], r):
            coppia[id(r)] = per_id[r[3]][0]
    singole = [(r[0], coppia[id(r)][0] - r[0]) for r in ordine if id(r) in coppia]
    usate = {id(a) for a in coppia.values()}

    # 2. righe ripetute: si prende quella piu' vicina allo scarto locale
    for r in ordine:
        if id(r) in coppia or not per_id[r[3]]:
            continue
        libere = [a for a in per_id[r[3]] if id(a) not in usate and not minuscola(a, r)]
        if not libere:
            continue
        scarto = min(singole, key=lambda q: abs(q[0] - r[0]))[1] if singole else 0
        a = min(libere, key=lambda a: abs(a[0] - r[0] - scarto))
        coppia[id(r)] = a
        usate.add(id(a))
    avanzi = [a for a in js if id(a) not in usate
              and not any(minuscola(a, r) for r in er if r[3] == a[3])]

    # 3. righe solo europee: occupano gli spazi giapponesi liberi fra gli stessi vicini
    k = 0
    while k < len(ordine):
        if id(ordine[k]) in coppia:
            k += 1
            continue
        q = k
        while q < len(ordine) and id(ordine[q]) not in coppia:
            q += 1
        blocco = ordine[k:q]
        lo = coppia[id(ordine[k - 1])][0] if k else -1
        hi = coppia[id(ordine[q])][0] if q < len(ordine) else 1 << 30
        liberi = [a for a in avanzi if lo < a[0] < hi and id(a) not in usate]
        for r, a in zip(blocco[-len(liberi):] if liberi else [], liberi):
            coppia[id(r)] = a
            usate.add(id(a))
        k = q
    avanzi = [a for a in avanzi if id(a) not in usate]

    # 4. frasi divise in piu' righe solo in Europa: si dividono il tempo giapponese
    ancore = [(r[0], r[2], coppia[id(r)][0], coppia[id(r)][2]) for r in ordine if id(r) in coppia]
    frasi, sole, nuove, fine_prec = [], [], {}, None
    for r in ordine:
        if id(r) in coppia:
            frasi.append([coppia[id(r)], [r]])
        elif frasi and fine_prec is not None and (
                r[0] - fine_prec <= VICINO
                or frasi[-1][0][2] - frasi[-1][0][0] >= .6 * (r[2] - frasi[-1][1][0][0])):
            frasi[-1][1].append(r)
        else:
            sole.append(r)
        fine_prec = r[2]
    for r in sole:
        prima = [a for a in ancore if a[0] <= r[0]]
        dopo = [a for a in ancore if a[0] > r[0]]
        q, d = list(r), r[2] - r[0]
        if prima and dopo:
            e0, j0, e1, j1 = prima[-1][1], prima[-1][3], dopo[0][0], dopo[0][2]
            f = min(1, max(0, (r[0] - e0) / max(1, e1 - e0 - d))) if e1 - e0 > d else 0
            s = j0 + 1 + round(f * max(0, j1 - j0 - 2 - d))
            t = min(s + d, max(s, j1 - 1))
        elif prima:
            s = max(prima[-1][3] + 1, r[0] + prima[-1][3] - prima[-1][1])
            t = s + d
        elif dopo:
            s = max(0, r[0] + dopo[0][2] - dopo[0][0])
            t = max(s, min(s + d, dopo[0][2] - 1))
        else:
            s, t = r[0], r[2]
        q[0], q[1], q[2] = s, min(t, s + r[1] - r[0]), t
        nuove[id(r)] = q
    for a, membri in frasi:
        if len(membri) == 1:
            q = list(membri[0])
            q[:3] = a[:3]
            nuove[id(membri[0])] = q
            continue
        e0 = membri[0][0]
        totale = max(1, max(r[2] for r in membri) - e0)
        scala = (a[2] - a[0]) / totale
        for i, r in enumerate(membri):
            s = a[0] if i == 0 else a[0] + round((r[0] - e0) * scala)
            t = a[2] if i == len(membri) - 1 else a[0] + round((r[2] - e0) * scala)
            q = list(r)
            entrata = min(r[1] - r[0], max(0, t - s))
            q[0] = s
            q[1] = s + entrata if i else min(a[1], t)
            q[2] = max(t, q[1])
            nuove[id(r)] = q
    return [[nuove[id(r)] for r in g] for g in eg], [a[3] for a in avanzi]


def rifinisci(jg, eg, g, persi, testo):
    """Correzioni finali: righe unite, sovrapposizioni e sottotitoli troppo brevi."""
    if persi:
        # il giapponese divide in due una frase che in Europa e' una riga sola:
        # la riga europea resta a schermo fino alla fine della seconda meta'
        fine, prec = {}, None
        for r in sorted((r for k in jg for r in k), key=lambda r: (r[0], r[1])):
            if r[3] in persi:
                if prec and not testo.get(r[3], b"") and 0 <= r[0] - prec[1] <= 3:
                    fine[prec[0]] = (prec[2], r[2])
                    prec[1] = r[2]
            else:
                prec = [r[3], r[2], r[2]]
        for k in g:
            for r in k:
                if r[3] in fine and r[2] == fine[r[3]][0]:
                    r[2] = fine[r[3]][1]
    for k in g:
        for a, b in zip(k, k[1:]):
            if a[0] < b[0] <= a[2]:
                a[2] = b[0] - 1
                a[1] = min(a[1], a[2])
    tutte = sorted((r for k in g for r in k), key=lambda r: r[0])
    durata = {}
    for k in eg:
        for r in k:
            durata[r[3]] = max(durata.get(r[3], 0), r[2] - r[0])
    for r in tutte:
        d = r[2] - r[0]
        if d < 20 and testo.get(r[3]) and d < durata[r[3]]:
            seguente = min([q[0] for q in tutte if q[0] > r[0]] or [10 ** 6])
            r[2] = max(r[2], min(r[0] + durata[r[3]], seguente - 1, r[2] + 30))
    return g


# ------------------------------------------------------------ scena completa

def byte_conteggio(x):
    return 0x2D + 0x40 * U(">H", x, 0x1C)[0]


def converti(eu, jp, testi):
    """Ritorna (scena nuova, tipo). Solleva ValueError se la struttura non torna."""
    so, sk = elenco_ctd(jp)
    if versione(eu) < 1.8 or not elenco_ctd(eu)[1]:
        return jp.replace(b"sound/voice/jp/", b"sound/voice/en/"), "senza sottotitoli"
    pref = testi.prefissi(eu, jp)
    s = sei_tracce(eu, pref)
    if not s:
        raise ValueError("la scena europea non ha le 6 tracce attese")
    eg = [gruppi(eu, o) for o in s[0]]
    ident = {r[3] for t in eg for g in t for r in g}
    cand = [(len(ident & {q[3] for q in righe(jp, o)}), o) for o, _ in cerca_tracce(jp, pref)]
    cand = [q for q in cand if q[0]]
    if not cand:
        raise ValueError("traccia giapponese non trovata")
    nuova = versione(jp) >= 1.85
    j6 = sei_tracce(jp, pref) if nuova else None
    o0 = j6[0][0] if j6 else max(cand)[1]
    jg, fine = gruppi(jp, o0), o0 + 8 + 40 * prova_traccia(jp, o0, pref)
    if nuova:
        for _ in range(5):
            m = prova_traccia(jp, fine, pref)
            if m is None:
                raise ValueError("tracce giapponesi irregolari")
            fine += 8 + 40 * m
    tracce = [jg]
    for k in range(1, 6):
        g, persi = sposta_tempi(jg, eg[k])
        tracce.append(rifinisci(jg, eg[k], g, persi, testi.righe(eu, LINGUE[k])))
    eo, ek = elenco_ctd(eu)
    testa = bytearray(jp[:so])
    testa[byte_conteggio(jp)] = ek
    if not nuova:
        struct.pack_into(">f", testa, 0x14, 1.85)
    out = (bytes(testa) + eu[eo:eo + 48 * ek] + jp[so + 48 * sk:o0]
           + b"".join(map(impacchetta, tracce)) + jp[fine:])
    out = P(">I", len(out) - 16) + out[4:]
    return out.replace(b"sound/voice/jp/", b"sound/voice/en/"), "con sottotitoli"


def controlla(eu, out, tipo, testi, jp):
    """Nessuna riga europea deve sparire e i tempi devono essere ordinati."""
    if U(">I", out, 0)[0] != len(out) - 16:
        raise ValueError("dimensione interna errata")
    if tipo != "con sottotitoli":
        return
    if nomi_ctd(out) != nomi_ctd(eu):
        raise ValueError("elenco dei testi diverso da quello europeo")
    pref = testi.prefissi(eu, jp)
    a, b = sei_tracce(out, pref), sei_tracce(eu, pref)
    if not a:
        raise ValueError("tracce illeggibili dopo la conversione")
    for k in range(1, 6):
        ra, rb = righe(out, a[0][k]), righe(eu, b[0][k])
        if sorted(r[3] for r in ra) != sorted(r[3] for r in rb):
            raise ValueError(f"righe perse nella traccia {LINGUE[k]}")
        if any(not r[0] <= r[1] <= r[2] for r in ra):
            raise ValueError(f"tempi non ordinati nella traccia {LINGUE[k]}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("europeo", help="file decriptati della versione europea (cartelle event/ e message/)")
    p.add_argument("uscita", help="dove scrivere le scene nuove")
    a = p.parse_args()
    eu, jp = elenca_exa(a.europeo, "en"), elenca_exa(a.europeo, "jp")
    if not eu or not jp:
        raise SystemExit("Non trovo event/en e event/jp nella cartella indicata.")
    testi = Testi(a.europeo)
    conta, errori = collections.Counter(), []
    for n in sorted(set(eu) & set(jp)):
        with open(eu[n], "rb") as f:
            e = f.read()
        with open(jp[n], "rb") as f:
            j = f.read()
        if e == j or n in ESCLUSE:
            conta["lasciate com'erano"] += 1
            continue
        try:
            o, tipo = converti(e, j, testi)
            controlla(e, o, tipo, testi, j)
        except ValueError as x:
            errori.append(f"{n}: {x}")
            continue
        if o == e:
            conta["lasciate com'erano"] += 1
            continue
        dest = os.path.join(a.uscita, "event", "en", os.path.relpath(eu[n], os.path.join(a.europeo, "event", "en")))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "wb") as f:
            f.write(o)
        conta[tipo] += 1
    for k, v in conta.items():
        print(f"{v:4} scene {k}")
    for x in errori:
        print("ERRORE", x)
    sys.exit(bool(errori))


if __name__ == "__main__":
    main()
