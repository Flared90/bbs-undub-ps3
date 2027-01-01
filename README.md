# Kingdom Hearts Birth by Sleep HD – Undub giapponese (PS3)

Strumenti per rimettere **voci, labiale e regia giapponesi** nella versione europea PS3 di
*Birth by Sleep Final Mix* (Kingdom Hearts HD 2.5 ReMIX), **tenendo i testi italiani** e le
altre lingue europee.

> ## ⚠️ Servono le tue copie originali
> Per usare questi strumenti devi possedere **entrambe le versioni originali** del gioco per PS3:
>
> - la versione **europea**, che fa da base e fornisce i testi;
> - la versione **giapponese**, da cui si prendono le voci.
>
> I file vanno estratti dalle **tue** copie. In questo repository **non c'è nessun file del gioco**:
> niente audio, filmati, testi, eseguibili, chiavi o patch già pronte. Ci sono solo programmi e un
> elenco di nomi di file. Per favore non chiedere i file del gioco: non verranno forniti.

## Cosa fa

| Parte | Da dove arriva | Strumento |
|---|---|---|
| Scene: regia e tempi | scene giapponesi, già presenti nel gioco europeo | `1_converti_exa.py` |
| Sottotitoli nelle 5 lingue | gioco europeo, spostati sui tempi giapponesi | `1_converti_exa.py` |
| Labiale e animazioni | animazioni giapponesi, già presenti nel gioco europeo | `2_voci_e_labiale.py` |
| Voci | gioco giapponese | `2_voci_e_labiale.py` |
| Archivio finale e indice | tutto quanto sopra | `3_ricostruisci_mself.py` |

## La correzione di voci e labiali scambiati

Nella prima versione dell'undub alcune scene avevano la voce o il labiale di un'altra. I motivi
erano due, tutti e due in `bbs.mself`:

1. **File tagliati.** Le voci giapponesi spesso sono più lunghe di quelle inglesi. Sostituendole
   senza rifare la tabella dell'archivio, il gioco ne leggeva solo un pezzo.
2. **File fuori posto.** Bastava un file inserito nella posizione sbagliata per far scorrere di uno
   tutti quelli dopo.

`3_ricostruisci_mself.py` abbina ogni file **per nome** e non per posizione, riscrive la tabella da
capo, aggiorna le dimensioni in `index.dat` e alla fine rilegge tutto l'archivio per controllarlo.

Anche i sottotitoli sono stati corretti: le scene giapponesi hanno una sola traccia di testo, quelle
europee sei. Le righe europee vengono spostate sul momento in cui la frase è detta in giapponese,
senza sovrapposizioni e senza righe perse.

## Cosa serve

- Python 3.8 o più recente, senza altre librerie;
- circa 6 GB liberi;
- `bbs.mself` e `index.dat` **originali** europei, e `bbs.mself` giapponese;
- un tuo strumento per decriptare e ricriptare gli SDAT. Qui non è incluso e non ci sono chiavi.

Lavora sempre su una copia: gli strumenti non modificano gli originali, ma è meglio averne una.

## Come si usa

**1. Estrai e decripta** dalla tua copia europea le cartelle `event/` e `message/`, con i nomi veri:

```
europeo/
  event/en/cd/cd_101.exa
  event/jp/cd/cd_101.exa
  message/it/event/cd/CTcd100.ctd
  ...
```

Dentro `bbs.mself` i file non hanno il nome vero ma un codice. Per sapere quale cercare:

```
python strumenti/nome_hash.py event/en/cd/cd_101.exa
```

**2. Crea le scene nuove:**

```
python strumenti/1_converti_exa.py europeo scene_nuove
```

**3. Ricripta in SDAT** le scene create, in una cartella `sdat_scene`. Il nome può essere il codice
(`33FA7A36FF6B6DAA.sdat`) oppure il percorso vero (`event/en/cd/cd_101.exa.sdat`).

**4. Prepara voci e labiale.** Sono già SDAT, quindi vengono solo copiati con il nome giusto:

```
python strumenti/2_voci_e_labiale.py EUR/bbs.mself JAP/bbs.mself sdat_voci europeo scene_nuove
```

**5. Ricostruisci l'archivio:**

```
python strumenti/3_ricostruisci_mself.py EUR/bbs.mself EUR/index.dat risultato sdat_scene sdat_voci
```

In `risultato` trovi `bbs.mself` e `index.dat`. Vanno sostituiti **insieme** nella tua copia
europea: se ne cambi uno solo, il gioco legge dimensioni sbagliate.

## Da sapere

- La scena `dp_407` resta quella europea: la struttura giapponese è diversa e non è convertibile
  allo stesso modo.
- I filmati non passano da questi strumenti.
- Se `3_ricostruisci_mself.py` dice che l'archivio di partenza è già tagliato, stai usando un
  `bbs.mself` modificato: riparti dall'originale europeo.

## Prove automatiche

Usano file inventati, quindi funzionano anche senza il gioco:

```
python -m unittest discover test
```

## Note legali

Progetto amatoriale, gratuito, non affiliato né approvato da Square Enix o Disney. *Kingdom Hearts*
e tutti i contenuti del gioco appartengono ai rispettivi proprietari.
