"""Prove con file inventati: nessun dato del gioco. Avvio: python -m unittest discover test"""
import importlib
import os
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "strumenti"))
exa = importlib.import_module("1_converti_exa")
voci = importlib.import_module("2_voci_e_labiale")
mself = importlib.import_module("3_ricostruisci_mself")
from comune import PIEDE, Mself, hash_nome, risorse_citate


def sdat(contenuto):
    x = bytearray(b"NPD\0" + b"\0" * 0xFC)
    struct.pack_into(">Q", x, 0x88, len(contenuto) + 16)
    return bytes(x) + contenuto + PIEDE


def archivio(percorso, file):
    nomi = list(file)
    cur = (0x40 + 64 * len(nomi) + 4095) // 4096 * 4096
    tab, corpo = b"", b""
    primo = cur
    for n in nomi:
        d = file[n]
        corpo += b"\0" * (cur - primo - len(corpo)) + d
        tab += (hash_nome(n).lower() + ".sdat").encode().ljust(32, b"\0") + struct.pack(">QQ", cur, len(d)) + b"\0" * 16
        fine = cur + len(d)
        cur = (fine + 4095) // 4096 * 4096
    testa = (b"MSF\0\0\0\0\1" + struct.pack(">QII", fine, len(nomi), 64)).ljust(0x40, b"\0")
    with open(percorso, "wb") as f:
        f.write((testa + tab).ljust(primo, b"\0") + corpo)


def riga(a, b, ident):
    return [a, a + 5, b, ident] + [0] * 6


class Tempi(unittest.TestCase):
    def test_righe_uguali_prendono_i_tempi_giapponesi(self):
        g, persi = exa.sposta_tempi([[riga(100, 150, 1), riga(200, 260, 2)]], [[riga(90, 130, 1), riga(180, 230, 2)]])
        self.assertEqual([r[:4] for r in g[0]], [[100, 105, 150, 1], [200, 205, 260, 2]])
        self.assertEqual(persi, [])

    def test_frase_divisa_in_due_resta_nella_frase_giapponese(self):
        g, _ = exa.sposta_tempi([[riga(100, 200, 1)]], [[riga(50, 90, 1), riga(95, 150, 9)]])
        a, b = g[0]
        self.assertEqual((a[0], b[2]), (100, 200))
        self.assertLessEqual(a[2], b[0])

    def test_sovrapposizioni_eliminate(self):
        g = exa.rifinisci([[]], [[riga(0, 50, 1), riga(40, 90, 2)]], [[riga(0, 50, 1), riga(40, 90, 2)]], [], {})
        self.assertEqual(g[0][0][2], 39)


class Archivio(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.p = lambda *a: os.path.join(self.t.name, *a)
        self.file = {n: sdat(n.encode() * 50) for n in ("a.exa", "b.scd", "c.pam", "d.ctd")}
        archivio(self.p("bbs.mself"), self.file)
        with open(self.p("index.dat"), "wb") as f:
            for i, n in enumerate(self.file):
                f.write(bytes.fromhex(hash_nome(n)) + struct.pack(">II", 250, i))
        os.makedirs(self.p("nuovi"))

    def tearDown(self):
        self.t.cleanup()

    def test_file_piu_lungo_non_sposta_gli_altri(self):
        grande = sdat(b"x" * 9000)
        with open(self.p("nuovi", hash_nome("b.scd") + ".sdat"), "wb") as f:
            f.write(grande)
        mself.ricostruisci(self.p("bbs.mself"), self.p("index.dat"), self.p("fuori"), [self.p("nuovi")])
        m = Mself(self.p("fuori", "bbs.mself"))
        for n, d in self.file.items():
            self.assertEqual(m.leggi_nome(n), grande if n == "b.scd" else d)
        m.chiudi()
        with open(self.p("fuori", "index.dat"), "rb") as f:
            idx = f.read()
        self.assertEqual([struct.unpack_from(">I", idx, 16 * i + 8)[0] for i in range(4)], [250, 9000, 250, 250])

    def test_file_sconosciuto_rifiutato(self):
        with open(self.p("nuovi", "0" * 16 + ".sdat"), "wb") as f:
            f.write(sdat(b"x"))
        with self.assertRaises(SystemExit):
            mself.ricostruisci(self.p("bbs.mself"), self.p("index.dat"), self.p("fuori"), [self.p("nuovi")])

    def test_archivio_gia_tagliato_rifiutato(self):
        rotto = dict(self.file, **{"c.pam": self.file["c.pam"][:-20]})
        archivio(self.p("rotto.mself"), rotto)
        with self.assertRaises(SystemExit):
            mself.ricostruisci(self.p("rotto.mself"), self.p("index.dat"), self.p("fuori"), [self.p("nuovi")])


class Nomi(unittest.TestCase):
    def test_voci_e_animazioni_dalle_scene(self):
        v, a = risorse_citate(b"\0\0xx1cd10101aq0\0\0\0sound/voice/en/event/cd/\0\0p01ve10101e\0\0chara/high/p01ve/event_cd/\0")
        self.assertIn("event/cd/1cd10101aq0", v)
        self.assertIn("chara/high/p01ve/event_cd/p01ve10101e", a)


if __name__ == "__main__":
    unittest.main()
