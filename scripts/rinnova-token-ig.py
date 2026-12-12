#!/usr/bin/env python3
"""Rinnovo automatico del token Instagram (aggiunto il 12/12/2026).

Perche' esiste: il token IG dura 60 giorni. L'11/12/2026 e' scaduto senza che nessuno
se ne accorgesse e il 12/12 Instagram e' rimasto fermo (Facebook invece e' uscito).
Meta permette di allungarlo all'infinito con una chiamata, ma ogni rinnovo restituisce
una chiave DIVERSA: va rimessa nel segreto INSTAGRAM_TOKEN, e questo da GitHub Actions
si puo' fare solo con una chiave GitHub che ha il permesso «Secrets: read and write»
(segreto GH_SEGRETI_TOKEN). Il vecchio token resta valido fino alla sua scadenza:
se un passo dopo il rinnovo fallisce, la pubblicazione non si ferma.

Cosa fa, in ordine:
  1. chiede a Meta il rinnovo (refresh_access_token) col token attuale;
  2. prova il token NUOVO: deve rispondere l'account @sanmarinohappens;
  3. scrive il token nuovo nel file indicato da --uscita (lo legge il passo
     successivo del workflow, che lo mette nel segreto con `gh secret set`);
  4. aggiorna le due date che fanno scattare gli avvisi di scadenza:
     dati/scadenze-token.json (INSTAGRAM_TOKEN.scade) e
     metriche/storico.json (token.rilasciato_il).

Non stampa mai il token: lo maschera nel log di GitHub prima di toccarlo.
Esce con codice 1 se qualcosa non torna (il workflow manda allora il Telegram).
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

ACCOUNT_ATTESO = 'sanmarinohappens'
SCADENZE = Path('dati/scadenze-token.json')
STORICO = Path('metriche/storico.json')


def chiama(url, parametri):
    """GET verso graph.instagram.com. Ritorna (json, None) oppure (None, messaggio)."""
    indirizzo = url + '?' + urllib.parse.urlencode(parametri)
    try:
        with urllib.request.urlopen(indirizzo, timeout=30) as r:
            return json.load(r), None
    except urllib.error.HTTPError as e:
        corpo = e.read().decode(errors='replace')[:300]
        return None, f'HTTP {e.code}: {corpo}'
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        return None, str(e)


def maschera(segreto):
    """Su GitHub Actions nasconde il valore in tutto il log da qui in avanti."""
    if os.getenv('GITHUB_ACTIONS') == 'true':
        print(f'::add-mask::{segreto}')


def aggiorna_date(oggi, scade, prova):
    scadenze = json.loads(SCADENZE.read_text(encoding='utf-8'))
    trovato = False
    for t in scadenze.get('token', []):
        if t.get('nome') == 'INSTAGRAM_TOKEN':
            t['scade'] = scade.isoformat()
            trovato = True
    if not trovato:
        print('⚠️ INSTAGRAM_TOKEN non c\'e\' in dati/scadenze-token.json: data non aggiornata.')

    storico = json.loads(STORICO.read_text(encoding='utf-8'))
    storico.setdefault('token', {})['rilasciato_il'] = oggi.isoformat()

    if prova:
        print(f'[PROVA] avrei scritto scade={scade} e rilasciato_il={oggi}.')
        return
    SCADENZE.write_text(json.dumps(scadenze, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    STORICO.write_text(json.dumps(storico, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    p = argparse.ArgumentParser(description='Rinnova il token Instagram')
    p.add_argument('--uscita', required=True, help='file dove scrivere il token nuovo')
    p.add_argument('--prova', action='store_true', help='non scrive le date nei file del repo')
    a = p.parse_args()

    vecchio = (os.getenv('INSTAGRAM_TOKEN') or '').strip()
    if not vecchio:
        print('❌ INSTAGRAM_TOKEN vuoto: niente da rinnovare.')
        return 1

    dati, errore = chiama('https://graph.instagram.com/refresh_access_token',
                          {'grant_type': 'ig_refresh_token', 'access_token': vecchio})
    if errore or not (dati or {}).get('access_token'):
        print(f'❌ Meta ha rifiutato il rinnovo: {errore or dati}')
        print('   Se dice «Session has expired» il token e\' gia\' scaduto: va rifatto a mano '
              '(istruzioni in dati/scadenze-token.md).')
        return 1
    nuovo = dati['access_token'].strip()
    maschera(nuovo)
    giorni = int(dati.get('expires_in', 0)) // 86400
    print(f'✅ Rinnovo concesso da Meta: il token nuovo dura {giorni} giorni.')

    io, errore = chiama('https://graph.instagram.com/me',
                        {'fields': 'user_id,username', 'access_token': nuovo})
    if errore or (io or {}).get('username') != ACCOUNT_ATTESO:
        print(f'❌ Il token nuovo non risponde come @{ACCOUNT_ATTESO}: {errore or io}')
        return 1
    print(f'✅ Token nuovo provato: risponde @{io["username"]}.')

    Path(a.uscita).write_text(nuovo, encoding='utf-8')
    oggi = date.today()
    aggiorna_date(oggi, oggi + timedelta(days=giorni or 60), a.prova)
    print(f'✅ Nuova scadenza: {(oggi + timedelta(days=giorni or 60)).isoformat()}.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
