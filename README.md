# Clima Smart 1.1.0
Gestione multizona per Home Assistant con priorità opzionale a [VMC Smart 3.9.0](https://github.com/post43/ha-vmc-smart). Comandi locali disabilitati al primo avvio. Test eseguiti su dispositivi simulati.

[Apri in HACS](https://my.home-assistant.io/redirect/hacs_repository/?owner=post43&repository=ha-clima-smart&category=integration)

## Energy Manager · Clima Smart 1.0.0 e Card 1.8.0

Dopo l’aggiornamento la coda avanzata è disattivata. In **Impostazioni → Dispositivi e servizi → Clima Smart → Configura** abilita Energy Manager per ciascuna zona da includere, compresa quella coordinata con la VMC. Mantieni attivi i comandi locali per le zone gestite. Puoi escludere una zona togliendo la spunta. Le regole di potenza già configurate rimangono valide.

- **Coda**. Fra le richieste automatiche compatibili viene autorizzato un solo avvio per volta. VMC Smart ha precedenza. Seguono le priorità numeriche (1 è la massima) e, a parità, la distanza dalla temperatura desiderata. I dual devono avere lo stesso gruppo, i mono il campo vuoto. La VMC conserva il controllo esclusivo finché non lo rilascia.
- **Intervallo**. Sono previsti 60 secondi fra le partenze, regolabili da 30 a 600. Vale l’intervallo più lungo delle zone partecipanti. Anche un passaggio da spento ad acceso rilevato sul dispositivo fa ripartire l’attesa. I comandi diretti di avvio rispettano potenza e intervallo. Gli arresti espliciti restano immediati.
- **Senza misuratore**. Lascia limite e margine a zero per usare solo la coda. Per gestire i watt associa lo stesso sensore della potenza totale in W o kW, limite e margine a ogni zona del sito. Indica per ciascuno split la potenza elettrica prevista, evitando di duplicare il consumo del dual. Con limiti diversi si usano il limite più basso e il margine più alto per quel contatore.
- **Disponibilità**. Dal limite si sottraggono potenza misurata, margine e potenza prenotata dagli avvii. La prenotazione dura fino a una lettura riportata almeno 15 secondi dopo la partenza, per un massimo di 180 secondi. Se il limite è configurato ma il dato manca o è fermo da oltre cinque minuti, gli avvii gestiti da spento vengono rinviati. La frequenza e l’attendibilità del sensore influiscono sul risultato.
- **Riduzione carico**. Sopra il limite si richiede l’arresto delle zone automatiche locali meno prioritarie, rispettando i tempi di protezione. Dopo l’arresto per eccesso si attende almeno cinque minuti per riavviare la zona. La VMC riceve indicazioni per rinviare nuovi avvii. Clima Smart non forza lo spegnimento dell’ambulatorio controllato dalla VMC.
- **Card**. Apri Energy Manager sotto il riepilogo della sede per vedere le zone partecipanti, la coda e il motivo delle attese. Il controllo è software, non garantisce un tetto istantaneo e non governa i comandi esterni delle app dei produttori.

## Gemello termico · Clima Smart 0.9.0 e Card 1.7.0

Apri **Gemello termico** sulla scheda di un ambiente. Il modello elabora dati locali ed è attivo per impostazione predefinita. Puoi disattivarlo in Configura per la singola zona. Non invia comandi, non modifica l’anticipo esistente e non richiede chiamate meteo aggiuntive.

- La stima a 30 e 60 minuti simula lo split spento. Utilizza la mediana delle variazioni in intervalli simili fra gli ultimi 48 periodi di mezz’ora, con almeno tre esempi. Con meteo disponibile può usare anche la dispersione appresa. Configura facoltativamente una sonda in °C di una stanza adiacente per confrontare condizioni simili. Il gruppo dual indica la macchina condivisa, non la vicinanza fisica.
- L’errore medio assoluto confronta le previsioni a 30 minuti con le temperature successive, solo a split rimasto spento. Appare da tre verifiche, sulle ultime 24. Le osservazioni interrotte, le finestre aperte rilevate e le variazioni superiori a 3 °C in mezz’ora interrompono la verifica. La proiezione a 60 minuti è meno certa.
- Caldo e freddo usano separatamente le velocità mediane già apprese. Con un misuratore di potenza dedicato al singolo split si può leggere anche la variazione osservata per kWh durante intervalli di 15 minuti. Il dato dipende dal locale e dalle condizioni di utilizzo e non misura il COP.
- Se il prossimo ingresso in fascia è entro un’ora e sono disponibili programma, anticipo abilitato, modello e condizioni di presenza, la card può mostrare un avvio teorico per raggiungere il comfort. Si tratta di una simulazione. La regolazione effettiva continua a rispettare VMC Smart, modalità, potenza, priorità e protezioni.
- Disattivando il gemello si sospendono le nuove osservazioni dedicate e si nasconde il pannello. Gli aggregati restano nella memoria locale persistente di Clima Smart. La diagnostica volatile resta separata e opzionale.

## Diagnostica della sede

Clima Smart 0.8.0 raccoglie gli eventi in RAM. In Clima Smart Card 1.6.0 apri **Diagnostica** in alto con un account amministratore e attiva **Diagnostica sede**. Il comando è generale e parte spento a ogni riavvio. Chiudendo il pannello interrompi la visualizzazione in diretta. Portando l’interruttore su OFF, dopo conferma, interrompi la raccolta e cancelli gli eventi di tutte le zone. Anche il riavvio e la rimozione dell’ultima zona svuotano lo storico.

Il registro conserva gli ultimi 200 eventi complessivi, con i più recenti in alto. Mostra le richieste di comando locali e, con VMC Smart 3.15.0, quelle della VMC. Separa i tentativi dai cambi di stato osservati. Riporta le variazioni di modalità, obiettivo, temperatura, attività e stato della regolazione. Usa le entità disponibili per potenza, energia, compressore e dati TCL del dispositivo. Nessun sondaggio cloud aggiuntivo. Uno stato riportato dal cloud non dimostra l’avvio fisico del compressore.

Le segnalazioni evidenziano passaggi da spento ad acceso nello stesso gruppo entro 5 secondi, oppure tre avvii a intervalli simili da 5 minuti a 2 ore con tolleranza di 60 secondi. Sono indizi e non modificano la regolazione. L’orario è quello del browser.

## Termostato per ambiente · Clima Smart 0.7.0 e Card 1.5.0

Nella scheda della zona apri **Termostato**. Imposta i limiti prima di scegliere la regolazione. Tocca i gradi per aprire il controllo di Home Assistant. Serve una zona locale abilitata. Con VMC Smart al comando usa la card VMC. Quando rilasci esplicitamente lo split dalla VMC, Clima Smart riprende la propria configurazione.

- **Standard** conserva le regole precedenti e disattiva il nuovo termostato.
- **Termostato stagionale** usa il limite pertinente alla stagione.
- **Auto caldo/freddo** sceglie in base alla temperatura. Con limiti 21–26 °C e isteresi 0,5 °C avvia a 20,5 °C o meno oppure a 26,5 °C o più. Si ferma al rientro a 21 o 26 °C. Prima di invertire il ciclo attende almeno dieci minuti dallo spegnimento osservato. Auto split resta il comando nativo del dispositivo.

Con i due termostati, nei profili Automatica e Programmata con orario collegato, fuori fascia valgono le soglie ridotte (inizialmente 19–29 °C, estese se necessario). Lo split può quindi accendersi anche fuori orario. La presenza, le finestre, le protezioni di potenza e l’anticipo appreso continuano a intervenire. Il profilo Eco amplia di 2 °C per lato i limiti ordinari. I comandi espliciti, Manuale e Spento hanno precedenza. Nei profili termostatici i tasti + e − modificano il limite indicato, anche dopo un riavvio.

Assegna lo stesso gruppo alle unità dello stesso dual e lascia vuoto il gruppo dei mono. Un secondo split in modalità incompatibile blocca l’avvio. Se il gruppo ha una sola zona, i nuovi termostati attendono la configurazione della seconda. Mantieni attiva la zona Clima Smart collegata alla VMC per il coordinamento.

## Comandi diretti · 0.6.2

In una zona locale abilitata, la scelta esplicita di Caldo o Freddo invia la modalità allo split senza il ritardo ordinario e il profilo termostatico continua a regolare. Auto split, Ventilazione e Deumidifica sono comandi nativi che lasciano il profilo Manuale. Automatica ripristina la regolazione di Clima Smart. Per una temperatura compatibile a split acceso il comando parte subito. Con split spento rimane un obiettivo locale per la prossima richiesta. Il profilo Spento va prima abbandonato. Un avvio dopo un arresto appena osservato rispetta la protezione di zona. In caso di blocco del dual, finestra, potenza o tutela VMC non vengono forzati comandi. L'ambulatorio sotto VMC continua a usare le sue regole e i suoi tempi. Test con python3 test_direct.py.

## Stima di attività · 0.6.0

Usa Clima Smart Card 1.3.0. Il sensore Stato clima espone activity, activity_source, activity_reason, split_target e trend_c_per_hour. La stima serve solo alla visualizzazione. Le regole di controllo e la priorità VMC restano invariate.

Il segnale hvac_action ha precedenza quando disponibile. Altrimenti la stima usa il setpoint dello split, la temperatura ambiente, la modalità, l’eventuale unità abbinata e il livello impostato della ventola. In mancanza di setpoint singolo può usare l’obiettivo gestito, salvo modalità a doppia soglia. Dopo almeno quattro minuti di campioni regolari considera la tendenza degli ultimi dieci minuti, corretta con la deriva e le velocità apprese quando disponibili. Entro 0,3 °C segnala l’obiettivo raggiunto. Una temperatura stabile vicina al setpoint può indicare mantenimento. La stima può sbagliare, in particolare in Auto o in presenza di altre fonti di calore.

In Configura, facoltativamente seleziona Potenza del singolo split e una soglia in watt superiore al consumo di sola ventilazione. Con zero il valore è solo informativo. Non usare il misuratore della sede o dell’intero dual. Le letture associate a più split o usate come misura generale vengono scartate. Il compressore resta indicato come n.d. se manca il suo sensore dedicato.

## Novità 0.5.0

**Auto dello split** e profilo **Automatica** sono distinti. Nelle zone con automazione abilitata, la nuova opzione Regola anche gli split in Auto è attiva per impostazione predefinita. Il regolatore può passare da Auto a caldo o freddo secondo la stagione e la richiesta, oppure spegnere la zona se non serve. Per mantenere Auto nativa, disabilita l’opzione. Manuale, sola osservazione, modalità dry, fan_only e heat_cool restano protette. VMC Smart 3.9.0 riceve la richiesta soltanto con coordinamento attivo. Applica anche i propri consensi, tempi e fasce. Le capacità della macchina sono esposte in capabilities. Se un altro split dello stesso gruppo è in Auto la direzione è incerta e il cambio viene sospeso. Identifica i gruppi fisici prima di abilitare le zone.

**Meteo e dispersione**. Seleziona un’entità weather locale in °C con previsioni orarie. Le zone condividono una richiesta ogni 30 minuti. Con split spento e finestra chiusa se configurata si osserva la deriva per 30–90 minuti con differenza interno/esterno di almeno 4 °C. Dopo tre intervalli la mediana delle ultime 24 osservazioni fornisce una stima della variazione in °C/h. Non misura la dispersione in watt. Con anticipo attivo, la variazione esterna prevista intorno all’ora successiva può correggere il tempo di preparazione fino al 20% in entrambe le direzioni, rispettando il limite configurato. Senza previsioni resta la stima base.

**Clima Smart Card 1.2.0**. Il livello ventola è quello impostato. Per lo stato del compressore seleziona un sensore binario dedicato, altrimenti il valore rimane indisponibile. Le informazioni del compressore non sono dedotte dalla semplice accensione.

## Regolazione adattiva e scheda animata
Il quadrante mostra la temperatura ambiente e un punto bianco per il setpoint (scala 16–30 °C). Arancio per caldo, azzurro per freddo. La ventola e i flussi si animano se lo split segnala attività tramite `hvac_action`. Se manca il segnale restano fermi. La scheda rispetta la preferenza di sistema per il movimento ridotto.

In **Configura** per ogni stanza trovi tre opzioni inizialmente disattivate. Con VMC Smart al comando sono sospese. La VMC conserva le sue fasce e regole.

- **Anticipo adattivo**. Scegli un massimo in minuti e associa un programma settimanale. Nei profili Automatica e Programmata, quando la fascia è chiusa viene letto il prossimo cambio di stato. Il riscaldamento o raffrescamento può partire entro il limite impostato se il modello prevede che sia ora di iniziare. In Automatica la presenza, se configurata, deve essere attiva. Usa Programmata per preparare un ambiente ancora vuoto. Un contatto finestra configurato deve risultare chiuso. L'avvio resta soggetto ai vincoli di potenza, gruppo e temporizzazione.
- **Eco dopo assenza**. In Automatica con un sensore di presenza e fascia attiva, un valore positivo mantiene l'obiettivo durante il ritardo, poi lo riduce di 2 °C in inverno o lo alza di 2 °C in estate. Il ritorno ripristina il valore precedente. Con zero resta lo spegnimento per assenza.
- **Suggerimenti**. Nelle modalità locali di comfort registra l’ultima modifica del setpoint per giorno e fascia di due ore. Distingue feriali, fine settimana, caldo e freddo. Propone il valore ripetuto in almeno tre giorni e con maggioranza fra gli ultimi sette giorni osservati entro otto settimane. Occorre toccare il pulsante per applicarlo.

### Cosa impara ogni zona
Il modello usa la mediana delle ultime 18 velocità di variazione per stagione. Serve un minimo di tre intervalli validi di 10–40 minuti con una variazione utile di almeno 0,35 °C. Un’interruzione dei dati superiore a 90 secondi o una finestra aperta azzera il solo intervallo in corso. Se manca il segnale di attività usa la modalità caldo/freddo e la variazione misurata. La stima in minuti è indicativa e non considera meteo o apporti esterni. I dati sono locali, distinti per zona e ripartono cambiando split o sensore di temperatura. Rimuovere la voce elimina la memoria della zona.

Esegui `python3 test_learning.py` per simulare l'apprendimento e la gestione delle assenze.

## Installazione
1. Esegui un backup. Se usi VMC Smart aggiorna alla 3.9.0 prima di abilitare l’automazione condivisa. Mantieni la configurazione esistente.
2. In HACS → ⋮ → Repository personalizzati aggiungi `https://github.com/post43/ha-clima-smart` come **Integrazione**. Scarica Clima Smart e riavvia Home Assistant. Per l'installazione manuale copia solo `custom_components/clima_smart` nella cartella `/config/custom_components/`.
3. In Impostazioni → Dispositivi e servizi → Aggiungi integrazione seleziona Clima Smart. Ripeti per ogni split. Usa Configura per cambiare le associazioni. Seleziona lo stesso identificativo della VMC e attiva **Richiedi VMC** per l'ambulatorio.
4. Installa [Clima Smart Card](https://github.com/post43/clima-smart-card) separatamente da HACS come Dashboard. Segui le istruzioni nel repository della card per sostituire la risorsa integrata senza duplicati. Il vecchio YAML rimane supportato.

```yaml
type: custom:clima-smart-card
```

La scheda mostra tutte le zone senza elencare manualmente gli ID. Con la versione precedente modifica l’URL della risorsa esistente e ricarica la pagina. Evita di registrare due versioni.

## Comandi della scheda
- Configura una voce per ogni split in Clima Smart. Le altre entità climate visibili compaiono in fondo in sola lettura. Usa il campo facoltativo YAML `exclude` con una lista di ID per omettere termostati non associati.
- Scegli Caldo o Freddo per regolare con la stagione indicata. Il compressore si avvia solo se necessario. Spento mantiene la richiesta di spegnimento finché cambi profilo. Manuale sospende i comandi.
- I tasti + e − modificano l’obiettivo. Con VMC attiva regolano il suo obiettivo stagionale se hai abilitato l’inoltro. Le zone in monitoraggio o in attesa restano protette.
- Auto, Eco e Spegni chiedono conferma con l’elenco delle stanze. Sostituiscono anche i profili Manuale delle zone locali abilitate. Escludono VMC, monitoraggio e split indisponibili. I comandi partono in sequenza rispettando gli intervalli. Il contatore indica la modalità dello split, non il funzionamento del compressore.
- Test logico della scheda con `node tests/card.test.cjs`. Il test facoltativo `python tests/card_test.py` richiede Playwright e il relativo Chromium.

## Prima prova
Lascia disabilitata l'automazione locale. Controlla gli attributi owner, split e vmc di Stato clima. Con Controllo split VMC attivo deve apparire VMC Smart anche fuori fascia. Con VMC Smart 3.9.0, spegni Controllo split per cedere la gestione. Se era già spento invoca switch.turn_off sul relativo interruttore da Strumenti per sviluppatori → Azioni. La cessione esplicita evita di scambiare un reset per una scelta dell'utente. In caso di errore o assenza della VMC associata attendi la risoluzione. La sospensione non spegne lo split.
Verifica la transizione entro 15 secondi e riattiva il controllo VMC. Solo dopo le verifiche abilita l'automazione della zona. Questa autorizza anche l'inoltro del setpoint stagionale VMC e i consigli alla VMC. L'obiettivo effettivo della VMC può variare in fascia ridotta. La VMC conserva le sue regole sui permessi di avvio e arresto e può considerare manuale uno split già acceso al passaggio.
## Zone e potenza
Per due dual e due mono, se confermati, configura sei zone. Assegna D1 alle prime due unità interne dello stesso dual, D2 alle altre due e lascia vuoto il gruppo dei mono. Verifica l'abbinamento fisico. Configura tutte le zone prima di abilitare i comandi. Usa priorità 1 per l'ambulatorio. Il controllo dei conflitti considera solo le zone registrate e gli stati osservati. Non garantisce l'interblocco di comandi simultanei esterni.
Usa lo stesso sensore della potenza totale in W o kW e lo stesso limite su ogni zona. Indica la potenza stimata per singolo split senza duplicare quella dell'intero dual. Sotto carico si sospendono prima gli ambienti locali con numero di priorità più alto. La VMC può rinviare nuovi avvii, la ventilazione resta indipendente. I consigli scadono dopo 45 secondi. Il limite è software e non garantisce il rispetto della potenza istantanea. Il costo è il totale cumulativo del sensore kWh per la tariffa impostata.
## Profili locali
Automatica applica programma e presenza se associati. Programmata richiede un aiutante schedule. Presenza richiede un sensore binario. Comfort ignora entrambi, Eco modifica di 2 °C il target e Boost applica Comfort per 30 minuti poi torna ad Automatica. Finestra aperta richiede arresto nei profili automatici. Manuale sospende i comandi locali. La VMC mantiene sempre la precedenza. Usa sensori in °C, umidità in percentuale e contatti on per apertura o presenza. La stagione deriva dalla VMC, altrimenti maggio–settembre è estate. Isteresi ±0,5 °C. Il target locale temporaneo decade al cambio profilo, stagione, riavvio o ritorno alla VMC.
Intervallo fra comandi automatici locali della sede 30 secondi, salvo gli arresti espliciti descritti sotto. L'intervallo di zona si applica ai cambi modalità anche dopo l'avvio di Home Assistant. Il setpoint viene inviato dopo la conferma della modalità. Per una prova scegli una sola zona e verifica il comportamento del dispositivo prima di abilitare le altre.
## Verifiche e limiti
Esegui python3 test_clima.py e python3 test_handoff.py dalla cartella estratta. Sono simulazioni, non un test su Home Assistant Core. La comunicazione usa il runtime interno VMC 3.9.0. Questa beta non include planimetria, storico aggregato, deumidificazione coordinata. Per il free cooling restano operative le funzioni native VMC.


## 0.6.1 · Arresto e cambio profilo
Il profilo Spento invia subito la richiesta di spegnimento alle zone locali abilitate, anche durante l’intervallo fra comandi. Lo stesso vale per l’arresto intermedio necessario passando da caldo a freddo o viceversa. Rimangono le protezioni di riavvio, i blocchi di gruppo e la priorità VMC. Se la macchina non conferma entro 30 secondi puoi riprovare. Il tempo residuo indicato è aggiornato ad ogni ciclo di regolazione. Caldo e Freddo sono profili termostatici, quindi non impongono l’accensione quando l’obiettivo è già soddisfatto. Esegui python3 test_stop.py per verificare la sequenza simulata.

## Comfort e abitudini · 1.1.0

Nelle opzioni di ciascuna zona puoi attivare separatamente le tre funzioni. Apri **Comfort e abitudini** nella card 1.9.0. Nessuna nuova accensione automatica. La priorità VMC resta invariata.

- **Comfort percepito** attivo di default. Da 20 °C, con umidità valida, mostra il contributo del caldo umido secondo [Humidex](https://doi.org/10.1002/joc.7833). È una stima indicativa basata su aria e umidità, senza ventilazione, irraggiamento o abbigliamento. Con indice almeno 30 e umidità almeno 65% propone di valutare la deumidificazione. Sono soglie applicative.
- **Impara le presenze** disattivato di default. Associa un sensore binario di presenza. Per ogni mezz'ora servono 15 minuti di osservazione continua e almeno 5 minuti di presenza per segnarla occupata. Un'interruzione oltre 90 secondi azzera il conteggio parziale. Confronta lo stesso giorno della settimana nelle ultime otto settimane. Evidenzia la prima fascia abituale entro due ore con almeno 3 settimane osservate e presenza nel 75% o più dei casi. Non distingue le festività. Disattivare o sostituire il sensore cancella il profilo locale delle presenze. Lo storico di Home Assistant segue le impostazioni del registratore.
- **Suggerisci temperature** disattivato di default. Per caldo e freddo separati, considera le scelte sul target di zona nella stessa finestra di due ore. Precedenza allo stesso giorno della settimana, poi lunedì–venerdì o fine settimana. Almeno tre giorni concordi e maggioranza sulle ultime sette scelte giornaliere entro 56 giorni. Conferma con **Applica abitudine** quando disponibile.


## Opzioni split per profilo · 1.2.0

Con Clima Smart 1.2.0 e Clima Smart Card 1.10.0 apri la zona e scegli **Opzioni split per profilo** come amministratore. Ogni split ha impostazioni proprie per Automatica, Programmata, Presenza, Comfort, Eco, Boost, Caldo e Freddo. La scelta del profilo in questa finestra serve solo per modificarlo.

Ventola, alette verticali e orizzontali, preset e opzioni come Health dipendono dalle entità disponibili in Home Assistant per quel dispositivo. **Non modificare** lascia il valore attuale, anche se proviene dal profilo precedente. Evita preset che cambiano la temperatura se vuoi preservare il setpoint.

Il salvataggio non invia comandi diretti. Durante la regolazione in caldo o freddo, il gestore attivo invia al massimo una modifica per ciclo dopo la stabilizzazione del setpoint. Le impostazioni già inviate non vengono forzate a ogni lettura. VMC Smart mantiene la priorità quando controlla lo split. Nessun aggiornamento del firmware è richiesto.
