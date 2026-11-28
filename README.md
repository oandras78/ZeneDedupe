# Zene Dupe Kereső

[Magyar](#magyar) | [English](#english)

---

## Magyar

### Duplikált és hasonló zenefájlok keresése

A **Zene Dupe Kereső** Windowsos grafikus alkalmazás zenefájlok duplikátumainak és hasonló hangfelvételeinek felkutatására. A kiválasztott mappát és almappáit is képes átvizsgálni.

### Keresési módszerek

- **Előadó + cím:** MP3 fájloknál ID3 tagek, más fájloknál fájlnév alapján (például `Előadó - Cím`).
- **Fájlnév:** kiterjesztés, kis- és nagybetűk, valamint ékezetek figyelmen kívül hagyásával.
- **Teljes fájltartalom:** SHA-256 ellenőrzőösszeg alapján.
- **MP3 hangtartalom:** a hangadatok összehasonlítása a tagek kihagyásával.
- **Hangujjlenyomat / hasonlóság:** hasonló felvételek keresése eltérő bitrátájú vagy formátumú fájlok között.

A feltételek AND/OR logikával kombinálhatók. Beállítható időtartam-tűrés és hasonlósági küszöbérték.

### Találatok kezelése

A találatok duplikátumcsoportokba rendeződnek. A kiválasztott fájlok áthelyezhetők másik mappába, véglegesen törölhetők vagy CSV fájlba exportálhatók.

**Fontos:** végleges törlés előtt ellenőrizd a találatokat. Biztonságosabb először külön mappába áthelyezni a fájlokat.

### Függőségek

Az alapvető keresési módokhoz nincs szükség külső Python-csomagokra. A hangujjlenyomat-alapú kereséshez:

```bash
python -m pip install numpy miniaudio
```

Bizonyos hangformátumok dekódolásához **FFmpeg** is használható. A program függőségkezelő ablakában a szükséges komponensek ellenőrizhetők és telepíthetők.

### Hibajelentés és letöltés

- [GitHub projekt](https://github.com/oandras78/ZeneDedupe)
- [Releases / Letöltések](https://github.com/oandras78/ZeneDedupe/releases)
- [Hibajelentés (Issues)](https://github.com/oandras78/ZeneDedupe/issues)

---

## English

### Find duplicate and similar music files

**Zene Dupe Kereső** is a Windows GUI application for finding duplicate and similar audio files. It can scan a selected folder and its subfolders.

### Search methods

- **Artist + title:** ID3 tags for MP3 files and filenames for other files (for example, `Artist - Title`).
- **Filename:** ignores the extension, letter case, and accents.
- **Full file contents:** compares SHA-256 hashes.
- **MP3 audio content:** compares audio data while excluding tags.
- **Audio fingerprint / similarity:** finds similar recordings across different bitrates or formats.

Search criteria can be combined using AND/OR logic. Duration tolerance and a similarity threshold are available.

### Managing results

Matches are organized into duplicate groups. Selected files can be moved to another folder, permanently deleted, or exported to CSV.

**Important:** review matches before permanently deleting files. For safer cleanup, move files to a separate folder first.

### Dependencies

Basic search methods do not require additional Python packages. Audio fingerprinting requires:

```bash
python -m pip install numpy miniaudio
```

**FFmpeg** can also decode some additional audio formats. The application includes a dependency-management window for checking and installing required components.

### Issues and downloads

- [GitHub repository](https://github.com/oandras78/ZeneDedupe)
- [Releases / Downloads](https://github.com/oandras78/ZeneDedupe/releases)
- [Bug reports (Issues)](https://github.com/oandras78/ZeneDedupe/issues)
