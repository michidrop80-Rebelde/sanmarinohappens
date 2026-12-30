#!/usr/bin/env python3
"""
Lettura delle date degli eventi — San Marino Happens

Un posto solo per rispondere a: **di che anno è questa data?** Prima ogni guardia
faceva a modo suo, usando l'anno di oggi, e al cambio d'anno 2026-27 sbagliavano
tutte: «01/01/2027» spariva, «27/12, 01/01/2027» diventava 01/01/2026.

Le regole, in ordine:
  1. anno scritto -> quello;
  2. anno scritto solo su un'altra data dello stesso campo («31/10–31/01/2027»,
     «27/12, 01/01/2027») -> le altre si leggono di conseguenza;
  3. nessun anno -> si parte da un RIFERIMENTO: per il master il giorno in cui la
     riga è stata AGGIUNTA, per una caption il giorno di pubblicazione, per una
     bozza il giorno del giro. Si prende la prima volta che quella data capita da
     quattro mesi prima del riferimento in poi.

⚠️ Il riferimento NON è mai «oggi» per il master: con «l'anno più vicino a oggi»
una festa del 20/08/2026 ricomparirebbe da sola nell'agosto 2027.

Solo libreria standard: gira anche su GitHub Actions.
"""
import datetime
import re

# Le righe più vecchie del master non dicono quando sono state aggiunte: sono tutte
# dell'estate 2026, quando il registro è nato.
NASCITA_REGISTRO = datetime.date(2026, 7, 1)
GIORNI_INDIETRO = 120

_G, _M, _A = r"\d{1,2}", r"[/.](\d{1,2})", r"(?:[/.](\d{4}))?"
_DATA = re.compile(
    rf"(?<![\d/.])(?:"
    rf"(?P<dal>{_G})(?:{_M}{_A})?\s*[–—-]\s*(?P<al>{_G}){_M}{_A}"      # 09–10/01/2027 · 28/11–06/01
    rf"|(?P<elenco>{_G}(?:\s*(?:,|\be\b)\s*{_G})*){_M}{_A}"             # 29/08 · 21, 22 e 29/08
    rf")(?![\d/])")
_AGGIUNTO = re.compile(r"AGGIUNT[OA]\D{0,30}?(\d{1,2})/(\d{1,2})/(\d{4})")


def _crea(anno, mese, giorno):
    try:
        return datetime.date(anno, mese, giorno)
    except ValueError:
        return None


def prima_da(giorno, mese, limite):
    """La prima volta che giorno/mese capita da `limite` (compreso) in poi."""
    anno = limite.year + ((mese, giorno) < (limite.month, limite.day))
    return _crea(anno, mese, giorno)


def ultima_fino_a(giorno, mese, limite):
    anno = limite.year - ((mese, giorno) > (limite.month, limite.day))
    return _crea(anno, mese, giorno)


def data_senza_anno(giorno, mese, riferimento):
    """Regola 3: vedi in testa al file."""
    return prima_da(giorno, mese, riferimento - datetime.timedelta(days=GIORNI_INDIETRO))


def piu_vicina(giorno, mese, d):
    """La data giorno/mese più vicina a `d`, prima o dopo."""
    candidate = [x for x in (_crea(d.year + k, mese, giorno) for k in (-1, 0, 1)) if x]
    return min(candidate, key=lambda x: abs((x - d).days), default=None)


def leggi_date(campo, riferimento, giorni_nudi=True):
    """Le date del campo come lista di tratti (dal, al), nell'ordine scritto.

    Una data sola è un tratto di un giorno; un elenco è un tratto per data. Lista
    vuota se non c'è niente di leggibile o se una data non esiste (31/02).
    `giorni_nudi=False` tiene, di «21, 22, 29/08», solo la data completa.
    """
    punti = []      # [giorno, mese, anno|None, è la fine di un intervallo?]
    for m in _DATA.finditer(campo):
        m1, a1, m2, a2, m3, a3 = m.group(2, 3, 5, 6, 8, 9)
        if m.group("al"):
            g1, g2 = int(m.group("dal")), int(m.group("al"))
            mese2 = int(m2)
            # «30–02/01»: il mese scritto è della fine, l'inizio sta nel mese prima.
            mese1 = int(m1) if m1 else (mese2 if g1 <= g2 else (mese2 - 2) % 12 + 1)
            if not m1 and mese1 <= mese2:
                a1 = a2
            punti += [[g1, mese1, a1, False], [g2, mese2, a2, True]]
        else:
            giorni = re.findall(_G, m.group("elenco"))
            for g in giorni if giorni_nudi else giorni[-1:]:
                punti.append([int(g), int(m3), a3, False])
    if not punti:
        return []

    date = [_crea(int(a), mm, g) if a else None for g, mm, a, _ in punti]
    if any(a and d is None for d, (_, _, a, _) in zip(date, punti)):
        return []
    # Si parte da una data certa e ci si allarga prima all'indietro, poi in avanti.
    certa = next((i for i, d in enumerate(date) if d), 0)
    if date[certa] is None:
        date[certa] = data_senza_anno(punti[0][0], punti[0][1], riferimento)
    for i in range(certa - 1, -1, -1):
        if date[i + 1]:
            regola = ultima_fino_a if punti[i + 1][3] else piu_vicina
            date[i] = regola(punti[i][0], punti[i][1], date[i + 1])
    for i in range(certa + 1, len(punti)):
        if date[i] is None and date[i - 1]:
            regola = prima_da if punti[i][3] else piu_vicina
            date[i] = regola(punti[i][0], punti[i][1], date[i - 1])
    if None in date:
        return []

    tratti = []
    for d, punto in zip(date, punti):
        if punto[3]:
            tratti[-1] = (tratti[-1][0], d)
        else:
            tratti.append((d, d))
    return tratti


def aggiunta_riga(celle, precedente=NASCITA_REGISTRO):
    """Quando è stata aggiunta una riga del master («🆕 AGGIUNTO 14/12/2026»).
    Se non lo dice vale la riga prima: il registro si riempie in ordine di tempo."""
    m = _AGGIUNTO.search(" ".join(celle[7:]))
    return (m and _crea(int(m.group(3)), int(m.group(2)), int(m.group(1)))) or precedente
