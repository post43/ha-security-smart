# Security Smart G30 · 0.26.0

## 0.26.0

**Notifiche** consente di aggiungere o rimuovere un avviso per coppia telefono ed evento. All’aggiornamento la lista è vuota. Nessuna prova viene inviata automaticamente. Per provare un telefono selezionalo e conferma **Invia prova standard**. Lo storico indica se la chiamata è stata accettata da Home Assistant, senza attestare la consegna.

- Scegli allarme G30, antincendio, allarme locale da accesso o movimento, cambio modalità, inserimento bloccato dai sensori, dispositivo senza dati, batteria o anomalia del rilevatore. Per i gruppi locali conta la prima sorgente. In Prova non si inviano notifiche di intrusione.
- La fascia usa l’ora locale di Home Assistant, con inizio incluso e fine esclusa. Orari uguali coprono 24 ore. L’intervallo minimo è per telefono, sorgente ed evento e riparte al riavvio. Gli eventi filtrati non sono accodati. Gli avvisi antincendio sono sempre senza filtri orari o ripetizioni, sul passaggio osservato da inattivo ad attivo. Gli avvisi iOS standard, passivi o critici dipendono dai permessi del telefono. Critico usa il suono predefinito al massimo volume.
- Le impostazioni precedenti in Profili e Regole rimangono indipendenti e possono inviare anche fuori fascia. Per lo stesso telefono l’avviso locale già configurato ha precedenza. Per G30 e antincendio il nuovo invio sostituisce quello di Profili quando selezionato e ammesso. La foto facoltativa è un secondo messaggio solo se la regola locale attiva produce già uno scatto. Verifica destinatari e privacy prima di abilitare immagini.
- **Supervisione** riepiloga gli inserimenti settimanali attivi gestiti da Profili, gli esiti e le anomalie. La scansione avviene ogni 30 secondi. Il primo avviso di indisponibilità richiede cinque minuti continuativi. Per i rilevatori si controllano guasti, connessione, manomissione e batteria scarica o al 20% o meno, se esposti. Un’anomalia persistente viene segnalata una volta fino al rientro o riavvio. Le notifiche non sostituiscono gli avvisi dei dispositivi.
- Riavvia Core dopo l’aggiornamento e ricarica la plancia.

## 0.25.0

**Antincendio** mostra gli ingressi selezionati per fumo, CO, gas e calore anche con G30 disinserita. Per ogni ingresso indica ambiente, stato e ultimo allarme osservato, con gli ultimi 20 eventi del registro condiviso. Il conteggio riguarda ingressi, anche quando più ingressi appartengono allo stesso dispositivo.

- Batteria, segnale, connessione, guasto e manomissione sono letti dalle entità diagnostiche abilitate e visibili dello stesso dispositivo, se esposte con classi standard. Nessuna soglia arbitraria sulla percentuale. Se manca la diagnostica, la scheda lo indica.
- La perdita di dati viene distinta dal rientro. Un allarme già presente all’avvio è visibile nello stato corrente. Se torna il collegamento con allarme attivo, il registro indica il ripristino dei dati. Nessun nuovo invio alla riconnessione.
- Le notifiche Companion mantengono il destinatario di Profili e scattano solo al passaggio osservato da inattivo ad attivo. Nessuna modifica alle sirene o alle regole intrusione. La plancia è un supporto informativo e dipende dai dati ricevuti.
- Dopo l’aggiornamento riavvia Core e ricarica la plancia.

## 0.24.0

**Zone** raggruppa contatti, movimento, telecamere e numeri radio verificati. In Zone scegli **Crea zona**, assegna un nome e seleziona le sorgenti. Puoi cambiare o eliminare il gruppo senza scollegare periferiche dalla G30. Per rimuovere una periferica da Sensori scollegala prima dalla zona.

- Ogni numero G30 appartiene a una sola zona logica. Usa il numero segnalato dalla centrale, mai il seriale. Per ora la memoria RF mostra solo quando il Registro ha osservato un aggiornamento. Non dimostra lo stato attuale e non attiva azioni né conferme.
- Regole e Registro mostrano le associazioni correnti, anche per lo storico. Le regole restano per singola entità. Per la conferma tra due sensori HA usa il gruppo in Regole. Le telecamere associate non scattano foto automaticamente.
- **Diagnostica → Numeri G30** conserva i nomi tecnici per Profili. I controlli prima dell’inserimento e le associazioni foto esistenti rimangono separati. Nessuna migrazione automatica.

## Prossime versioni

- 1.0 · Consolidamento, sicurezza e interfaccia definitiva

## 0.23.0

In **Regole → Azioni** puoi scegliere una telecamera, una luce e una sirena per ciascun allarme locale. Tutte le nuove opzioni sono facoltative. Le regole in Prova non scattano foto e non inviano comandi.

- **Foto** richiede una camera selezionata, camera.snapshot e la cartella media locale scrivibile. Lo scatto avviene dopo il rilevamento. Il Registro indica la sorgente. La foto è salvata nei media locali accessibili agli utenti autorizzati. Se hai configurato la notifica per la regola, lo scatto genera un secondo avviso con immagine. L'app deve poter raggiungere Home Assistant. La pulizia oraria elimina le foto del componente più vecchie di 24 ore. Copie su telefono e backup possono permanere. Evita inquadrature di persone e aree sensibili.
- **Sirena Imou con timer locale** richiede un'entità siren Imou selezionata con accensione e spegnimento ma senza durata nativa. Scegli 1–120 secondi. Se disponibile, preferisci la durata nativa. Nessuna attivazione SOS della centrale.
- **Luce** può servire da illuminatore per 1–300 secondi. Zero mantiene la luce accesa. La luce di preallarme rimane accesa. I timer locali si avviano solo su entità spente. Evita il controllo simultaneo delle stesse uscite da altre automazioni.
- **Limiti**. Al disinserimento viene richiesto lo stop anticipato. In caso di interruzione di Core, rete o cloud lo spegnimento può tardare o fallire. Al riavvio il componente ritenta lo stop per le attivazioni registrate negli ultimi 15 minuti. Controlla il dispositivo sul posto prima dell'uso operativo.
- **Video** mostra stato e ultimo cambio dei sensori binari selezionati. Un nome che suggerisce il rilevamento persona è un indizio, da verificare in Imou. Il componente non classifica autonomamente le immagini.

## 0.22.0

Nella plancia apri **Regole → Azioni**. Le destinazioni sono facoltative e vuote al primo aggiornamento. **Prova** e **Simula rilevazioni** non inviano comandi. In **Allarme locale** puoi configurare queste azioni.

- Preallarme abilitato → notifica mobile e accensione luce anche prima della conferma o della scadenza del ritardo di ingresso.
- Allarme → notifica mobile alternativa al destinatario di Profili, luce, sirena con durata da 1 a 120 secondi e avvio di uno script Home Assistant.
- La sirena deve essere selezionata in Sensori e dichiarare accensione, spegnimento e durata. Il disinserimento richiede lo stop anticipato delle sirene avviate dalla sessione corrente ancora nel periodo previsto. Il timer nativo del dispositivo resta necessario. Verifica fisicamente il comportamento prima di affidarti a una sirena.
- Le luci restano accese. Gli script possono interagire con altri impianti e proseguire dopo il disinserimento. Verifica le loro azioni prima di selezionarli.
- Nei gruppi le azioni devono coincidere. Ogni nuova rilevazione valida può ripetere le azioni. Il Registro riporta le richieste e gli errori, senza certificare l’esito fisico o la consegna sul telefono.

## 0.21.0

In **Regole** apri **Ritardi, conferma e pausa**. Le regole precedenti mantengono il comportamento originale. Tutti i tempi sono in secondi. Zero disattiva la funzione.

- **Uscita** ignora le nuove rilevazioni per 0–300 s dopo un inserimento osservato. Riavvio e riconnessione non iniziano una nuova franchigia.
- **Preallarme** aggiunge una voce nel registro alla prima rilevazione valida. Senza conferma o ritardo, l’esito segue subito.
- **Conferma** richiede due entità distinte nello stesso gruppo entro 1–300 s. Imposta lo stesso nome e le stesse opzioni su almeno due sensori. Scegli sorgenti fisiche indipendenti. Uno stesso dispositivo può esporre più entità. Un gruppo con meno di due sensori disponibili non può confermare.
- **Ingresso** attende 0–300 s dalla rilevazione o dalla conferma. Un cambio di modalità annulla l’attesa. La chiusura del contatto non la annulla.
- **Ignora ripetizioni** sospende altre rilevazioni della regola o del gruppo per 0–3600 s dopo l’esito.
- **Pausa locale** esclude temporaneamente la regola per 15 minuti fino a 24 ore. La scadenza viene salvata anche dopo un riavvio. La pausa non esclude zone radio della G30 né modifica gli avvisi antincendio.

La simulazione riepiloga la bozza. In Prova anche le conferme reali scrivono solo nel Registro. Modificare una regola azzera le attese del gruppo interessato. I timer di ingresso, uscita, conferma e filtro sono in memoria e si perdono quando Core o l’integrazione vengono riavviati. Dopo un’interruzione servono nuove rilevazioni. Le funzioni riguardano solo gli eventi locali di Security Smart.

## 0.20.0
In Regole scegli i contatti e i sensori binari di movimento da monitorare in Totale, Parziale o Notte. Le regole sono inizialmente disattivate. Simula rilevazioni mostra la configurazione senza salvarla. Prova salva le nuove rilevazioni nel Registro. Allarme locale pubblica anche l’evento Home Assistant `security_smart_intrusion` con entity, name, mode, time, kind e value. Le automazioni già in ascolto possono reagire. L’eventuale notifica usa il destinatario di Profili.

Serve un nuovo passaggio da off a on e una modalità G30 selezionata e disponibile. Un sensore già attivo al momento dell’inserimento non genera un evento retroattivo. Nessuna azione diretta su G30 e sirene. Nessun ritardo, raggruppamento o conferma multipla in questa versione. Prima di rimuovere un sensore seleziona Escluso e salva.

Integrazione sperimentale con comandi facoltativi per Home Assistant. Decodifica i messaggi Tuya di una centrale TUGARD G30. Una zona memorizzata può appartenere a un allarme passato.

## Sensori e Ambienti

La plancia conserva le selezioni esistenti. In **Sensori** scegli **In uso**, **Suggerite da aggiungere** o **Tutte le aggiungibili**. La ricerca considera nome, ID e ambiente. Sono ammessi binary_sensor, camera, sensor, siren, lock, image ed event presenti negli stati di Home Assistant. Le entità disabilitate vanno prima abilitate in Home Assistant.

Apri **Aggiungi** o **Gestisci**. Il nome e l’ambiente locali valgono in Security Smart. Lascia i campi vuoti per usare i dati di Home Assistant quando disponibili. Il ruolo è un criterio di organizzazione. **Ambienti** raggruppa i dispositivi selezionati anche senza una zona radio.

**Simula evento** mostra in locale gli effetti previsti di una rilevazione, inclusi i controlli configurati. Non esegue automazioni, notifiche, letture Tuya o prove della sirena. Non verifica la consegna degli avvisi. Le classificazioni manuali non cambiano la gestione antincendio. Aggiungere un sensore non programma la G30.

**Rimuovi da Security Smart** interrompe il monitoraggio locale e gli avvisi di questa integrazione per l’entità. Non cancella la cronologia né l’entità in Home Assistant. Rimuovi prima eventuali collegamenti indicati nella scheda. Puoi riaggiungere l’entità dal catalogo. I dispositivi radio nativi restano gestiti in Diagnostica.

## Inventario e registro passivo · 0.16.0

Dopo l’aggiornamento riavvia Core e ricarica la plancia.

In Radio G30, con centrale disinserita, seleziona Rilevatori e campanello. Premi Leggi conteggio, attendi la risposta e dopo almeno tre secondi premi Leggi elenco. L’elenco deve arrivare entro due minuti dal conteggio. Se la cache non cambia, verifica la ricezione e ripeti la sequenza. Non vengono proposte archiviazioni con conteggio zero, elenco parziale o risposte non valide. La completezza è verificata dal numero di ID distinti e dal conteggio osservato.

Controlla gli ID proposti prima di confermare. L’anteprima scade dopo due minuti e viene invalidata da nuove letture che modificano l’inventario. Le schede archiviate rimangono in Home Assistant con etichette, contatti e storico. Il ripristino locale è disponibile se il numero è libero. Se ricompare un numero archiviato, la nuova scheda resta separata dalla precedente. Nessuna modifica alle associazioni della centrale, alle zone configurate o ai profili.

Registro segue i cambi di modalità e le variazioni osservabili anche a centrale inserita. La lettura passiva consulta la cache di Home Assistant ogni due secondi per DP 32 e 39. Le variazioni DP 26 con zona e DP 101 provengono dai sensori messaggio. Nel primo minuto dopo una transizione verso inserimento o modalità inserita viene indicato il tempo trascorso. La coincidenza temporale non prova la causa. Messaggi identici o brevi possono mancare. Non viene aperta una connessione LAN di monitoraggio a centrale inserita.

## Analisi della risposta LAN · 0.15.0

Aggiorna anche la card, riavvia Core e ricarica la plancia. Usa Leggi riferimento e Confronta come indicato sotto. La diagnostica usa le stesse richieste della 0.14.0. Non invia comandi ai DP 23, 32, 33 o 39.

- DP 32 riporta lo stato generale normal o alarm. Non indica il contatto di una porta.
- DP 33 è un testo di sola lettura. Il confronto usa i byte UTF-8 senza dedurre il formato del contenuto. Assente, nullo e vuoto sono distinti.
- DP 38 confronta tutti i byte della risposta Base64 decodificata e convalidata. Le posizioni partono da zero. Nel dettaglio individuale i byte 4, 5, 6 e 7 corrispondono ad attributo, collegamento, stato e batteria. Il valore 255 non conferma alcuno stato. Per RF #0 si confronta il pacchetto di elenco che contiene la voce richiesta, quindi possono incidere anche altri rilevatori.
- DP 39 riporta un codice della periferica, senza prova che sia riferito al rilevatore selezionato. DP 23 riguarda la rete telefonica.

I dati accessori provengono dallo stato iniziale e dalle eventuali risposte successive della stessa interrogazione. La card mostra fino a 24 posizioni diverse per campo e la differenza di lunghezza. Variazioni di testo o di ordine possono spostare i byte senza indicare attività radio. Il riferimento usa impronte per posizione in memoria. I contenuti grezzi non vengono esposti dalla diagnostica.

## Confronto sensore · 0.14.0

Aggiorna integrazione e card, riavvia Core e ricarica la pagina. La prova richiede un amministratore, una G30 disinserita, il protocollo LAN 3.5 e un rilevatore già presente nell’inventario Radio G30.

1. In LAN G30 ferma l’eventuale ascolto e attendi qualche secondo. Inserisci l’IPv4 privato della centrale e scegli un rilevatore.
2. Con la porta ferma premi **Leggi riferimento**. Conferma la richiesta di dettaglio DP 38. Per RF #0 viene richiesto l’elenco e viene estratta solo la riga corrispondente.
3. Muovi la porta. Premi **Confronta** almeno tre secondi dopo la prima risposta ed entro dieci minuti, con lo stesso account, indirizzo e rilevatore. Ripeti il confronto dopo il movimento inverso. Un nuovo riferimento sostituisce il precedente.
4. La card mostra l’ultima lettura riuscita e il suo orario in **Diagnostica LAN**. Il confronto include stato, collegamento, batteria e attributo. Il valore 255 è assente. Le letture restano in memoria e non cambiano l’inventario o le associazioni.

Il comando LAN invia esclusivamente la richiesta DP 38 generata dal componente. Una risposta deve corrispondere a operazione, gruppo, numero e tipo del rilevatore. Il dispositivo potrebbe ignorare la richiesta o inviare uno stato memorizzato. Un timeout non prova che il sensore sia scollegato. Normale e Allarme non equivalgono automaticamente a porta chiusa e aperta.

Il monitor separato registra anche le variazioni di DP non classificati, indicando tipo e dimensione quando disponibili. Per i testi la dimensione è in byte UTF-8. Non vengono mostrati contenuti grezzi. Nessuna attribuzione automatica delle zone.

## Monitor radio LAN · 0.13.0

Dopo il riavvio apri LAN G30 da amministratore, indica l’IPv4 privato e il protocollo già verificati con Leggi stato LAN. Premi Avvia ascolto a centrale disinserita. La sessione continua anche se chiudi la pagina. Si ferma dopo 10 minuti, su richiesta, se la centrale lascia lo stato disinserito o se si verifica un errore. Durante la sessione il monitor occupa il canale delle letture manuali.

Il monitor richiede lo stato iniziale e poi ogni 30 secondi. Fra le letture riceve i messaggi sulla connessione persistente con heartbeat. Ricezione indica un messaggio acquisito in ascolto e può includere risposte ritardate. I campi mancanti nei messaggi parziali conservano il riferimento precedente. La cache Tuya può aggiornarsi in ritardo. Gli ultimi 80 gruppi di dati restano in memoria fino alla sessione successiva o al riavvio. I messaggi grezzi e le chiavi non sono mostrati.

Per verificare un contatto, annota gli orari di due aperture e chiusure dello stesso sensore, distanziate di almeno 10 secondi. Confronta gli eventi con gli orari prima di attribuire una zona. La sola variazione di un DP non identifica il sensore.

## Diagnostica da Core · 0.12.0
In LAN G30 inserisci gli IPv4 privati di centrale e router. A centrale disinserita, Diagnostica da Core esegue due ping per indirizzo e apre una connessione TCP sulla porta 6668 della sola centrale. Mostra la sorgente scelta dal sistema prima di eventuale NAT. Un timeout non dimostra che la porta sia chiusa. Attendi tre secondi prima di Leggi stato LAN per verificare separatamente il protocollo. Nessuna modifica alle rotte.

## LAN G30 · 0.11.0
Aggiorna l’integrazione da HACS e riavvia Home Assistant. Nel pannello amministrativo LAN G30 indica solo l’IPv4 privato della centrale. Leggi stato LAN usa TinyTuya 1.22.1 con la chiave già presente nella sessione Tuya di Home Assistant. Richiede la centrale disinserita e disponibile in Tuya. La lettura manuale non avvia il monitor. In automatico prova 3.3, 3.4 e 3.5 e si ferma alla prima risposta con DP.

Ripeti la lettura per confrontare due condizioni sullo stesso indirizzo e protocollo. Il riferimento è l’ultima risposta valida in memoria, condivisa tra amministratori fino al riavvio o alla ricarica. I DP 24, 36, 37 e 39 mostrano codici selezionati. Gli altri contenuti sono omessi. Una variazione non dimostra lo stato di una porta.

## Radio G30 · 0.9.0
Aggiorna anche la card. La categoria 3 è riservata ai tag RFID. Le schede in categoria 1 restano da verificare e possono essere classificate localmente. Il conteggio indica schede, anche preconfigurate. Usa Identifica sensore per confrontare le zone dopo due prove distinte. La guida non associa automaticamente i numeri RF.

Dopo il riavvio ricarica il browser. La card 0.9.0 mostra l’inventario in Zone RF. Nel pannello amministrativo apri Radio G30. La sola apertura mostra la cache, senza interrogare la centrale. Con la G30 disinserita puoi chiedere conteggio, elenco o dettaglio di un rilevatore o telecomando alla volta. Le richieste usano il collegamento Tuya già presente, richiedono la categoria mal e non sono inviate periodicamente. Leggi prima il conteggio e poi l’elenco. Ogni gruppo può contenere meno schede del totale. Usa il dettaglio per eventuali ID mancanti verificati. La disponibilità dipende dal modello e dall’SDK.

Il monitor osserva la cache locale ogni due secondi, senza invii alla centrale. Può perdere eventi brevi o identici. Durante le letture manuali registra le variazioni di sub_admin per 12 secondi dopo la richiesta. Una risposta identica al dato precedente è indistinguibile da un mancato aggiornamento. Le schede e le ultime 20 risposte per categoria restano salvate localmente tra i riavvii. Le schede includono anche letture passate e non provano che il sensore sia ancora associato. Verifica la corrispondenza fisica prima di importare. L’attributo zona è riportato come codice perché il profilo specifico della G30 differisce dalla tabella generica. La batteria è un indicatore, non una percentuale. Lo stato normale non prova la chiusura di una porta.

Modifica dati locali salva nome, ambiente e un contatto di apertura già selezionato nell’integrazione. Verifica nuovamente questi dati dopo una sostituzione fisica con lo stesso ID. Il collegamento è descrittivo e lascia invariati i profili.

Prepara importazione locale trasferisce il nome e il riferimento RF in una bozza della scheda Zone. Inserisci il numero di zona verificato e salva. Aggiungi eventuali sensori e telecamere nella scheda Profili. Il componente non cambia la programmazione radio.

Specifiche Tuya [richieste](https://developer.tuya.com/en/docs/iot/alarm-hosts?id=K9gf47ns0894x) e [risposte](https://developer.tuya.com/en/docs/iot/alarm-hosts?id=K9gf48r87hyjk). Test locale con `python3 test_dp38.py`.

## Apprendimento passivo 0.10.0

Il pannello confronta in memoria tutte le proprietà disponibili nella cache della centrale. Se il segnale di aggiornamento dell’integrazione Tuya è disponibile, registra anche segnalazioni ripetute. Una segnalazione può riguardare più proprietà e generare più righe. Le coincidenze temporali con un contatto non dimostrano l’origine del segnale. La prima lettura e il ritorno della cache dopo una disconnessione stabiliscono un riferimento. I valori grezzi aggiuntivi non vengono mostrati né salvati. Nessun comando alla centrale.

Aggiorna solo l'integrazione, riavvia Home Assistant e ricarica Security Smart. La card 0.9.0 mostra l’inventario in Zone RF.

1. Apri **Apprendimento** con la centrale disinserita. Controlla i contatti elencati e gli eventuali inserimenti programmati. La sessione non sospende la programmazione.
2. Avvia l'ascolto per 10 minuti. Osserva un contatto alla volta durante il normale utilizzo, separando le prove di almeno 25 secondi. Non provocare allarmi. La sessione condivisa tra amministratori si interrompe se la centrale lascia lo stato disinserito.
3. Il monitor legge in locale la cache Tuya ogni secondo. I messaggi di allarme e notifica possono provenire anche dai sensori configurati. Un dato assente, il primo campione e il primo valore dopo un'interruzione non producono eventi. Variazioni brevi o messaggi identici possono sfuggire. I valori numerici di sub_state, sub_class e sub_type non sono numeri di zona.
4. Per ogni nuovo messaggio con zona, attendi il confronto con le aperture nei 10 secondi precedenti e successivi. La coincidenza temporale è solo un indizio. Seleziona **Associa** dopo aver verificato il numero e inserisci nome, eventuale ambiente, sensore e camera. L'ambiente è parte dell'etichetta locale. Nessuna modifica alla programmazione della G30. Le zone esistenti si gestiscono da Zone e Profili.
5. Le ultime 200 variazioni restano in RAM per 30 minuti dopo lo stop, fino al riavvio o alla prossima sessione. Le associazioni salvate sono persistenti. Se cambiano solo i contatti Wi-Fi, non si può dedurre la zona radio. Consulta il Registro dopo gli eventi ordinari della centrale e aggiungi manualmente soltanto numeri verificati.

Prove locali con `python3 test_learning.py` e `node test_panel.cjs`.

## Novità 0.5.0

Aggiorna anche Security Smart Card, riavvia Home Assistant e ricarica la pagina. La migrazione conserva le opzioni precedenti. Nessuna pianificazione, fotocamera o notifica viene attivata durante l’aggiornamento.

1. In **Zone** assegna i nomi alle zone RF e salva.
2. In **Profili** associa sensori binari e una telecamera alle zone. Usa solo dispositivi già selezionati nella configurazione. Prima di rimuovere una zona o un dispositivo sciogli i collegamenti.
3. Crea un profilo con nome univoco e modalità supportata. Le zone selezionate aggiungono verifiche ai controlli standard. I sensori devono essere off. La selezione non cambia la programmazione radio e non esclude sensori dalla G30. Una zona solo radio non fornisce un controllo di apertura. I pulsanti standard restano disponibili con le sole verifiche standard.
4. Per gli inserimenti automatici abilita i comandi e imposta il PIN nelle opzioni. Scegli giorni e ora locale per profilo, attiva la casella e salva. Il consenso viene dato in fase di configurazione. All’orario stabilito il server richiede l’inserimento senza un nuovo PIN solo se la centrale è disinserita e pronta. Nessun recupero di orari persi o disinserimento automatico. Gli esiti delle richieste sono nel Registro. Verifica sempre lo stato effettivo. Disattivare i comandi sospende le pianificazioni e richiede di riabilitarle.
5. Le notifiche sono facoltative. Scegli un servizio mobile_app e salva per gli avvisi di allarme e rilevazione di fumo, CO, gas o calore da sensori selezionati. Per le immagini abilita esplicitamente la seconda opzione. Dopo l’avviso testuale si attende 26 secondi. Solo in caso di allarme persistente e singola zona candidata viene richiesta una foto alla camera associata. L’immagine mostra il momento successivo all’allarme. Nessun allegato per gli eventi antincendio. Sono necessari camera.snapshot, cartella media locale scrivibile e raggiungibilità di Home Assistant dall’app.
6. Gli scatti sono file JPEG nella cartella media locale autenticata, visibili anche a utenti con accesso ai media. Pulizia ogni ora dei file del componente più vecchi di 24 ore mentre è caricato. Se rimuovi il componente controlla i file rimasti. Le copie su telefono e backup sono indipendenti. Evita inquadrature di persone o aree sensibili.
7. In **Video** scegli Diretta su una telecamera selezionata e disponibile. La riproduzione usa picture-entity di Home Assistant. Con alcuni dispositivi è disponibile solo una foto. Chiudi la diretta o cambia sezione per rimuovere il lettore.

## Installazione con HACS
1. In HACS apri il menu ⋮ e scegli Repository personalizzati.
2. Inserisci `https://github.com/post43/ha-security-smart` con tipo **Integrazione**.
3. Cerca **Security Smart G30** e scarica il componente. In assenza di release scegli main.
4. Riavvia Home Assistant. Vai in **Impostazioni → Dispositivi e servizi → Aggiungi integrazione → Security Smart G30**.
5. Seleziona una centrale e verifica le periferiche suggerite. Rimuovi quelle di altri impianti. Assegna un nome a ogni zona con una riga come `01=Ingresso`. I due sensori sorgente sono facoltativi.
6. Apri **Security Smart** dalla barra laterale come amministratore. Per modificare la selezione usa **Configura** nella pagina dell'integrazione. Le nuove entità sono selezionabili dopo l'aggiunta a Home Assistant. La preselezione automatica avviene soltanto alla prima configurazione.

## Comandi opzionali e profili
Aggiornando da 0.2.0 riavvia e apri Configura. I comandi sono disabilitati inizialmente. Solo gli amministratori possono usare il pannello e le API Security Smart. Configura un PIN separato di 6–12 cifre e ripetilo. Viene memorizzato un verificatore con sale casuale. Per cambiarlo compila entrambi i campi, per sospendere i comandi disattiva la relativa opzione. Dopo cinque PIN errati in cinque minuti il componente limita i tentativi in memoria. Mantieni disponibile il telecomando. Usa HTTPS. Il PIN protegge solo questi comandi, le azioni native e l'app Tuya restano indipendenti. Le centrali con codice nativo richiesto vanno gestite con il loro pannello.

Per Totale, Parziale e Notte scegli i sensori binari da controllare prima di inserire. Tutti devono essere off. Liste vuote non impongono verifiche. La modalità Notte è mostrata solo se dichiarata. Questi controlli non modificano le zone fisiche, non generano allarmi successivi e non impediscono il disinserimento. Gli stati aggiornati dipendono dall'integrazione della centrale. Se manca conferma verifica il pannello fisico. Nessuna ripetizione automatica.

## Card Lovelace
Il tastierino è incluso nel pannello. Per aggiungerlo alle plance installa anche [Security Smart Card](https://github.com/post43/security-smart-card). La versione 0.9.0 del componente usa la card 0.9.0. Dopo gli aggiornamenti chiudi le vecchie schede e ricarica il browser.

## Aggiornamento dalla 0.1.x
Per conservare la modalità YAML lascia il package e non aggiungere la configurazione grafica. Per passare al pannello grafico salva il package, rimuovi soltanto il blocco sensor relativo alla piattaforma security_smart, riavvia e reinserisci le zone nel modulo. Puoi mantenere l'automazione del registro. Il pannello non richiede la scheda Lovelace. La vista Video mostra lo stato delle entità senza avviare lo streaming. La restrizione amministrativa riguarda il pannello, non i permessi delle singole entità.

## Alternativa YAML
Prima di installare, sostituisci gli ID di esempio nei due file in `examples/` con quelli della tua installazione. Il componente non richiede il file diagnostico. Non caricare diagnostiche o credenziali nelle issue.
## Installazione su Home Assistant OS
1. Fai un backup. Copia la directory security_smart da custom_components in /config/custom_components/ mantenendo manifest.json direttamente dentro security_smart.
2. Copia security_smart.yaml in /config/packages/. Se usi già i package, rispetta la directory e la modalità di inclusione esistenti. Per !include_dir_named rimuovi il livello aggiuntivo se presente, il file deve iniziare con sensor. Per !include_dir_merge_named racchiudi tutto sotto security_smart: indentando il contenuto. Se non hai configurato i package aggiungi a configuration.yaml
```yaml
homeassistant:
  packages: !include_dir_named packages
```
Se homeassistant esiste già aggiungi solo la riga packages sotto la chiave esistente. Controlla la configurazione prima del riavvio. Se il controllo fallisce ripristina le modifiche.
3. Riavvia e cerca sensor.g30_messaggio_allarme e sensor.g30_notifica in Strumenti per sviluppatori → Stati. Se gli ID differiscono adatta scheda.yaml. Aggiungi una scheda Manuale alla plancia e incolla scheda.yaml. La scheda contiene anche esempi di sensori opzionali. L'entità nativa della centrale può aprire i comandi standard di HA. Riserva la plancia a utenti autorizzati.
## Verifica senza generare allarmi
Attendi almeno 10 secondi dopo il caricamento di Tuya. Controlla diagnosi, zona e nome_zona. Verifica la corrispondenza fisica prima di modificare zones. Mantieni i numeri fra virgolette con due cifre. Riavvia dopo le modifiche.
La fonte automatica legge gli attributi del pannello e, se possibile, la cache privata dell'integrazione Tuya ufficiale ogni 10 secondi e ai cambi di stato. Nessuna interrogazione diretta del dispositivo. Xtend Tuya può mostrare dati non presenti nella cache ufficiale. Se il DP manca, imposta alarm_source o notification_source solo se disponi di un sensore che espone il rispettivo messaggio come stato, in Base64 UTF-16BE o testo. Non usare il file diagnostico come sorgente live. Non modificare i controlli Tuya.
L'evento security_smart_message_changed segnala variazioni del testo, non intrusioni. Il primo campione e il ritorno dopo dati mancanti non generano eventi. Testi identici o brevi possono sfuggire. Il registro usa solo le transizioni osservate del pannello verso triggered da stati noti. Nessuna attribuzione automatica alla zona memorizzata. Storico soggetto a Recorder e filtri. Il package YAML rimane in lettura. Conserva attivi i sistemi autonomi.
## Test locale facoltativo
Esegui `python3 test_decoder.py` dalla radice del progetto. I dati sono sintetici.

Test aggiuntivi con `python3 test_discovery.py` e `node test_panel.cjs`.

Controlli sui profili e sul PIN con `python3 test_guard.py`.

## Pannello 0.5.0
- **Impianto** riepiloga le entità selezionate. I sensori attivi includono anche aperture e movimenti ordinari.
- **Zone** consente di salvare etichette locali di massimo 60 caratteri. Salva solo numeri verificati sulla centrale. Il salvataggio sostituisce la mappa dei nomi e rifiuta modifiche concorrenti. Per aggiornare una card Lovelace già aperta premi Aggiorna.
- **Registro** conserva localmente fino a 200 transizioni della centrale, variazioni di zona DP 26 e rilevazioni dei sensori antincendio selezionati. Si aggiorna ogni 15 secondi e parte dall'installazione della versione. Nessuna importazione dallo storico precedente. Se cambia il messaggio durante i primi 25 secondi di un allarme, la zona è proposta per vicinanza temporale. Più segnalazioni rendono ambigua l'attribuzione. Il registro è separato da Recorder e viene eliminato rimuovendo l'integrazione.
- **Video** e **Antincendio** mostrano anche le entità diagnostiche compatibili dello stesso dispositivo. Le dirette si aprono solo su richiesta. Nessun comando di silenziamento o prova sirene. I dati dipendono dalle integrazioni originali. Se un sensore non viene identificato controlla la classe dispositivo e la selezione in Configura.
- Per le prove locali usa anche `python3 test_journal.py`.
