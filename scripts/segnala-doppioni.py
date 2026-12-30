#!/usr/bin/env python3
"""
segnala-doppioni.py — impedisce che si approvi due volte lo stesso giorno.

COS'E' (spiegato semplice)
--------------------------
L'agente dei testi scrive una bozza per OGNI evento verificato. Ma non sa niente di cosa
sia gia' in coda di pubblicazione: e' cieco. Cosi' capita che riscriva la bozza di un post
gia' pronto — o addirittura gia' uscito.

Successo davvero il 27/07/2026: delle 36 bozze del giro del mattino, **19 erano per giorni
che avevano gia' il loro post giornaliero** in coda o nell'archivio. La prima della lista era
il 27/07 stesso, pubblicato quella mattina. Se Michele avesse risposto «✅ approva tutto»,
la grafica avrebbe ricompilato 19 post gia' fatti, sovrascrivendo buste che avevano gia'
passato il cancello di controllo.

Questo script chiude il buco: confronta le bozze con la coda vera (letta dal remoto, come fa
`controllo-copertura.py`) e mette le bozze doppione in stato `gia-in-coda`, cosi' l'agente di
approvazione — che cerca solo `da-approvare` — non le propone piu'.

USO
---
  python3 scripts/segnala-doppioni.py            # segnala e CORREGGE il file bozze piu' recente
  python3 scripts/segnala-doppioni.py --prova    # dice solo cosa farebbe, non tocca niente

Va lanciato SUBITO DOPO l'agente dei testi (Step 3 di /smh-giro), prima di chiedere
l'approvazione a Michele.
"""
import collections
import datetime
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import date_evento  # noqa: E402

PROGETTO = Path(__file__).resolve().parent.parent
CARTELLA_BOZZE = PROGETTO / "dati" / "post"

SOLO_PROVA = "--prova" in sys.argv


def coda_dal_remoto():
    """Le date (AAAAMMGG) che hanno gia' un post giornaliero in coda o in archivio.
    Si legge dal REMOTO perche' e' li' che vive la verita': il Mac puo' essere indietro."""
    subprocess.run(["git", "fetch", "-q", "origin"], cwd=PROGETTO, check=False)
    out = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", "origin/main", "posts/", "archivio/"],
        cwd=PROGETTO, capture_output=True, text=True, check=True,
    ).stdout
    date = set()
    for riga in out.splitlines():
        m = re.search(r"(\d{8})_(.+)\.json$", riga)
        if m and "giornaliero" in m.group(2).lower():
            date.add(m.group(1))
    return date


def ultimo_file_bozze():
    candidati = sorted(CARTELLA_BOZZE.glob("post-????-??-??*.md"))
    for f in reversed(candidati):
        if "da-approvare" in f.read_text():
            return f
    return None


# "## 3. [09–10/01/2027] — Titolo   ·   tipo": numero e parentesi sono facoltativi.
INTESTAZIONE = re.compile(
    r"## (?:\d+\.\s+)?(\[[^\]\n]+\]|(?:fino al )?\d[\d/ ,e–-]*?)\s+—\s+(.+?)(?:\s+·|\n)")
DA_APPROVARE = "**Stato bozza:** da-approvare"

Esito = collections.namedtuple("Esito", "doppioni buone avvisi testo")


def giorno_del_giro(testo, nome_file=""):
    """Il giorno in cui le bozze sono state scritte: da li' si capisce l'anno delle date."""
    m = re.search(r"\d{4}-\d{2}-\d{2}", nome_file) or re.search(r"\d{4}-\d{2}-\d{2}", testo)
    return datetime.date.fromisoformat(m.group()) if m else datetime.date.today()


def analizza(testo, gia_in_coda, giro=None):
    """Divide le bozze `da-approvare` in doppioni e buone. Per un evento di piu' giorni
    conta la PRIMA data (convenzione di progetto)."""
    giro = giro or giorno_del_giro(testo)
    doppioni, buone, avvisi, nuovo = [], [], [], []
    senza_parentesi = 0
    for b in re.split(r"(?m)^(?=## )", testo):
        if DA_APPROVARE not in b:
            nuovo.append(b)
            continue
        m = INTESTAZIONE.match(b)
        tratti = date_evento.leggi_date(m.group(1), giro) if m else []
        if not tratti:
            avvisi.append("bozza da approvare con una data che non so leggere, NON controllata: "
                          f"«{b.strip().splitlines()[0][:80]}»")
            nuovo.append(b)
            continue
        senza_parentesi += not m.group(1).startswith("[")
        etichetta, titolo = m.group(1).strip("[]"), m.group(2).strip()
        # «fino al 06/01»: quella e' la fine, non il giorno del post.
        if "fino al" not in etichetta.lower() and tratti[0][0].strftime("%Y%m%d") in gia_in_coda:
            doppioni.append((etichetta, titolo))
            b = b.replace(
                DA_APPROVARE,
                "**Stato bozza:** gia-in-coda\n"
                "**Nota automatica:** questo giorno ha gia' un post giornaliero in coda o "
                "pubblicato — bozza NON proposta per l'approvazione (scripts/segnala-doppioni.py).",
                1,
            )
        else:
            buone.append((etichetta, titolo))
        nuovo.append(b)
    if senza_parentesi:
        avvisi.append(f"{senza_parentesi} intestazioni senza parentesi: lette lo stesso, "
                      "ma il formato giusto e' «## [GG/MM] — Titolo»")
    return Esito(doppioni, buone, avvisi, "".join(nuovo))


def main():
    f = ultimo_file_bozze()
    if f is None:
        print("ℹ️  Nessun file bozze con post da approvare: niente da fare.")
        return 0

    testo = f.read_text()
    doppioni, buone, avvisi, nuovo = analizza(
        testo, coda_dal_remoto(), giorno_del_giro(testo, f.name))

    print(f"File bozze: {f.relative_to(PROGETTO)}")
    print(f"🔴 doppioni (giorno gia' coperto): {len(doppioni)}")
    for d, t in doppioni:
        print(f"   {d}  {t[:60]}")
    print(f"🟢 bozze davvero da approvare: {len(buone)}")
    for d, t in buone:
        print(f"   {d}  {t[:60]}")
    for a in avvisi:
        print(f"⚠️  {a}")

    # Una guardia che non riconosce le bozze non deve dire "nessun doppione" in silenzio.
    n_da_approvare = testo.count(DA_APPROVARE)
    if n_da_approvare and not (doppioni or buone):
        print(f"❌ Ci sono {n_da_approvare} bozze da-approvare ma non ne ho riconosciuta "
              "nessuna: il formato delle intestazioni e' cambiato. Controllo NON fatto.")
        return 1

    if SOLO_PROVA:
        print("\n🔍 Prova soltanto: non ho toccato il file.")
        return 0
    if doppioni:
        f.write_text(nuovo)
        print(f"\n✅ {len(doppioni)} bozze messe in stato `gia-in-coda`: "
              "l'approvazione non le propone piu'.")
    else:
        print("\n✅ Nessun doppione: file lasciato com'era.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
