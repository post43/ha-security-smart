# Security Smart G30 · 0.1.1

Integrazione sperimentale in lettura per Home Assistant. Decodifica i messaggi Tuya di una centrale TUGARD G30. Una zona memorizzata può appartenere a un allarme passato.

## Installazione con HACS
1. In HACS apri il menu ⋮ e scegli Repository personalizzati.
2. Inserisci `https://github.com/post43/ha-security-smart` con tipo **Integrazione**.
3. Cerca **Security Smart G30** e scarica il componente. In assenza di release scegli main.
4. Segui la configurazione YAML dal punto 2 sotto. HACS installa solo il componente. Scarica separatamente il [package](examples/security_smart.yaml) e la [scheda](examples/scheda.yaml). La configurazione è YAML, senza procedura grafica.
5. Se hai già copiato il componente manualmente conserva il package esistente, evitando duplicati.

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
L'evento security_smart_message_changed segnala variazioni del testo, non intrusioni. Il primo campione e il ritorno dopo dati mancanti non generano eventi. Testi identici o brevi possono sfuggire. Il registro usa solo le transizioni osservate del pannello verso triggered da stati noti. Nessuna attribuzione automatica alla zona memorizzata. Storico soggetto a Recorder e filtri. Non sono previsti comandi alla centrale, avvisi esterni o gestione delle sirene. Conserva attivi i sistemi autonomi.
## Test locale facoltativo
Esegui `python3 test_decoder.py` dalla radice del progetto. I dati sono sintetici.
