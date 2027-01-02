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

## 0.19.0
Catalogo delle entità con aggiunta e rimozione individuale, vincoli sulle associazioni attive, nome e ambiente locali, filtri per ruolo e simulazione descrittiva. Le viste Video e Antincendio rispettano la selezione delle entità.

## 0.18.0
Riepilogo degli accessi e delle periferiche senza dati, stato della centrale e tastierino aggiornato.

## 0.17.0
Strumenti di diagnostica separati dalla vista quotidiana.

## 0.16.1
Aggiornamento dei pulsanti radio al cambio di stato.

## 0.16.0
Anteprima per archiviazione e ripristino locale dei rilevatori. Registro passivo dei cambi di stato e delle zone segnalate durante l’inserimento.

## 0.15.0
Confronto per posizione del DP 38 convalidato e del testo DP 33. Stato generale DP 32 e codici DP 23 e 39. Nessuna nuova richiesta alla centrale.

## 0.14.0
Diagnostica LAN 3.5 per rilevatore, confronto temporaneo delle risposte DP 38 e informazioni sui valori non classificati nel monitor.

## 0.13.0
Monitor radio LAN per amministratori con sessione di 10 minuti, confronto con cache Tuya, variazioni e ripetizioni. Arresto se la centrale lascia lo stato disinserito.

## 0.12.0
Diagnostica ICMP e TCP da Core, sorgente locale e risultati distinti per protocollo Tuya. Card invariata.

## 0.11.0
Diagnostica LAN manuale con TinyTuya, confronto DP e cache Tuya. Nessuna modifica alla card.

## 0.10.0
Monitor passivo delle proprietà disponibili e degli aggiornamenti Tuya, incluse ripetizioni e coincidenze con i contatti. Card invariata alla 0.9.0.

## 0.9.0
Lettura RFID separata, codici DP 38, verifica guidata e ultime variazioni per scheda.

## 0.8.0
Inventario locale persistente, lettura separata dei telecomandi, nomi, ambienti e contatti associati nella card.

## 0.7.1
Il conteggio totale proviene solo dalla risposta di conteggio. La lettura non termina al primo gruppo quando sono attese più schede. Ordinamento numerico.

## 0.7.0
Nuova scheda Radio G30 con letture DP 38, memoria delle risposte e importazione tramite bozza locale. Card 0.5.0 invariata.

## 0.6.0
Monitor Tuya in sola lettura, ascolto temporaneo, confronto con contatti locali e conferma manuale delle associazioni. Corretta la lettura del valore numerico zero. Compatibile con la card 0.5.0.

## 0.5.0
Associazioni locali, profili manuali, pianificazione settimanale di inserimento, diretta su richiesta e notifiche Companion facoltative.

## 0.4.0
Nuovo pannello, editor zone RF, registro locale, diagnostica video e antincendio. Aggiornare anche la card e ricaricare il browser.

## 0.3.1
Corretto il pannello vuoto in Chrome spostando lo stile nello Shadow DOM. Aggiunto il filtro Senza dati. Card compatibile 0.3.0.

## 0.3.0
Comandi amministrativi facoltativi, PIN, controlli per profilo, elenco zone, tastierino e API per la card. Test simulati, collaudo con hardware da eseguire.

## 0.2.0
Configurazione grafica singola, selezione periferiche, zone e sorgenti DP modificabili, pannello amministrativo in lettura. YAML alternativo.

## 0.1.1
Aggiunti metadati HACS, icona e guida alla configurazione YAML.

## 0.1.0
Prima versione sperimentale con lettura DP 26 e 101, registro e scheda di esempio.
