# AGENTS.md

Istruzioni per agenti AI (Claude Code, Codex, Copilot, ecc.) che lavorano su questa repository.

## Progetto

**Carellas Media Ads** è un add-on per **Home Assistant** usato nel ristorante Carellas:

- spot audio pubblicitari a rotazione sui **Sonos**, con ripristino della musica, dei gruppi e dei volumi;
- programmazione di playlist e radio Sonos per fasce orarie;
- canali video **IPTV/HLS** multi-TV, Smart TV via **DLNA**, Wake-on-LAN e un **Player TV** nel browser protetto da login.

La repository è essa stessa un repository di add-on Home Assistant (`repository.yaml` nella radice).

## Struttura

| Percorso | Contenuto |
|---|---|
| `carellas_media_ads/` | Add-on **stabile** (`stage: stable`). È quello in produzione. Dalla 0.6.0 usa lo stesso codice della beta, con porte proprie. |
| `carellas_media_ads/app/server.py` | Tutto il backend: server HTTP, Scheduler, integrazione HA/Sonos, `IPTVEngine` (FFmpeg). Un solo file Python. |
| `carellas_media_ads/app/index.html` | Pannello amministrativo per zone: HTML, CSS e JavaScript inline in un unico file. |
| `carellas_media_ads/app/operatori.html`, `index_classic.html` | Pagina degli operatori e pannello precedente (`/classic`). |
| `carellas_media_ads/app/player.html`, `screen.html` | Player TV nel browser e schermata Smart TV. |
| `carellas_media_ads/app/default_config.json` | Configurazione iniziale per le nuove installazioni. |
| `carellas_media_ads/app/bundled_media/` | Media demo. Gli MP3 sono divisi in `*.part.NNN` e ricomposti dal `Dockerfile`. |
| `carellas_media_ads_beta/` | Add-on **beta** (`stage: experimental`), separato, porte 8100/8102/8104. Le novità nascono qui. |
| `tests/test_beta_server.py` | Test `unittest` della beta. |
| `tests/test_server.py` | Gli stessi test eseguiti sulla stabile (cartella e porte della stabile), più i controlli del pacchetto stabile. |
| `dev/run_local.py`, `dev/simulator.html` | Avvio in locale con Home Assistant, Sonos e TV **virtuali** (solo sviluppo, non va negli add-on). Test in `tests/test_simulator.py`. |
| `docs/` | Note di collaudo sull'impianto reale. |
| `.github/workflows/` | CI (`test.yml`) e workflow di generazione demo e pubblicazione beta. |

### Porte

Il codice legge le porte da `CARELLAS_PORT`, `CARELLAS_PLAYER_PORT` e `CARELLAS_REMOTE_PORT` (impostate nel `Dockerfile` della stabile; senza variabili valgono quelle della beta).

| | Stabile | Beta |
|---|---|---|
| Pannello amministrativo, API e contenuti locali (Ingress). **Solo LAN o Ingress.** | `8099` | `8100` |
| Player TV protetto da login | `8101` | `8102` |
| Pannello con login per l'accesso da Internet | `8103` | `8104` |

## Comandi

Servono Python 3.13+ (la CI usa 3.13) e Node (solo per il controllo della sintassi JS). Il backend usa solo la libreria standard. `websocket-client` è opzionale in locale ed è installato nell'immagine Docker.

```bash
# Test (stessi della CI)
python -m unittest discover -s tests -v

# Un singolo test
python -m unittest tests.test_server.CarellasServerTest.test_state_and_ingress_path

# Compilazione del backend
python -m py_compile carellas_media_ads/app/server.py

# Add-on in locale con Sonos e TV virtuali (dati di esempio al primo avvio)
python dev/run_local.py                 # stabile: pannello :8099, simulatore :8098
python dev/run_local.py --addon beta    # beta: pannello :8100, simulatore :8097
python dev/run_local.py --reset         # riparte da zero con i dati di esempio
```

Usa il simulatore per provare ogni modifica all'interfaccia, agli spot o alle TV: la sua pagina mostra ogni comando che l'add-on manda a Home Assistant e permette di simulare musica avviata dall'app Sonos, casse scollegate e gruppi. Stabile e beta possono girare insieme (porte diverse), utile per provare **Esporta/Importa impostazioni**. Su Windows usa `py` al posto di `python`.

La CI controlla anche la sintassi del JavaScript inline di `index.html`: estrae i blocchi `<script>` ed esegue `node --check`. Dopo aver modificato `index.html`, verifica che lo script resti valido.

I test caricano `server.py` tramite `importlib`, usano directory temporanee con `CARELLAS_DATA_DIR` / `CARELLAS_MEDIA_DIR` e sostituiscono `app.ha.states`, `app.ha.config` e `app.ha.service` con dei finti. Non serve un Home Assistant reale. I nuovi test devono seguire lo stesso schema.

## Convenzioni

- **Lingua:** codice in inglese; log, messaggi utente, commenti, commit e README in **italiano**.
- **Traduzioni IT/DE:** il pannello è scritto in italiano e tradotto in tedesco a runtime tramite la mappa `itDe` / la funzione `deText()` in `index.html`. Ogni nuovo testo visibile deve avere la sua traduzione tedesca.
- **Niente dipendenze nuove** se non indispensabili: il server è volutamente in libreria standard più FFmpeg. Se ne aggiungi una, va installata nel `Dockerfile`.
- **File unici:** `server.py` e `index.html` sono monolitici per scelta. Non dividerli in moduli senza una richiesta esplicita.
- **Stabile e beta sono separati:** le novità si sviluppano nella beta; nella stabile arrivano solo con un passaggio esplicito (vedi sotto). Non modificare la stabile a mano senza una richiesta.
- Le impostazioni regolabili usano variabili d'ambiente `CARELLAS_*` con valore predefinito in testa a `server.py`.

## Rilascio di una nuova versione (stabile)

Seguire lo schema dei commit esistenti:

1. Aumentare `version` in `carellas_media_ads/config.yaml` (es. `0.4.47` → `0.4.48`). Home Assistant propone l'aggiornamento solo se la versione cambia.
2. Aggiungere in cima al `README.md` una sezione `## Novità stabile X.Y.Z` con punti brevi in italiano, rivolti all'utente finale.
3. Se cambia la generazione dei video IPTV, aumentare `IPTVEngine.BUILD_FORMAT_VERSION` in modo che i canali esistenti vengano rigenerati.
4. Messaggi di commit in italiano all'imperativo, ad esempio `Versione 0.4.48: <cosa cambia>` o `Correggi ...`.

## Passaggio della beta sulla stabile

Solo su richiesta esplicita:

1. Copiare i file di `carellas_media_ads_beta/app/` in `carellas_media_ads/app/` (la stabile tiene `bundled_media/`).
2. Allineare il `Dockerfile` della stabile ai pacchetti della beta, lasciando le variabili `CARELLAS_*_PORT` della stabile.
3. Versione stabile senza `-beta` in `config.yaml` e sezione `## Novità stabile` nel README.
4. `python -m unittest discover -s tests`: gli stessi test girano su beta e stabile.

Le impostazioni non passano da sole (ogni add-on ha i suoi dati): nella beta **Impostazioni → Copia delle impostazioni → Esporta**, poi nella stabile **Importa**. L'importazione adatta gli indirizzi locali alle porte della stabile e rigenera i canali TV.

## Attenzione

- **Sonos è la parte più delicata.** Spot, raggruppamento, ripristino della musica, dissolvenze e volumi hanno molti casi limite (vedi `docs/COLLAUDO_*.md`). Ogni modifica a `play_audio`, `restore_sonos_playback`, `fade_sonos` o allo `Scheduler` deve avere test.
- **Sicurezza:** non esporre endpoint amministrativi sulla porta 8101. Le password del Player sono salvate con `password_hash` (PBKDF2) e confrontate con `password_matches`. Non salvarle mai in chiaro.
- I file caricati passano da `safe_name()` / `safe_channel_id()`. Usali sempre per costruire percorsi a partire da input dell'utente.
- Non modificare a mano i media in `bundled_media/` né `carellas-beta-code.zip`: sono generati o pubblicati dai workflow in `.github/workflows/`.
- I test non dimostrano il funzionamento sull'impianto reale: quando una modifica tocca Sonos o le TV, segnalalo nel resoconto come **da verificare sull'impianto**.
