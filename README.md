# Clima Smart 0.3.0 · beta
Gestione multizona per Home Assistant con priorità opzionale a [VMC Smart 3.8.0](https://github.com/post43/ha-vmc-smart). Comandi locali disabilitati al primo avvio. Test eseguiti su dispositivi simulati.

[Apri in HACS](https://my.home-assistant.io/redirect/hacs_repository/?owner=post43&repository=ha-clima-smart&category=integration)

## Installazione
1. Esegui un backup. Se usi VMC Smart aggiorna alla 3.8.0 prima di abilitare l’automazione condivisa. Mantieni la configurazione esistente.
2. In HACS → ⋮ → Repository personalizzati aggiungi `https://github.com/post43/ha-clima-smart` come **Integrazione**. Scarica Clima Smart e riavvia Home Assistant. Per l'installazione manuale copia solo `custom_components/clima_smart` nella cartella `/config/custom_components/`.
3. In Impostazioni → Dispositivi e servizi → Aggiungi integrazione seleziona Clima Smart. Ripeti per ogni split. Usa Configura per cambiare le associazioni. Seleziona lo stesso identificativo della VMC e attiva **Richiedi VMC** per l'ambulatorio.
4. Nelle risorse delle plance aggiungi `/clima_smart/static/clima-smart.js?v=0.3.0` come modulo JavaScript. Se hai la vecchia risorsa /local/clima-smart.js sostituiscila. Ricarica il browser e inserisci una scheda Manuale.

```yaml
type: custom:clima-smart
```

La scheda mostra tutte le zone senza elencare manualmente gli ID. Con la versione precedente modifica l’URL della risorsa esistente e ricarica la pagina. Evita di registrare due versioni.

## Comandi della scheda
- Configura una voce per ogni split in Clima Smart. Le altre entità climate visibili compaiono in fondo in sola lettura. Usa il campo facoltativo YAML `exclude` con una lista di ID per omettere termostati non associati.
- Scegli Caldo o Freddo per regolare con la stagione indicata. Il compressore si avvia solo se necessario. Spento mantiene la richiesta di spegnimento finché cambi profilo. Manuale sospende i comandi.
- I tasti + e − modificano l’obiettivo. Con VMC attiva regolano il suo obiettivo stagionale se hai abilitato l’inoltro. Le zone in monitoraggio o in attesa restano protette.
- Auto, Eco e Spegni chiedono conferma con l’elenco delle stanze. Sostituiscono anche i profili Manuale delle zone locali abilitate. Escludono VMC, monitoraggio e split indisponibili. I comandi partono in sequenza rispettando gli intervalli. Il contatore indica la modalità dello split, non il funzionamento del compressore.
- Test logico della scheda con `node tests/card.test.cjs`. Il test facoltativo `python tests/card_test.py` richiede Playwright e il relativo Chromium.

## Prima prova
Lascia disabilitata l'automazione locale. Controlla gli attributi owner, split e vmc di Stato clima. Con Controllo split VMC attivo deve apparire VMC Smart anche fuori fascia. Con VMC Smart 3.8.0, spegni Controllo split per cedere la gestione. Se era già spento invoca switch.turn_off sul relativo interruttore da Strumenti per sviluppatori → Azioni. La cessione esplicita evita di scambiare un reset per una scelta dell'utente. In caso di errore o assenza della VMC associata attendi la risoluzione. La sospensione non spegne lo split.
Verifica la transizione entro 15 secondi e riattiva il controllo VMC. Solo dopo le verifiche abilita l'automazione della zona. Questa autorizza anche l'inoltro del setpoint stagionale VMC e i consigli alla VMC. L'obiettivo effettivo della VMC può variare in fascia ridotta. La VMC conserva le sue regole sui permessi di avvio e arresto e può considerare manuale uno split già acceso al passaggio.
## Zone e potenza
Per due dual e due mono, se confermati, configura sei zone. Assegna D1 alle prime due unità interne dello stesso dual, D2 alle altre due e lascia vuoto il gruppo dei mono. Verifica l'abbinamento fisico. Configura tutte le zone prima di abilitare i comandi. Usa priorità 1 per l'ambulatorio. Il controllo dei conflitti considera solo le zone registrate e gli stati osservati. Non garantisce l'interblocco di comandi simultanei esterni.
Usa lo stesso sensore della potenza totale in W o kW e lo stesso limite su ogni zona. Indica la potenza stimata per singolo split senza duplicare quella dell'intero dual. Sotto carico si sospendono prima gli ambienti locali con numero di priorità più alto. La VMC può rinviare nuovi avvii, la ventilazione resta indipendente. I consigli scadono dopo 45 secondi. Il limite è software e non garantisce il rispetto della potenza istantanea. Il costo è il totale cumulativo del sensore kWh per la tariffa impostata.
## Profili locali
Automatica applica programma e presenza se associati. Programmata richiede un aiutante schedule. Presenza richiede un sensore binario. Comfort ignora entrambi, Eco modifica di 2 °C il target e Boost applica Comfort per 30 minuti poi torna ad Automatica. Finestra aperta richiede arresto nei profili automatici. Manuale sospende i comandi locali. La VMC mantiene sempre la precedenza. Usa sensori in °C, umidità in percentuale e contatti on per apertura o presenza. La stagione deriva dalla VMC, altrimenti maggio–settembre è estate. Isteresi ±0,5 °C. Il target locale temporaneo decade al cambio profilo, stagione, riavvio o ritorno alla VMC.
Intervallo fra comandi locali della sede 30 secondi. L'intervallo di zona si applica ai cambi modalità anche dopo l'avvio di Home Assistant. Il setpoint viene inviato dopo la conferma della modalità. Per una prova scegli una sola zona e verifica il comportamento del dispositivo prima di abilitare le altre.
## Verifiche e limiti
Esegui python3 test_clima.py e python3 test_handoff.py dalla cartella estratta. Sono simulazioni, non un test su Home Assistant Core. La comunicazione usa il runtime interno VMC 3.8.0. Questa beta non include planimetria, apprendimento predittivo, storico aggregato, deumidificazione coordinata. Per il free cooling restano operative le funzioni native VMC.
