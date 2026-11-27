# Változásnapló – Zenei duplikációkereső

A verziószám **fő.al.javítás** (pl. 1.2.0) formájú:
- **fő**: nagy, nem visszafelé kompatibilis változás,
- **al**: új funkció,
- **javítás**: hibajavítás.

A szám egyetlen helyen áll: a `zene_dupe_kereso.py` elején a `__version__` sorban. Ezt írja ki az
ablakcím, a **Névjegy** ablak, a `--version` kapcsoló, és ebből készül az exe verzióadata is
(`python build_exe.py`). Kiadáskor elég ezt a sort átírni és ide felvenni a változásokat.

## 1.3.2 – 2026-11-25
- Javítás: az áthelyezés célmappája kimarad a további keresésekből (a célmappába kihagyás-jelölő
  fájl kerül: `.zene_dupe_kihagy`), így az áthelyezett fájlok nem jelennek meg újra. Ha újra át
  akarod vizsgálni, töröld ezt a fájlt.
- Javítás: az áthelyezés megtagadva, ha a célmappa a vizsgált zenéket tartalmazza (a gyökérmappa
  szülője, a mozgatandó vagy a megtartott fájl mappája): ez egymásba ágyazott mappákat hozott
  létre, és a megtartott zenék is kimaradtak volna a későbbi keresésekből.
- Javítás (hangminta mód): a csoportok már nem láncolódnak. Ha A~B és B~C, de A és C nem eléggé
  hasonló, a program a legjobb fájl köré rendezi a csoportot, és csak azt jelöli törlendőnek, ami
  a megtartott fájllal KÖZVETLENÜL is eléri a küszöböt. Ez az ÉS / VAGY kapcsolatra is igaz: az
  ÉS mód már nem köt össze fájlokat egy harmadikon keresztül. A Hasonl. oszlop mostantól a
  megtartott fájllal mért hasonlóságot mutatja.
- Javítás: a "hanganyag bájtra azonos" mód FLAC (metaadat-blokkok), M4A (mdat) és WAV (data)
  fájloknál is a tagek nélküli hanganyagot hasonlítja, nem a teljes fájlt. Más formátumnál (OGG,
  OPUS, WMA, APE...) továbbra is a teljes fájl számít, ezt a felirat jelzi.

## 1.3.1 – 2026-11-24
- Új: 64 és 32 bites exe is építhető. Az exe bitszáma az építéshez használt Pythonétól függ, a
  fájlnév jelzi (`...-x64.exe`, `...-x86.exe`); `python build_exe.py --both` mindkettőt elkészíti
  (a Windows `py` indítóval, ha mindkét Python telepítve van).
- Az ffmpeg letöltése már az operációs rendszer bitszámát nézi (64 bites Windowson a 32 bites
  Python mellett is működik).
- Ismert korlát: 32 bites Windowsra a numpy-hoz nem adnak ki kész csomagot, ezért a 32 bites exe
  hangminta mód nélkül készül (a címke-, fájlnév- és tartalom-alapú keresés működik).
- A Névjegy a Python bitszámát is kiírja.

## 1.3.0 – 2026-11-24
- Új: **Külső összetevők** ablak (és első indításkor egyszeri felajánlás): a hiányzó numpy és
  miniaudio telepítése pip-pel, az ffmpeg letöltése (csak 64 bites Windows, kb. 115 MB, SHA-256
  ellenőrzéssel, a felhasználó saját mappájába, rendszergazdai jog nélkül).
- Új: ha a hangminta módhoz hiányzik valami, a program felajánlja az ablak megnyitását.
- Az ffmpeg-et a PATH mellett a saját mappájában is megkeresi.
- Az exe-be a numpy és a miniaudio a build során kerül be (utólag oda nem telepíthető); az exe-ben
  csak az ffmpeg tölthető le.

## 1.2.0 – 2026-11-24
- Új: a hangminták készítése több processzmagon fut egyszerre (nagyjából a magok számának
  megfelelő gyorsulás), a Megszakítás gomb továbbra is működik.
- Új: saját ikon (exe, ablak, tálca), a build szkript automatikusan beállítja.
- Új: verziószám az ablakcímben, **Névjegy** ablak (verzió, Python, numpy / miniaudio / ffmpeg
  állapot, magok száma), `--version` kapcsoló, az exe tulajdonságai között is látszik.
- Új: `build_exe.py` / `build_exe.bat` az exe elkészítéséhez.

## 1.1.0 – 2026-11-24
- Új: több keresési szempont egyszerre; **ÉS** (mindegyik szerint egyezzen) és **VAGY**
  (bármelyik szerint) kapcsolat.

## 1.0.0 – 2026-11-21
- Első kiadás: mappa és almappák bejárása, keresés előadó+cím, fájlnév, teljes fájl (SHA-256),
  hanganyag (SHA-256) és hangminta alapján.
- Találatok áthelyezése, végleges törlése, mentés CSV-be.
