#!/usr/bin/env python3
"""TEST OFFLINE della lettura delle date — python3 scripts/date_evento_test.py"""
import importlib.util
import sys
import tempfile
from datetime import date as D
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI))
import date_evento as DE  # noqa: E402
import serie_ricorrenti as SR  # noqa: E402

ESITI = []


def carica(percorso):
    spec = importlib.util.spec_from_file_location(percorso.stem.replace("-", "_"), percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def uguale(nome, avuto, atteso):
    ok = avuto == atteso
    ESITI.append(ok)
    print(f"  {'✅' if ok else '❌'}  {nome}" + ("" if ok else f"\n        avuto  {avuto}\n        atteso {atteso}"))


DIC, OTT, GEN = D(2026, 12, 14), D(2026, 10, 12), D(2027, 1, 11)


def test_campo():
    print("\n[1] campo data")
    casi = [
        ("01/01/2027", DIC, [(D(2027, 1, 1), D(2027, 1, 1))]),
        ("09–10/01/2027", DIC, [(D(2027, 1, 9), D(2027, 1, 10))]),
        ("22–24/01/2027", OTT, [(D(2027, 1, 22), D(2027, 1, 24))]),
        ("31/10–31/01/2027", OTT, [(D(2026, 10, 31), D(2027, 1, 31))]),
        ("14/12–30/04/2027", DIC, [(D(2026, 12, 14), D(2027, 4, 30))]),
        ("28/11–06/01", OTT, [(D(2026, 11, 28), D(2027, 1, 6))]),
        ("28/12/2026–06/01", DIC, [(D(2026, 12, 28), D(2027, 1, 6))]),
        ("25–28/06/2026", DIC, [(D(2026, 6, 25), D(2026, 6, 28))]),
        ("fino al 22/11/2026", DIC, [(D(2026, 11, 22), D(2026, 11, 22))]),
        ("27/12, 01/01/2027, 06/01/2027", DIC,
         [(D(2026, 12, 27),) * 2, (D(2027, 1, 1),) * 2, (D(2027, 1, 6),) * 2]),
        ("27/12, 02/01", DIC, [(D(2026, 12, 27),) * 2, (D(2027, 1, 2),) * 2]),
        ("21, 22, 29/08", D(2026, 7, 1), [(D(2026, 8, g),) * 2 for g in (21, 22, 29)]),
        ("23–27/11, 30/11", OTT, [(D(2026, 11, 23), D(2026, 11, 27)), (D(2026, 11, 30),) * 2]),
        ("10/08, 08/08", D(2026, 7, 1), [(D(2026, 8, 10),) * 2, (D(2026, 8, 8),) * 2]),
        ("06/01", DIC, [(D(2027, 1, 6),) * 2]),
        ("20/12", DIC, [(D(2026, 12, 20),) * 2]),
        ("28/12", GEN, [(D(2026, 12, 28),) * 2]),
        ("15/03", GEN, [(D(2027, 3, 15),) * 2]),
        ("29/02", GEN, []),
        ("31/02/2027", GEN, []),
        ("⚠️ da verificare", GEN, []),
    ]
    for campo, rif, atteso in casi:
        uguale(f"«{campo}» (riga del {rif:%d/%m/%Y})", DE.leggi_date(campo, rif), atteso)


MASTER_FINTO = """\
| # | Data | Titolo | Tipo | Luogo | Stato | Post | L | R | Note |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 20/08 | Festa vecchia | x | L | futuro | approvato | s | u | senza data di aggiunta |
| 2 | 16/12, 06/01/2027 | Mercatini | x | L | futuro | approvato | s | u | 🆕 AGGIUNTO 01/12/2026 |
| 3 | 01/01/2027 | Capodanno | x | L | futuro | approvato | s | u | 🆕 AGGIUNTO 03/11/2026 |
| 4 | 28/12–10/01 | Rassegna | x | L | futuro | approvato | s | u | **28/12** Uno · **04/01** Due; 🆕 AGGIUNTO 14/12/2026 |
| 5 | 20/08 | Festa nuova | x | L | futuro | approvato | s | u | 🆕 AGGIUNTO 05/07/2027 |
"""


def test_guardie():
    print("\n[2] guardie su un master finto")
    ci, st = carica(QUI / "controllo-imminenti.py"), carica(QUI / "controllo-storie-complete.py")
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / "master.md"
        f.write_text("## 🗓 Registro\n" + MASTER_FINTO, encoding="utf-8")
        ci.MASTER = SR.MASTER = st.MASTER = f
        righe, occ, storie = ci.eventi_master(), SR.occorrenze_serie(), st.eventi_approvati()

    def del_giorno(d):
        return [r["id"] for r in ci.eventi_del_giorno(righe, d)]
    uguale("01/01/2027 trova Capodanno e la rassegna", del_giorno(D(2027, 1, 1)), ["3", "4"])
    uguale("06/01/2027: la data dell'elenco c'è", del_giorno(D(2027, 1, 6)), ["2", "4"])
    uguale("20/12/2026: buco fra due date di un elenco -> niente", del_giorno(D(2026, 12, 20)), [])
    uguale("01/01/2026 vuoto", del_giorno(D(2026, 1, 1)), [])
    uguale("20/08/2026: solo la festa vecchia", del_giorno(D(2026, 8, 20)), ["1"])
    uguale("20/08/2027: solo la festa nuova", del_giorno(D(2027, 8, 20)), ["5"])
    uguale("storie: «23–27/11, 30/11» conta l'intervallo",
           st._estremi("23–27/11, 30/11", OTT), (D(2026, 11, 23), D(2026, 11, 27)))
    uguale("serie", [(o["id"], o["data"]) for o in occ],
           [("2", D(2026, 12, 16)), ("4", D(2026, 12, 28)), ("4", D(2027, 1, 4)), ("2", D(2027, 1, 6))])
    uguale("storie", [(e["id"], e["inizio"]) for e in storie],
           [("1", D(2026, 8, 20)), ("3", D(2027, 1, 1)), ("5", D(2027, 8, 20))])


def test_caption():
    print("\n[3] date nelle caption (smh_check)")
    sc = carica(QUI.parent / ".claude/skills/smh-check/assets/smh_check.py")
    uguale("1/01 in un post del 31/12 è venerdì",
           [g.lower() for _, g in sc.date_dalla_caption("1/01 e 31/12", D(2026, 12, 31))],
           ["venerdì", "giovedì"])
    uguale("30/06 in un post di dicembre è del 2027",
           sc.date_dalla_caption("30/06", DIC)[0][1].lower(), "mercoledì")
    uguale("a gennaio 28/12 resta del 2026",
           sc.date_dalla_caption("28/12", D(2027, 1, 5))[0][1].lower(), "lunedì")
    uguale("anno scritto rispettato",
           sc.date_dalla_caption("01/01/2026", D(2026, 12, 31))[0][1].lower(), "giovedì")


def test_doppioni():
    print("\n[4] bozze a cavallo d'anno (segnala-doppioni)")
    sd = carica(QUI / "segnala-doppioni.py")

    def doppioni(testa, coda):
        testo = f"# Bozze — 2026-12-28\n\n## {testa} — Titolo   ·   x\n\n**Stato bozza:** da-approvare\n"
        return [d for d, _ in sd.analizza(testo, coda).doppioni]
    uguale("[05/01] = 2027", doppioni("[05/01]", {"20270105"}), ["05/01"])
    uguale("[05/01] non è 2026", doppioni("[05/01]", {"20260105"}), [])
    uguale("anno scritto", doppioni("05/01/2027", {"20270105"}), ["05/01/2027"])
    uguale("intervallo con anno", doppioni("3. [09–10/01/2027]", {"20270109"}), ["09–10/01/2027"])
    uguale("«fino al» non è un doppione", doppioni("[fino al 05/01]", {"20270105"}), [])


if __name__ == "__main__":
    test_campo(), test_guardie(), test_caption(), test_doppioni()
    print(f"\n{'✅' if all(ESITI) else '❌'} {sum(ESITI)}/{len(ESITI)} verifiche passate")
    sys.exit(0 if all(ESITI) else 1)
