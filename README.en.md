# Kingdom Hearts Birth by Sleep HD – Japanese undub (PS3)

[Italiano](README.md) · **English**

The code I used to put the **Japanese voices, lip sync and scene direction** back into the European PS3
version of *Birth by Sleep Final Mix* (Kingdom Hearts HD 2.5 ReMIX), **keeping the Italian text** and
the other European languages.

> ## ⚠️ You need your own original copies
> You must own **both original versions** of the game for PS3:
>
> - the **European** version, which is the base and provides the text;
> - the **Japanese** version, which provides the voices.
>
> The files must be extracted from **your own** copies. There are **no game files** here: no audio,
> movies, text, executables, keys or ready-made patches. Please do not ask for them.

## What is here

| Folder | Program | What it is for |
|---|---|---|
| `repacker/` | **BBS 2.5 HD Repacker** (C#) | Rebuilds `bbs.mself` with the replaced files and updates `index.dat` |
| `utilita/` | **Sort_Manager.py** | Numbers the extracted files in the order of the archive |
| `utilita/` | **Simple_Conveyor.py** | Sets aside all the files that contain a given text |
| `strumenti/` | **1_converti_exa.py** | Japanese scenes with the European subtitles in time |
| `strumenti/` | **2_voci_e_labiale.py** | Prepares Japanese voices and lip sync with the right names |
| `strumenti/` | **3_ricostruisci_mself.py** | Same job as the repacker, from the command line |
| `strumenti/` | **nome_hash.py** | From a file's real name to its code in the archive |

The programs and their messages are in Italian.

## A few words about the files

- **`bbs.mself`** is the game archive: 24,085 files one after the other, in SDAT format (encrypted).
- **`index.dat`** tells the game how large each file is. Always replace the two **together**.
- Inside the archive the files have no name, only a 16-character **code**.
- SDAT files must be decrypted and encrypted again with a tool of your own: none is included here, and
  there are no keys.

---

## 1. Sort_Manager – numbering the files

After extraction the files only have a code, and their order in the archive is lost. This program
renames them `000001_…`, `000002_…` and so on.

**What you need:** the folder with the extracted files and `order.txt`, the list written by the
extraction tool. Its lines look like this:

```
79094C6F8C8F8875: @noname/75888F8C6F4C0979.bin
```

**How to use it:** open a terminal in the folder where you want the result and type

```
python utilita\Sort_Manager.py
```

Two windows open: choose the folder with the files in the first one, and `order.txt` in the second.
The numbered files end up in the `renamed` folder. **Careful: the files are moved, not copied.**

The number matters: it tells the repacker where the file goes. If you turn `000123_ABC.bin` into an
SDAT, name it `000123_ABC.sdat`.

## 2. Simple_Conveyor – finding the files you need

It looks for a text **inside** all the files of a folder and moves the ones that contain it to `find`.
It is useful on decrypted files: searching for `sound/voice/jp`, for example, finds the Japanese
scenes.

**How to use it:** copy `Simple_Conveyor.py` and `config.txt` into the folder to check, then write the
text in `config.txt`:

```
t_s=sound/voice/jp
mode=AUTO
```

- `t_s` is the text to look for. Upper and lower case matter.
- `mode=AUTO` checks the current folder straight away. With any other word, for example `mode=MENU`, a
  menu appears: choose **2**, because option 1 (folder selection) does not move the files correctly.
- `mode=AUTO` must be the last line, **with no line break after it**.

Then, from a terminal opened in that folder:

```
python Simple_Conveyor.py
```

## 3. Scenes, voices and lip sync

**Scenes.** Japanese scenes have a single subtitle track, European ones have six. This command keeps the
Japanese direction and timing and adds the European subtitles:

```
python strumenti\1_converti_exa.py europeo scene_nuove
```

`europeo` contains the decrypted files of your copy, with their real names:

```
europeo\event\en\cd\cd_101.exa
europeo\event\jp\cd\cd_101.exa
europeo\message\it\event\cd\CTcd100.ctd
```

The scenes it creates must then be encrypted again as SDAT.

**Voices and lip sync.** These are already SDAT files, so they are only copied with the right European
code:

```
python strumenti\2_voci_e_labiale.py EUR\bbs.mself JAP\bbs.mself sdat_voci europeo scene_nuove
```

**Names.** To find out a file's code:

```
python strumenti\nome_hash.py event/en/cd/cd_101.exa
```

> The codes the extraction tool uses as names are often **not** the real ones. Use the number given by
> Sort_Manager or the code given by `nome_hash.py`.

## 4. BBS 2.5 HD Repacker – rebuilding the archive

**To build it,** double-click `repacker\compila.cmd`: it uses the compiler already present in Windows
and creates `BBS_Repacker.exe`.

**What to put in one folder:**

- the **original** European `bbs.mself`;
- the **original** European `index.dat`;
- the new SDAT files. Only the changed ones are needed: the others are taken from `bbs.mself`.

SDAT files can be named in two ways:

| Name | Where it goes |
|---|---|
| `000123_ANYTHING.sdat` | to place number 123, as numbered by Sort_Manager |
| `33FA7A36FF6B6DAA.sdat` | to the place of the file with that code |

**How to use it:** open `BBS_Repacker.exe`, press the button and choose `bbs.mself`. The window freezes
for a few minutes: this is normal. You need about 3 GB of free space.

**At the end** you will find two new files, while the originals are left untouched:

- `newbbs.mself`, to be renamed `bbs.mself`;
- `newindex.dat`, to be renamed `index.dat`.

If something is wrong (a truncated file, two files for the same place, an unknown name) the program
stops and tells you which file it is.

Alternatively, from the command line and with codes as names:

```
python strumenti\3_ricostruisci_mself.py EUR\bbs.mself EUR\index.dat risultato sdat_scene sdat_voci
```

---

## The fix

In the first version some scenes had the voice or lip sync of another scene, or the voice was cut off.
The original repacker is in the repository history, and comparing it with the current one shows what
changed:

| Before | Now |
|---|---|
| It wrote each file's position but **not its size**: longer files were truncated | It writes both |
| It placed the files in alphabetical order: one more or one less **shifted all the following ones** | Each file goes to its own place by number or code |
| It **did not update the scenes** (EXA) in `index.dat` | It updates every changed file |
| It needed all 24,085 SDAT files, plus the decrypted `.bin` files | The changed SDAT files are enough |
| It modified `index.dat` and stopped if `index.OLD` already existed | It creates new files and leaves the originals alone |
| No final check | It reads the archive again and checks that every file is whole |

## Good to know

- You need Python 3.8 or later, with no other libraries.
- The `dp_407` scene stays European: the Japanese structure is different.
- Movies are not handled by these tools.
- The automatic tests use made-up files: `python -m unittest discover test`

## Legal notes

Free, non-profit fan project, not affiliated with or endorsed by Square Enix or Disney. *Kingdom
Hearts* and all game content belong to their respective owners.
