# Kingdom Hearts Birth by Sleep HD – Undub giapponese (PS3)

**Italiano** · [English](README.en.md)

Il codice con cui ho rimesso **voci, labiale e regia giapponesi** nella versione europea PS3 di
*Birth by Sleep Final Mix* (Kingdom Hearts HD 2.5 ReMIX), **tenendo i testi italiani** e le altre
lingue europee.

> ## ⚠️ Servono le tue copie originali
> Devi possedere **entrambe le versioni originali** del gioco per PS3:
>
> - la versione **europea**, che fa da base e fornisce i testi;
> - la versione **giapponese**, da cui si prendono le voci.
>
> I file vanno estratti dalle **tue** copie. Qui **non c'è nessun file del gioco**: niente audio,
> filmati, testi, eseguibili, chiavi o patch già pronte. Per favore non chiederli.

## Cosa c'è

| Cartella | Programma | A cosa serve |
|---|---|---|
| `repacker/` | **BBS 2.5 HD Repacker** (C#) | Ricrea `bbs.mself` con i file sostituiti e aggiorna `index.dat` |
| `utilita/` | **Sort_Manager.py** | Numera i file estratti nell'ordine dell'archivio |
| `utilita/` | **Simple_Conveyor.py** | Mette da parte tutti i file che contengono un certo testo |
| `strumenti/` | **1_converti_exa.py** | Scene giapponesi con i sottotitoli europei a tempo |
| `strumenti/` | **2_voci_e_labiale.py** | Prepara voci e labiale giapponesi con il nome giusto |
| `strumenti/` | **3_ricostruisci_mself.py** | Come il repacker, ma da riga di comando |
| `strumenti/` | **nome_hash.py** | Dal nome vero di un file al suo codice nell'archivio |

## Due parole sui file

- **`bbs.mself`** è l'archivio del gioco: 24.085 file uno dopo l'altro, in formato SDAT (criptati).
- **`index.dat`** dice al gioco quanto è grande ogni file. I due vanno sempre cambiati **insieme**.
- Dentro l'archivio i file non hanno un nome, ma un **codice** di 16 caratteri.
- Gli SDAT vanno decriptati e ricriptati con un tuo strumento: qui non è incluso e non ci sono chiavi.

---

## 1. Sort_Manager – numerare i file

Dopo l'estrazione i file hanno solo un codice, e si perde l'ordine in cui stanno nell'archivio.
Questo programma li rinomina `000001_…`, `000002_…` e così via.

**Cosa serve:** la cartella con i file estratti e `order.txt`, l'elenco che scrive lo strumento di
estrazione. Le righe sono fatte così:

```
79094C6F8C8F8875: @noname/75888F8C6F4C0979.bin
```

**Come si usa:** apri un terminale nella cartella dove vuoi il risultato e scrivi

```
python utilita\Sort_Manager.py
```

Si aprono due finestre: nella prima scegli la cartella dei file, nella seconda `order.txt`. Trovi i
file numerati nella cartella `renamed`. **Attenzione: i file vengono spostati, non copiati.**

Il numero è importante: dice al repacker in che punto va il file. Se trasformi
`000123_ABC.bin` in SDAT, chiamalo `000123_ABC.sdat`.

## 2. Simple_Conveyor – trovare i file che servono

Cerca un testo **dentro** tutti i file di una cartella e sposta in `find` quelli che lo contengono.
È utile sui file decriptati: cercando `sound/voice/jp`, per esempio, trovi le scene giapponesi.

**Come si usa:** copia `Simple_Conveyor.py` e `config.txt` nella cartella da controllare, poi scrivi
il testo in `config.txt`:

```
t_s=sound/voice/jp
mode=AUTO
```

- `t_s` è il testo da cercare. Maiuscole e minuscole contano.
- `mode=AUTO` controlla subito la cartella in cui ti trovi. Con un'altra parola, per esempio
  `mode=MENU`, compare un menu: scegli **2**, perché la scelta 1 (selezione della cartella) non
  sposta i file correttamente.
- `mode=AUTO` deve essere l'ultima riga, **senza andare a capo dopo**.

Poi, da un terminale aperto in quella cartella:

```
python Simple_Conveyor.py
```

## 3. Scene, voci e labiale

**Scene.** Le scene giapponesi hanno una sola traccia di sottotitoli, quelle europee sei. Questo
comando tiene regia e tempi giapponesi e vi innesta i sottotitoli europei:

```
python strumenti\1_converti_exa.py europeo scene_nuove
```

`europeo` contiene i file decriptati della tua copia, con i nomi veri:

```
europeo\event\en\cd\cd_101.exa
europeo\event\jp\cd\cd_101.exa
europeo\message\it\event\cd\CTcd100.ctd
```

Le scene create vanno poi ricriptate in SDAT.

**Voci e labiale.** Sono già SDAT, quindi vengono solo copiati con il codice europeo giusto:

```
python strumenti\2_voci_e_labiale.py EUR\bbs.mself JAP\bbs.mself sdat_voci europeo scene_nuove
```

**Nomi.** Per sapere il codice di un file:

```
python strumenti\nome_hash.py event/en/cd/cd_101.exa
```

> I codici che l'estrattore usa come nome spesso **non** sono quelli veri. Usa il numero di
> Sort_Manager oppure il codice dato da `nome_hash.py`.

## 4. BBS 2.5 HD Repacker – ricreare l'archivio

**Per crearlo** fai doppio clic su `repacker\compila.cmd`: usa il compilatore già presente in Windows
e crea `BBS_Repacker.exe`.

**Cosa mettere in una cartella:**

- `bbs.mself` **originale** europeo;
- `index.dat` **originale** europeo;
- gli SDAT nuovi. Bastano quelli cambiati: gli altri vengono presi da `bbs.mself`.

Gli SDAT possono chiamarsi in due modi:

| Nome | Dove finisce |
|---|---|
| `000123_QUALSIASI.sdat` | nel posto numero 123, come l'ha numerato Sort_Manager |
| `33FA7A36FF6B6DAA.sdat` | nel posto del file con quel codice |

**Come si usa:** apri `BBS_Repacker.exe`, premi il pulsante e scegli `bbs.mself`. La finestra resta
ferma per qualche minuto: è normale. Servono circa 3 GB liberi.

**Alla fine** trovi due file nuovi, mentre gli originali restano intatti:

- `newbbs.mself`, da rinominare in `bbs.mself`;
- `newindex.dat`, da rinominare in `index.dat`.

Se qualcosa non va (un file tagliato, due file per lo stesso posto, un nome sconosciuto) il programma
si ferma e dice quale.

In alternativa, da riga di comando e con i codici come nomi:

```
python strumenti\3_ricostruisci_mself.py EUR\bbs.mself EUR\index.dat risultato sdat_scene sdat_voci
```

---

## La correzione

Nella prima versione alcune scene avevano la voce o il labiale di un'altra, oppure la voce si
interrompeva. Il repacker originale è nella cronologia del repository, e confrontandolo con quello
attuale si vede cosa è cambiato:

| Prima | Adesso |
|---|---|
| Scriveva la posizione di ogni file ma **non la dimensione**: quelli più lunghi venivano tagliati | Scrive tutte e due |
| Metteva i file in ordine alfabetico: uno in più o in meno **spostava tutti quelli dopo** | Ogni file va al suo posto in base al numero o al codice |
| In `index.dat` **non aggiornava le scene** (EXA) | Aggiorna ogni file cambiato |
| Voleva tutti i 24.085 SDAT, più i `.bin` decriptati | Bastano gli SDAT cambiati |
| Modificava `index.dat` e si bloccava se esisteva già `index.OLD` | Crea file nuovi e lascia stare gli originali |
| Nessun controllo finale | Rilegge l'archivio e controlla che ogni file sia intero |

## Da sapere

- Serve Python 3.8 o più recente, senza altre librerie.
- La scena `dp_407` resta quella europea: la struttura giapponese è diversa.
- I filmati non passano da questi strumenti.
- Le prove automatiche usano file inventati: `python -m unittest discover test`

## Note legali

Progetto amatoriale e gratuito, non affiliato né approvato da Square Enix o Disney. *Kingdom Hearts*
e tutti i contenuti del gioco appartengono ai rispettivi proprietari.
