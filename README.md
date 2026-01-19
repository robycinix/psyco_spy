# LENTE - Local Investigative Hub

## Installazione

1. Installare Python 3.12+
2. Installare le dipendenze:
   ```bash
   pip install -r requirements.txt
   playwright install chromium
   ```

## Crittografia Database
Il codice supporta `pysqlcipher3`. Su Windows, l'installazione di SQLCipher per Python è complessa.
Se non rilevata, l'applicazione userà `sqlite3` standard (non crittografato) mostrando un warning.
Per abilitare la crittografia, assicurati di avere `pysqlcipher3` installato correttamente nell'ambiente.

## Utilizzo

Lanciare la dashboard:
```bash
streamlit run src/app.py
```

### Moduli
- **Authenticazione**: Apre un browser Playwright per il login Manuale (CIE/SPID).
- **Investigazione**: Esegue gli scraper (simulati in questa demo).
- **Grafo & Analisi**: Visualizza il network e segnala i Red Flags (NewCo, Prestanome, Conflitti).
- **Settings**: Emergency Shredding dei dati.
