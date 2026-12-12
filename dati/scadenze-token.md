# Scadenze token

Elenco dei token/segreti con scadenza — **per gli umani**. La copia che conta per la macchina è
[`scadenze-token.json`](scadenze-token.json): la legge `scripts/controllo-scadenze-token.py`, che
gira ogni lunedì dentro il workflow *Metriche settimanali* e manda un Telegram quando mancano 21
giorni o meno a una scadenza. Se aggiungi o cambi una riga qui, **cambiala anche nel JSON** (capita
una volta l'anno: i token si rigenerano di rado). La data di INSTAGRAM_TOKEN la aggiorna il rinnovo automatico.

| Token | Dove vive | Creato | Scade | A cosa serve |
|-------|-----------|--------|-------|--------------|
| `CLAUDE_CODE_OAUTH_TOKEN` | Segreti Actions del repo `sanmarinohappens` | 06/09/2026 | **06/09/2027** | Far girare Claude Code nei workflow in cloud usando l'abbonamento (non il consumo API). Si rigenera con `claude setup-token` sul Mac di Michele e si aggiorna nel segreto — **su una riga sola, senza a-capo**. |
| `INSTAGRAM_TOKEN` | Segreti Actions del repo `sanmarinohappens` | 12/12/2026 | **10/02/2027** | Pubblicare su Instagram. Dura 60 giorni. Si rifà da developers.facebook.com → app 928486803611116 → menu a sinistra **«Configurazione dell'API con login di Instagram»** (non «Unified login») → «Genera token»; Claude lo mette nel segreto. Scaduto l'11/12/2026 senza avviso: Instagram fermo un giorno. **Dal 12/12 si rinnova da solo** il 1° e il 15 del mese (workflow *Rinnovo token Instagram*): la data qui sotto e nel JSON la aggiorna lui. Se il rinnovo fallisce arriva un Telegram. |
| `GH_SEGRETI_TOKEN` | Segreti Actions del repo `sanmarinohappens` | 12/12/2026 | nessuna (GitHub non ne dichiara) | Chiave GitHub «fine-grained» di Michele, solo repo `sanmarinohappens`, permesso **Secrets: read and write**. Serve al rinnovo automatico per rimettere il token Instagram nel segreto. Se un giorno smette di funzionare il rinnovo manda un Telegram: si rifà da github.com/settings/personal-access-tokens/new. |

⚠️ Il token OAuth di Claude **non avvisa prima di scadere**: quando scade, i workflow in cloud
smettono di autenticarsi (`Invalid auth token`). Rigenerarlo qualche giorno prima del 06/09/2027.
