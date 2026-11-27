#!/usr/bin/env python3
"""Zenei duplikációkereső mappákhoz (almappákkal együtt) - tkinter GUI.

Kiválasztasz egy mappát, a program bejárja az almappáit is, és megkeresi a duplikált
zenei fájlokat. Külső csomagot alapból nem igényel. MP3 fájlokból olvassa az ID3v1/ID3v2
tageket és az MPEG fejlécet (bitráta, hossz). Más formátumnál (flac, m4a...) a fájlnevet
használja. Az egyező tartalmat bájt szinten (SHA-256) is képes keresni.

Hangminta mód (mint a Similarity): a hanganyag spektrumából ujjlenyomatot készít, így
ugyanazt a számot más bitrátán / formátumban is megtalálja. Ehhez kell a numpy és a
miniaudio csomag (python -m pip install numpy miniaudio); egyéb formátumokhoz (m4a, wma)
az ffmpeg is használható, ha benne van a PATH-ban.

A talált duplikációkból a "törlendő" jelölésűeket át lehet helyezni egy külön mappába
(ajánlott, visszaállítható), véglegesen törölni, vagy a listát CSV-be menteni.
"""
import csv
import hashlib
import importlib
import json
import os
import pickle
import queue
import re
import shutil
import struct
import subprocess
import sys
import threading
import unicodedata
import urllib.error
import urllib.request
import zipfile
import tkinter as tk
from dataclasses import dataclass, field
from pathlib import Path
from tkinter import filedialog, messagebox, ttk


__version__ = "1.3.2"       # a kiadás száma; a build_exe.py innen veszi át az exe verzióadatába
APP_NAME = "Zenei duplikációkereső"
APP_ID = "ZeneDuplikacioKereso"

# A program ikonja (64 px-es PNG, base64): az ablak és a tálca ikonja. Az exe fájl ikonját a
# zene_dupe_kereso.ico adja (újragenerálás: python make_icon.py).
ICON_PNG_B64 = (
    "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"
)


def _pyinstaller_hints():
    """Soha nem hívjuk meg. Azért van itt, hogy a PyInstaller lássa, mit kell az exe-be tenni."""
    import _cffi_backend  # noqa: F401
    import _miniaudio  # noqa: F401
    import miniaudio  # noqa: F401
    import numpy  # noqa: F401


AUDIO_EXTS = (".mp3", ".flac", ".wav", ".ogg", ".opus", ".m4a", ".aac", ".wma",
              ".ape", ".wv", ".aif", ".aiff", ".alac")
DUP_DIR_NAME = "_duplikaciok"   # ide helyezzük át a törlendőket; a keresés ezt kihagyja
# Az áthelyezés célmappájába ilyen nevű jelölőfájl kerül: a keresés minden olyan mappát (és az
# almappáit) kihagy, amelyben ez megtalálható, így az áthelyezett fájlok nem jelennek meg újra.
SKIP_MARKER = ".zene_dupe_kihagy"


# ================================================================ mappa bejárás
def scan_folder(root: Path, recursive=True):
    """Az összes zenei fájl a mappában (és az almappákban), ábécé sorrendben.
    Kihagyja a _duplikaciok mappát és minden olyan almappát, amelyben SKIP_MARKER fájl van."""
    found = []
    if recursive:
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = sorted(d for d in dirnames
                                 if d != DUP_DIR_NAME
                                 and not os.path.exists(os.path.join(dirpath, d, SKIP_MARKER)))
            for fn in sorted(filenames):
                if fn.lower().endswith(AUDIO_EXTS):
                    found.append(Path(dirpath) / fn)
    else:
        for fn in sorted(os.listdir(root)):
            p = root / fn
            if fn.lower().endswith(AUDIO_EXTS) and p.is_file():
                found.append(p)
    return found


# ================================================================ ID3 / MPEG
def decode_text(b: bytes) -> str:
    for enc in ("utf-8", "cp1250"):
        try:
            return b.decode(enc)
        except UnicodeDecodeError:
            pass
    return b.decode("latin-1")


def _synchsafe(b):
    return (b[0] << 21) | (b[1] << 14) | (b[2] << 7) | b[3]


def _frame_text(data: bytes) -> str:
    if not data:
        return ""
    enc, body = data[0], data[1:]
    try:
        if enc == 0:
            s = decode_text(body)
        elif enc == 1:
            s = body.decode("utf-16")
        elif enc == 2:
            s = body.decode("utf-16-be")
        else:
            s = body.decode("utf-8")
    except UnicodeDecodeError:
        s = decode_text(body)
    return s.split("\x00")[0].strip()


ID3_MAP = {"TPE1": "artist", "TP1": "artist", "TIT2": "title", "TT2": "title",
           "TLEN": "tlen", "TLE": "tlen"}


def read_id3v2(f):
    """(tagek dict, a tag teljes mérete bájtban)."""
    f.seek(0)
    head = f.read(10)
    if len(head) < 10 or head[:3] != b"ID3":
        return {}, 0
    ver, flags = head[3], head[5]
    size = _synchsafe(head[6:10])
    data = f.read(size)
    if flags & 0x80 and ver < 4:
        data = data.replace(b"\xff\x00", b"\xff")
    pos = 0
    if flags & 0x40 and len(data) >= 4:
        pos = 4 + struct.unpack(">I", data[:4])[0] if ver == 3 else _synchsafe(data[:4])
    hdr = 6 if ver == 2 else 10
    tags = {}
    while pos + hdr <= len(data) and data[pos] != 0:
        if ver == 2:
            fid = data[pos:pos + 3].decode("latin-1")
            fsize = int.from_bytes(data[pos + 3:pos + 6], "big")
        else:
            fid = data[pos:pos + 4].decode("latin-1")
            raw = data[pos + 4:pos + 8]
            fsize = _synchsafe(raw) if ver == 4 else struct.unpack(">I", raw)[0]
        body = data[pos + hdr:pos + hdr + fsize]
        pos += hdr + fsize
        key = ID3_MAP.get(fid)
        if key and key not in tags:
            tags[key] = _frame_text(body)
    footer = 10 if (ver == 4 and flags & 0x10) else 0
    return tags, 10 + size + footer


def read_id3v1(f, size):
    if size < 128:
        return {}
    f.seek(size - 128)
    b = f.read(128)
    if b[:3] != b"TAG":
        return {}
    cut = lambda x: decode_text(x.split(b"\x00")[0]).strip()  # noqa: E731
    return {"title": cut(b[3:33]), "artist": cut(b[33:63])}


def ape_tag_size(f, end, floor):
    """APEv2 tag mérete a hanganyag végén (pl. mp3gain / ReplayGain), vagy 0."""
    if end - 32 < floor:
        return 0
    f.seek(end - 32)
    b = f.read(32)
    if b[:8] != b"APETAGEX":
        return 0
    size = struct.unpack("<I", b[12:16])[0]
    flags = struct.unpack("<I", b[20:24])[0]
    total = size + (32 if flags & 0x80000000 else 0)
    return total if 32 <= total <= end - floor else 0


BR_TABLE = {
    (1, 1): [0, 32, 64, 96, 128, 160, 192, 224, 256, 288, 320, 352, 384, 416, 448],
    (1, 2): [0, 32, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 384],
    (1, 3): [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320],
    (2, 1): [0, 32, 48, 56, 64, 80, 96, 112, 128, 144, 160, 176, 192, 224, 256],
    (2, 2): [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160],
    (2, 3): [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160],
}
SAMPLE_RATES = {1: [44100, 48000, 32000], 2: [22050, 24000, 16000], 25: [11025, 12000, 8000]}


def parse_frame_header(b):
    v, l = (b[1] >> 3) & 3, (b[1] >> 1) & 3
    bi, si, pad = (b[2] >> 4) & 15, (b[2] >> 2) & 3, (b[2] >> 1) & 1
    if v == 1 or l == 0 or bi in (0, 15) or si == 3:
        return None
    ver = {3: 1, 2: 2, 0: 25}[v]
    layer = 4 - l
    br = BR_TABLE[(1 if ver == 1 else 2, layer)][bi] * 1000
    sr = SAMPLE_RATES[ver][si]
    if layer == 1:
        spf, flen = 384, (12 * br // sr + pad) * 4
    else:
        spf = 1152 if (layer == 2 or ver == 1) else 576
        flen = (144 if spf == 1152 else 72) * br // sr + pad
    return {"ver": ver, "br": br, "sr": sr, "mono": (b[3] >> 6) == 3, "spf": spf, "flen": flen}


def parse_mpeg(f, start, end):
    """(bitráta kbps, hossz mp, vbr) vagy None."""
    f.seek(start)
    buf = f.read(65536)
    i = 0
    while i + 4 <= len(buf):
        if buf[i] == 0xFF and (buf[i + 1] & 0xE0) == 0xE0:
            h = parse_frame_header(buf[i:i + 4])
            if h and h["flen"] > 4:
                nxt = i + h["flen"]
                if nxt + 2 <= len(buf) and not (buf[nxt] == 0xFF and (buf[nxt + 1] & 0xE0) == 0xE0):
                    i += 1
                    continue
                return _mpeg_info(buf, i, h, start, end)
        i += 1
    return None


def _mpeg_info(buf, i, h, start, end):
    side = (9 if h["mono"] else 17) if h["ver"] != 1 else (17 if h["mono"] else 32)
    x = i + 4 + side
    audio = max(end - (start + i), 0)
    tag = buf[x:x + 4]
    frames = nbytes = None
    vbr = False
    if tag in (b"Xing", b"Info") and len(buf) >= x + 8:
        flags = struct.unpack(">I", buf[x + 4:x + 8])[0]
        p = x + 8
        if flags & 1 and len(buf) >= p + 4:
            frames = struct.unpack(">I", buf[p:p + 4])[0]
            p += 4
        if flags & 2 and len(buf) >= p + 4:
            nbytes = struct.unpack(">I", buf[p:p + 4])[0]
        vbr = tag == b"Xing"
    elif buf[i + 4 + 32:i + 4 + 36] == b"VBRI" and len(buf) >= i + 4 + 32 + 18:
        q = i + 4 + 32
        nbytes = struct.unpack(">I", buf[q + 10:q + 14])[0]
        frames = struct.unpack(">I", buf[q + 14:q + 18])[0]
        vbr = True
    if frames:
        dur = frames * h["spf"] / h["sr"]
        if vbr:
            return round((nbytes or audio) * 8 / dur / 1000), dur, True
        return round(h["br"] / 1000), dur, False
    return round(h["br"] / 1000), audio * 8 / h["br"], False


def _flac_audio_range(f, size):
    """FLAC: a metaadat-blokkok (tagek, borító) utáni hangkeretek. (kezdet, vég) vagy None."""
    f.seek(0)
    head = f.read(10)
    pos = 10 + _synchsafe(head[6:10]) if head[:3] == b"ID3" and len(head) == 10 else 0
    f.seek(pos)
    if f.read(4) != b"fLaC":
        return None
    pos += 4
    for _ in range(4096):
        f.seek(pos)
        h = f.read(4)
        if len(h) < 4:
            return None
        pos += 4 + int.from_bytes(h[1:4], "big")
        if h[0] & 0x80:                      # ez volt az utolsó metaadat-blokk
            return (pos, size) if pos < size else None
    return None


def _mp4_audio_range(f, size):
    """MP4 / M4A: a legnagyobb 'mdat' blokk tartalma (a tagek és a borító a 'moov'-ban vannak)."""
    pos, best, first = 0, None, True
    for _ in range(100000):
        if pos + 8 > size:
            break
        f.seek(pos)
        h = f.read(16)
        if len(h) < 8:
            break
        sz, typ = struct.unpack(">I4s", h[:8])
        hdr = 8
        if first and typ != b"ftyp":
            return None                      # nem MP4 konténer
        first = False
        if sz == 1:
            if len(h) < 16:
                break
            sz, hdr = struct.unpack(">Q", h[8:16])[0], 16
        elif sz == 0:
            sz = size - pos
        if sz < hdr or pos + sz > size:
            return None                      # sérült szerkezet: inkább a teljes fájlt hasonlítjuk
        if typ == b"mdat" and (best is None or sz - hdr > best[1] - best[0]):
            best = (pos + hdr, pos + sz)
        pos += sz
    return best


def _wav_audio_range(f, size):
    """WAV: a 'data' blokk tartalma (a LIST / bext stb. metaadat-blokkok nélkül)."""
    f.seek(0)
    h = f.read(12)
    if len(h) < 12 or h[:4] != b"RIFF" or h[8:12] != b"WAVE":
        return None
    pos = 12
    for _ in range(10000):
        if pos + 8 > size:
            break
        f.seek(pos)
        c = f.read(8)
        if len(c) < 8:
            break
        csz = struct.unpack("<I", c[4:])[0]
        if c[:4] == b"data":
            start = pos + 8
            end = size if csz in (0, 0xFFFFFFFF) else min(start + csz, size)
            return (start, end) if end > start else None
        pos += 8 + csz + (csz & 1)
    return None


def read_track(path: Path):
    info = {"artist": "", "title": "", "bitrate": 0, "vbr": False, "duration": None, "size": 0,
            "a_start": 0, "a_end": 0}
    try:
        size = path.stat().st_size
        info["size"] = size
        info["a_end"] = size
        ext = path.suffix.lower()
        if ext != ".mp3":
            # FLAC / M4A / WAV: a hanganyag tartomány a tagek nélkül; a többi formátumnál (és
            # értelmezhetetlen fájlnál) a teljes fájl marad, ami csak kevesebb találatot adhat
            parser = {".flac": _flac_audio_range, ".m4a": _mp4_audio_range, ".mp4": _mp4_audio_range,
                      ".alac": _mp4_audio_range, ".wav": _wav_audio_range}.get(ext)
            if parser:
                try:
                    with open(path, "rb") as f:
                        rng = parser(f, size)
                    if rng and 0 <= rng[0] < rng[1] <= size:
                        info["a_start"], info["a_end"] = rng
                except (OSError, struct.error, ValueError):
                    pass
            return info
        with open(path, "rb") as f:
            v2, start = read_id3v2(f)
            v1 = read_id3v1(f, size)
            tags = {k: v2.get(k) or v1.get(k, "") for k in ("artist", "title")}
            info.update(tags)
            a_start = min(start, size)
            a_end = max(a_start, size - (128 if v1 else 0))
            a_end = max(a_start, a_end - ape_tag_size(f, a_end, a_start))
            info["a_start"], info["a_end"] = a_start, a_end
            audio = parse_mpeg(f, a_start, a_end)
        if audio:
            info["bitrate"], info["duration"], info["vbr"] = audio
        if info["duration"] is None and v2.get("tlen", "").isdigit():
            info["duration"] = int(v2["tlen"]) / 1000
    except (OSError, struct.error, ValueError, IndexError):
        pass
    return info


# ================================================================ elemek
@dataclass
class Item:
    index: int
    path: Path
    fname: str
    folder: str = ""
    exists: bool = False
    artist: str = ""
    title: str = ""
    bitrate: int = 0
    vbr: bool = False
    duration: float = None
    size: int = 0
    source: str = ""
    group: int = 0
    remove: bool = False
    a_start: int = 0
    a_end: int = 0
    h_full: str = None
    h_audio: str = None
    fp: object = None
    sim: float = 0.0


def split_artist_title(text):
    text = re.sub(r"^\s*\d{1,3}\s*[.\-_)]\s*", "", text)
    for sep in (" - ", " – ", " — ", "_-_"):
        if sep in text:
            a, t = text.split(sep, 1)
            return a.strip(), t.strip()
    return "", text.strip()


def build_item(index, path: Path, root: Path):
    fname = path.name
    stem = path.stem
    try:
        rel = os.path.relpath(path.parent, root)
    except ValueError:
        rel = str(path.parent)
    it = Item(index, path, fname, "" if rel == "." else rel)

    info = {}
    if path.is_file():
        it.exists = True
        info = read_track(path)
    it.bitrate, it.vbr = info.get("bitrate", 0), info.get("vbr", False)
    it.size, it.duration = info.get("size", 0), info.get("duration")
    it.a_start, it.a_end = info.get("a_start", 0), info.get("a_end", 0)

    a_t, t_t = info.get("artist", ""), info.get("title", "")
    a_n, t_n = split_artist_title(stem)
    it.artist = a_t or a_n
    it.title = t_t or t_n
    it.source = "ID3" if (a_t and t_t) else ("részben ID3" if (a_t or t_t) else "fájlnév")
    return it


# ================================================================ csoportosítás
def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).casefold()
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^\w]+", " ", s).split())


HASH_MODES = ("hash_file", "hash_audio")


def byte_range(it, mode):
    """Az összehasonlítandó bájttartomány: a teljes fájl vagy csak a hanganyag."""
    return (0, it.size) if mode == "hash_file" else (it.a_start, it.a_end)


def hash_range(path, start, end, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        f.seek(start)
        left = end - start
        while left > 0:
            b = f.read(min(chunk, left))
            if not b:
                break
            h.update(b)
            left -= len(b)
    return h.hexdigest()


def ensure_hashes(items, mode, progress=None):
    """Csak azokat a fájlokat hash-eli, amelyeknek van azonos hosszúságú társa."""
    attr = "h_full" if mode == "hash_file" else "h_audio"
    groups = {}
    for it in items:
        if it.exists:
            s, e = byte_range(it, mode)
            if e - s > 0:
                groups.setdefault(e - s, []).append(it)
    todo = [it for g in groups.values() if len(g) > 1 for it in g if getattr(it, attr) is None]
    cache = {}
    for n, it in enumerate(todo):
        if progress:
            progress(n, len(todo))
        s, e = byte_range(it, mode)
        ck = (os.path.normcase(os.path.normpath(str(it.path))), s, e)
        if ck not in cache:
            try:
                cache[ck] = hash_range(it.path, s, e)
            except OSError:
                cache[ck] = ""  # olvashatatlan
        setattr(it, attr, cache[ck])
    if progress:
        progress(len(todo), len(todo))
    return len(todo)


def key_of(it, mode):
    if mode in HASH_MODES:
        if not it.exists:
            return None
        s, e = byte_range(it, mode)
        if e - s <= 0:
            return None
        h = it.h_full if mode == "hash_file" else it.h_audio
        if h == "":
            return None
        if h is None:
            return ("egyedi", it.index)  # nincs azonos hosszú társa, nem lehet duplikáció
        return ("hash", e - s, h)
    if mode == "tag":
        a, t = norm(it.artist), norm(it.title)
        return (a, t) if a and t else None
    # name
    return norm(it.path.stem) or None


LOSSLESS = (".flac", ".wav", ".ape", ".wv", ".aif", ".aiff", ".alac")


def score(it, keep_by):
    br = 10 ** 6 if it.fname.lower().endswith(LOSSLESS) else it.bitrate  # veszteségmentes = legjobb
    k = {"bitrate": (br, it.size, it.duration or 0),
         "length": (it.duration or 0, br, it.size),
         "size": (it.size, br, it.duration or 0)}.get(keep_by, ())
    return (1 if it.exists else 0,) + k + (-it.index,)


MODE_LABELS = {
    "tag": "Előadó + szám címe (MP3-nál ID3 tag, egyébként fájlnév: \"Előadó - Cím\")",
    "name": "Fájlnév (kiterjesztés, ékezet, kis/nagybetű nélkül)",
    "hash_file": "Tartalom: a teljes fájl bájtra azonos (SHA-256)",
    "hash_audio": "Tartalom: a hanganyag bájtra azonos (tagek nélkül: MP3, FLAC, M4A, WAV; "
                  "más formátumnál a teljes fájl)",
    "sim": "Hangminta hasonlósága, mint a Similarity (más bitráta / formátum is; "
           "numpy + miniaudio kell)",
}


def cluster_by(items, mode, tol, thr, progress=None):
    """Egyetlen szempont szerinti csoportosítás.
    Visszaad: (csoportok listája - az egyedüli elemek is -, a nem vizsgálható elemek indexeinek halmaza)."""
    if mode in HASH_MODES:
        tol = None  # azonos bájtok = azonos hossz, a tűrés itt értelmetlen
        ensure_hashes(items, mode, progress)
    if mode == "sim":
        groups, _ = find_similar(items, thr, 10.0 if tol is None else tol, progress)
        seen = {it.index for c in groups for it in c}
        return groups, {it.index for it in items} - seen
    skipped, buckets = set(), {}
    for it in items:
        k = key_of(it, mode)
        if k is None:
            skipped.add(it.index)
        else:
            buckets.setdefault(k, []).append(it)
    found = []
    for members in buckets.values():
        clusters = []
        for it in members:
            for c in clusters:
                ref = next((m.duration for m in c if m.duration is not None), None)
                if tol is None or it.duration is None or ref is None or abs(it.duration - ref) <= tol:
                    c.append(it)
                    break
            else:
                clusters.append([it])
        found.extend(clusters)
    return found, skipped


def find_duplicates(items, modes, tol, keep_by, progress=None, thr=70.0, combine="and"):
    """modes: egy szempont (str) vagy több szempont (lista).
    combine: "and" = minden szempont szerint egyeznie kell, "or" = elég, ha bármelyik szerint egyezik.
    tol: másodperc vagy None (nem vizsgálja a hosszt). Visszaadja: nem vizsgálható darabszám."""
    if isinstance(modes, str):
        modes = [modes]
    # előbb számolunk, csak utána módosítjuk az elemeket (megszakításnál nem változik semmi)
    results = [cluster_by(items, m, tol, thr, progress) for m in modes]
    for it in items:
        it.group, it.remove, it.sim = 0, False, 0.0   # a hasonlóságot lent, a végső csoportokra számoljuk

    if combine == "or":
        skipped = set.intersection(*[s for _, s in results])
        parent = {it.index: it.index for it in items}

        def root(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        for clusters, _ in results:
            for c in clusters:
                for x in c[1:]:
                    parent[root(x.index)] = root(c[0].index)
        groups = {}
        for it in items:
            if it.index not in skipped:
                groups.setdefault(root(it.index), []).append(it)
    else:
        skipped = set().union(*[s for _, s in results])
        labels = {}
        for n, (clusters, _) in enumerate(results):
            for ci, c in enumerate(clusters):
                for it in c:
                    labels.setdefault(it.index, {})[n] = ci
        groups = {}
        for it in items:
            lab = labels.get(it.index, {})
            if it.index in skipped or len(lab) < len(results):
                continue
            groups.setdefault(tuple(lab[n] for n in range(len(results))), []).append(it)

    # A fenti csoportok tranzitívak (A~B és B~C esetén A, B, C egy csoport, akkor is, ha A és C nem
    # egyezik). Ezért minden csoportot a legjobb elem köré szervezünk újra: csak az kerül a
    # megtartandó mellé, ami vele KÖZVETLENÜL is egyezik. Így semmit nem jelölünk törlendőnek, ami a
    # megtartott fájllal nem éri el a beállított egyezést.
    sim_tol = 10.0 if tol is None else tol
    np_ = need_numpy() if "sim" in modes else None
    pair_sim = {}

    def direct(mode, a, b):
        if mode == "sim":
            fa, fb = a.fp, b.fp
            if not (isinstance(fa, FP) and isinstance(fb, FP)) or abs(fa.dur - fb.dur) > sim_tol:
                return False
            s = fa.sims.get(b.index)
            if s is None:
                s = fb.sims.get(a.index)
            if s is None:
                s = fa.sims[b.index] = similarity(np_, fa, fb)
            pair_sim[(a.index, b.index)] = pair_sim[(b.index, a.index)] = s
            return s >= thr
        ka = key_of(a, mode)
        if ka is None or ka != key_of(b, mode):
            return False
        m_tol = None if mode in HASH_MODES else tol
        return m_tol is None or a.duration is None or b.duration is None \
            or abs(a.duration - b.duration) <= m_tol

    def matches(a, b):
        if combine == "or":
            return any([direct(m, a, b) for m in modes])    # mind kiértékelve: a hasonlóság is kell
        return all(direct(m, a, b) for m in modes)

    found = []
    for comp in groups.values():
        rest = sorted(comp, key=lambda x: score(x, keep_by), reverse=True)
        while len(rest) > 1:
            keeper, others = rest[0], rest[1:]
            members = [x for x in others if matches(keeper, x)]
            if members:
                found.append([keeper] + members)
                taken = {x.index for x in members}
                rest = [x for x in others if x.index not in taken]
            else:
                rest = others                  # a legjobbnak nincs közvetlen társa: marad, nem csoport
    found.sort(key=lambda c: min(x.index for x in c))
    for gid, c in enumerate(found, 1):
        best = c[0]
        for x in c:
            x.group, x.remove = gid, x is not best
        sims = [pair_sim.get((best.index, x.index), 0.0) for x in c[1:]]
        for x, s in zip(c[1:], sims):
            x.sim = s
        best.sim = max(sims, default=0.0)
    return len(skipped)


# ================================================================ hangminta
# A hanganyagot 11025 Hz-es monóra dekódolja, majd Haitsma-Kalker típusú ujjlenyomatot
# készít: keretenként 32 bit, a 300-3000 Hz közötti sávok energiaváltozásából. Két
# ujjlenyomat bitenkénti eltérése (BER) mutatja a hasonlóságot; ez független a bitrátától,
# a formátumtól, a hangerőtől és a kisebb időeltolódástól (levágott intro, kódoló késleltetés).
SR = 11025
N_FFT, HOP, NBANDS = 2048, 512, 33
MAX_SECONDS = 20 * 60        # ennél hosszabb számnak csak az első 20 perce számít
FP_VERSION = 1
MAX_LAG, SEG = 60, 150       # eltolás-keresés: +-60 keret (~2,8 mp); mintaszakasz: 150 keret
CACHE_FILE = Path.home() / ".m3u_dedupe_hangminta.pkl"   # közös a lista-szűrővel
_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
_LUT = None
_BANDS = {}


class MissingDeps(Exception):
    def __init__(self, msg="", fixable=False):
        super().__init__(msg)
        self.fixable = fixable      # igaz: a Függőségek ablakból letölthető / telepíthető


class Cancelled(Exception):
    pass


@dataclass
class FP:
    bits: object                 # uint32 / keret
    valid: object                # bool / keret (a csendes keretek nem számítanak)
    dur: float                   # hossz másodpercben
    nvalid: int = 0
    sims: dict = field(default_factory=dict)   # már kiszámolt párok: másik elem indexe -> hasonlóság


def need_numpy():
    try:
        import numpy as np
    except ImportError:
        raise MissingDeps("A hangminta alapú összehasonlításhoz a numpy csomag kell.\n\n"
                          "Telepítés (parancssorban):\n"
                          "    python -m pip install numpy miniaudio", fixable=True) from None
    return np


def check_decoder():
    try:
        import miniaudio  # noqa: F401
        return
    except Exception as exc:  # noqa: BLE001 - nem csak ImportError lehet (pl. hiányzó DLL)
        problem = f"{type(exc).__name__}: {exc}"
    if find_ffmpeg():
        return
    msg = ("Nincs elérhető hangdekódoló.\n\nA miniaudio betöltése nem sikerült:\n"
           f"    {problem}\n\n")
    if getattr(sys, "frozen", False):
        msg += ("Ez az exe nem tartalmazza a miniaudio-t. Építsd újra az exe-t úgy, hogy a\n"
                "miniaudio és a numpy már telepítve van ugyanahhoz a Pythonhoz.\n\n")
    else:
        msg += ("Telepítés (parancssorban, ugyanahhoz a Pythonhoz, amivel a programot indítod):\n"
                "    python -m pip install miniaudio\n\n")
    raise MissingDeps(msg + "(vagy tedd az ffmpeg-et a PATH-ba)", fixable=True)


def decode_audio(path: Path):
    """Mono, 11025 Hz-es float32 hullámforma. Hibánál kivételt dob."""
    np = need_numpy()
    err = None
    if path.suffix.lower() in (".mp3", ".flac", ".wav", ".ogg"):
        try:
            import miniaudio
            snd = miniaudio.decode(path.read_bytes(), output_format=miniaudio.SampleFormat.SIGNED16,
                                   nchannels=1, sample_rate=SR)
            pcm = np.frombuffer(snd.samples, dtype=np.int16)
            return pcm[:SR * MAX_SECONDS].astype(np.float32) / 32768.0
        except ImportError:
            pass
        except Exception as exc:  # noqa: BLE001
            err = exc
    ffmpeg = find_ffmpeg()
    if ffmpeg:
        proc = subprocess.run(
            [ffmpeg, "-v", "error", "-nostdin", "-i", str(path), "-t", str(MAX_SECONDS),
             "-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
            capture_output=True, creationflags=_NO_WINDOW, timeout=900)
        raw = proc.stdout[:len(proc.stdout) // 2 * 2]
        if proc.returncode == 0 and raw:
            return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        err = err or RuntimeError(proc.stderr.decode("utf-8", "replace")[:200])
    raise RuntimeError(f"nem dekódolható: {err}")


def fingerprint(x):
    """Hullámformából FP; None, ha túl rövid vagy néma."""
    np = need_numpy()
    if len(x) < SR * 3:
        return None
    from numpy.lib.stride_tricks import sliding_window_view
    if not _BANDS:
        freqs = np.fft.rfftfreq(N_FFT, 1.0 / SR)
        edges = np.geomspace(300.0, 3000.0, NBANDS + 1)
        w = np.zeros((len(freqs), NBANDS), np.float32)
        for b in range(NBANDS):
            w[(freqs >= edges[b]) & (freqs < edges[b + 1]), b] = 1.0
        _BANDS["w"], _BANDS["win"] = w, np.hanning(N_FFT).astype(np.float32)
    w, win = _BANDS["w"], _BANDS["win"]
    frames = sliding_window_view(x, N_FFT)[::HOP]
    parts = []
    for s in range(0, len(frames), 1024):
        spec = np.fft.rfft(frames[s:s + 1024] * win, axis=1)
        parts.append((spec.real ** 2 + spec.imag ** 2).astype(np.float32) @ w)
    e = np.concatenate(parts).astype(np.float64)
    tot = e.sum(axis=1)
    peak = float(np.percentile(tot, 95))
    if peak <= 0:
        return None
    ok = tot > peak * 1e-5                      # a csendes keretek bitjei megbízhatatlanok
    d = e[:, :-1] - e[:, 1:]
    bits = (d[1:] - d[:-1]) > 0
    valid = ok[1:] & ok[:-1]
    h = np.packbits(bits, axis=1).view(">u4")[:, 0].astype(np.uint32)
    return FP(h, valid, len(x) / SR, int(valid.sum()))


def _popcnt(np, x):
    global _LUT
    if _LUT is None:
        _LUT = (np.unpackbits(np.arange(65536, dtype=">u2").view(np.uint8))
                .reshape(-1, 16).sum(axis=1).astype(np.uint8))
    return _LUT[x & 0xFFFF] + _LUT[x >> 16]


def _coarse(np, a, b):
    """Gyors, durva keresés: (legjobb eltolás keretben, BER) néhány mintaszakasz alapján."""
    from numpy.lib.stride_tricks import sliding_window_view as swv
    n_lags = 2 * MAX_LAG + 1
    la, lb = len(a.bits), len(b.bits)
    seg = min(SEG, max(8, la // 4))
    bp = np.concatenate([np.zeros(MAX_LAG, np.uint32), b.bits, np.zeros(MAX_LAG + seg, np.uint32)])
    vp = np.concatenate([np.zeros(MAX_LAG, bool), b.valid, np.zeros(MAX_LAG + seg, bool)])
    wb, wv = swv(bp, seg), swv(vp, seg)
    err, cnt = np.zeros(n_lags), np.zeros(n_lags)
    for frac in (0.25, 0.5, 0.75):
        s = max(0, min(int(la * frac) - seg // 2, la - seg, lb))
        x = a.bits[s:s + seg][None, :] ^ wb[s:s + n_lags]
        m = wv[s:s + n_lags] & a.valid[s:s + seg][None, :]
        err += np.where(m, _popcnt(np, x), 0).sum(axis=1)
        cnt += m.sum(axis=1)
    ber = np.where(cnt >= 0.9 * seg, err / np.maximum(cnt * 32.0, 1.0), 0.5)
    k = int(np.argmin(ber))
    return k - MAX_LAG, float(ber[k])


def _ber_at(np, a, b, lag):
    """BER a teljes átfedésen; a[i] <-> b[i + lag]. Visszaad: (BER, érvényes keretek száma)."""
    i0, i1 = max(0, -lag), min(len(a.bits), len(b.bits) - lag)
    if i1 - i0 < 8:
        return 0.5, 0
    m = a.valid[i0:i1] & b.valid[i0 + lag:i1 + lag]
    n = int(m.sum())
    if n == 0:
        return 0.5, 0
    e = np.where(m, _popcnt(np, a.bits[i0:i1] ^ b.bits[i0 + lag:i1 + lag]), 0).sum()
    return float(e) / (32.0 * n), n


def similarity(np, a, b):
    """Hasonlóság 0..100 között (100 = azonos hang)."""
    lag, ber = _coarse(np, a, b)
    if ber > 0.40:                               # különböző számok ~0,5 körül vannak
        return 0.0
    best, nbest = 0.5, 0
    for lg in (lag - 1, lag, lag + 1):
        r, n = _ber_at(np, a, b, lg)
        if r < best:
            best, nbest = r, n
    if nbest < 0.5 * min(a.nvalid, b.nvalid):    # az átfedés legalább a fele legyen
        return 0.0
    return max(0.0, 1.0 - 2.0 * best) * 100.0


def _cache_key(path: Path):
    try:
        st = path.stat()
    except OSError:
        return None
    return f"{os.path.normcase(os.path.abspath(path))}|{st.st_size}|{st.st_mtime_ns}"


def load_fp_cache():
    try:
        with open(CACHE_FILE, "rb") as f:
            data = pickle.load(f)
        if data.get("v") == FP_VERSION:
            return data["items"]
    except Exception:  # noqa: BLE001
        pass
    return {}


def save_fp_cache(cache):
    try:
        tmp = CACHE_FILE.with_name(CACHE_FILE.name + ".tmp")
        with open(tmp, "wb") as f:
            pickle.dump({"v": FP_VERSION, "items": cache}, f, protocol=pickle.HIGHEST_PROTOCOL)
        os.replace(tmp, CACHE_FILE)
    except Exception:  # noqa: BLE001
        pass


def _fp_worker(path_str):
    """Külön processzben fut: (bits, valid, hossz) | None (túl rövid / néma) | hibaszöveg (str)."""
    try:
        fp = fingerprint(decode_audio(Path(path_str)))
    except Exception as exc:  # noqa: BLE001 - sérült / nem dekódolható fájl
        return f"{type(exc).__name__}: {exc}"
    return None if fp is None else (fp.bits, fp.valid, fp.dur)


def _worker_count(n_tasks):
    """Hány processzen számoljunk: a magok száma mínusz egy (a felület kedvéért), legfeljebb 8."""
    return max(1, min(n_tasks, (os.cpu_count() or 2) - 1, 8))


def ensure_fingerprints(items, progress=None):
    """Elkészíti a hiányzó ujjlenyomatokat (a már ismerteket a lemezes gyorsítótárból veszi)."""
    np = need_numpy()
    check_decoder()
    cache = load_fp_cache()
    todo = [it for it in items if it.exists and it.fp is None]
    dirty = False
    first_err = None
    label = "Hangminták készítése"

    def store(it, key, res):
        """Egy kész eredmény beírása az elembe és a gyorsítótárba."""
        nonlocal dirty, first_err
        if isinstance(res, str):          # hiba (sérült / nem dekódolható fájl)
            first_err = first_err or f"{it.fname}: {res}"
            it.fp = False
        elif res is None:                 # túl rövid vagy néma
            it.fp = False
        else:
            bits, valid, dur = res
            it.fp = FP(bits, valid, dur, int(valid.sum()))
            if key:
                cache[key] = (bits, np.packbits(valid), len(valid), dur)
                dirty = True

    try:
        pending = []                      # ami nincs a gyorsítótárban
        for it in todo:
            key = _cache_key(it.path)
            hit = cache.get(key) if key else None
            if hit:
                bits, packed, nvalid, dur = hit
                valid = np.unpackbits(packed)[:nvalid].astype(bool)
                it.fp = FP(bits, valid, dur, int(valid.sum()))
            else:
                pending.append((it, key))
        total, done = len(todo), len(todo) - len(pending)
        if progress:
            progress(done, total, label)

        workers = _worker_count(len(pending))
        if workers > 1:
            try:
                from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
                from concurrent.futures.process import BrokenProcessPool
                with ProcessPoolExecutor(max_workers=workers) as ex:
                    futs = {ex.submit(_fp_worker, str(it.path)): (it, key) for it, key in pending}
                    waiting = set(futs)
                    try:
                        while waiting:
                            fin, waiting = wait(waiting, timeout=0.2, return_when=FIRST_COMPLETED)
                            for fut in fin:
                                it, key = futs[fut]
                                store(it, key, fut.result())
                                done += 1
                            if progress:
                                progress(done, total, label)   # Cancelled-et is dobhat
                    except BaseException:
                        for fut in futs:
                            fut.cancel()
                        raise
            except (BrokenProcessPool, OSError, ImportError, RuntimeError):
                pass                      # nem indítható több processz: lent egyesével folytatjuk
        for it, key in pending:           # ami még hátra van (nincs párhuzamosítás, vagy hiba után)
            if it.fp is None:
                store(it, key, _fp_worker(str(it.path)))
                done += 1
                if progress:
                    progress(done, total, label)
        if progress:
            progress(total, total, label)
    finally:
        if dirty:
            save_fp_cache(cache)
    if first_err and not any(isinstance(it.fp, FP) for it in items):
        raise MissingDeps("Egyetlen fájlt sem sikerült dekódolni.\n\nAz első hiba:\n    "
                          f"{first_err}")


def find_similar(items, thr, tol, progress=None):
    """Hasonló hangú elemek csoportjai: (csoportok listája, nem vizsgálható darabszám)."""
    np = need_numpy()
    ensure_fingerprints(items, progress)
    ok = sorted((it for it in items if isinstance(it.fp, FP)), key=lambda it: it.fp.dur)
    parent = {it.index: it.index for it in ok}

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    sims = {}
    n = len(ok)
    for ii, a in enumerate(ok):
        if progress and ii % 4 == 0:
            progress(ii, n, "Hangminták összehasonlítása")
        jj = ii + 1
        while jj < n and ok[jj].fp.dur - a.fp.dur <= tol:
            b = ok[jj]
            jj += 1
            s = a.fp.sims.get(b.index)
            if s is None:
                s = b.fp.sims.get(a.index)
            if s is None:
                s = similarity(np, a.fp, b.fp)
                a.fp.sims[b.index] = s
            if s >= thr:
                parent[root(a.index)] = root(b.index)
                sims[a.index] = max(sims.get(a.index, 0.0), s)
                sims[b.index] = max(sims.get(b.index, 0.0), s)
    if progress:
        progress(n, n, "Hangminták összehasonlítása")
    for it in items:
        it.sim = sims.get(it.index, 0.0)
    groups = {}
    for it in sorted(ok, key=lambda x: x.index):
        groups.setdefault(root(it.index), []).append(it)
    return list(groups.values()), len(items) - n


# ================================================================ külső összetevők
# A hangminta módhoz numpy (kötelező) és miniaudio (gyors dekódoló) kell, az M4A / AAC / WMA / OPUS
# fájlokhoz és tartalék dekóderként az ffmpeg. Ezeket a Függőségek ablak letölti és telepíti:
#   - numpy, miniaudio: pip-pel a program saját Pythonjába (csak .py futtatásnál; az exe-be a
#     build_exe.py beépíti őket, oda utólag nem telepíthető csomag);
#   - ffmpeg (csak Windows): a gyan.dev static buildje, SHA-256 ellenőrzéssel, a felhasználó saját
#     mappájába (rendszergazdai jog nélkül), a PATH-ot nem módosítja.
IS_FROZEN = getattr(sys, "frozen", False)
APP_DATA = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / ".local" / "share")) / APP_ID
FFMPEG_DIR = APP_DATA / "ffmpeg"
SETTINGS_FILE = APP_DATA / "beallitasok.json"
FFMPEG_URL = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
FFMPEG_SHA_URL = FFMPEG_URL + ".sha256"
PIP_MODULES = ("numpy", "miniaudio")


def load_settings():
    try:
        data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_settings(data):
    try:
        SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
        SETTINGS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass


def find_ffmpeg():
    """Az ffmpeg elérési útja (PATH, ennek hiányában a saját mappánk), vagy None."""
    found = shutil.which("ffmpeg")
    if found:
        return found
    local = FFMPEG_DIR / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg")
    return str(local) if local.is_file() else None


def module_available(name):
    try:
        importlib.import_module(name)
        return True
    except Exception:  # noqa: BLE001 - nem csak ImportError lehet (pl. hiányzó DLL)
        return False


def dependency_status():
    """{"numpy": bool, "miniaudio": bool, "ffmpeg": bool} - igaz, ha az összetevő használható."""
    st = {m: module_available(m) for m in PIP_MODULES}
    st["ffmpeg"] = find_ffmpeg() is not None
    return st


def ffmpeg_download_supported():
    """64 bites Windows operációs rendszeren igaz. A 32 bites Python is elég hozzá: a 64 bites
    ffmpeg.exe önálló program, külön folyamatként fut."""
    if os.name != "nt":
        return False
    arch = (os.environ.get("PROCESSOR_ARCHITEW6432") or os.environ.get("PROCESSOR_ARCHITECTURE") or "")
    return arch.upper() in ("AMD64", "ARM64")


def _add_user_site():
    """pip --user telepítés után az új mappa még nincs a keresési úton: hozzáadjuk."""
    importlib.invalidate_caches()
    try:
        import site
        user_site = site.getusersitepackages()
        if user_site and os.path.isdir(user_site) and user_site not in sys.path:
            site.addsitedir(user_site)
        importlib.invalidate_caches()
    except Exception:  # noqa: BLE001
        pass


def pip_install(packages, log, cancelled=lambda: False, extra_args=()):
    """Csomagok telepítése pip-pel a program saját Pythonjába. Visszaad: (ok, üzenet)."""
    if IS_FROZEN:
        return False, ("Az exe-be utólag nem telepíthető csomag. Építsd újra az exe-t "
                       "(python build_exe.py) úgy, hogy a numpy és a miniaudio telepítve van.")
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    if not module_available("pip"):
        log("A pip nincs meg, próbálom az ensurepip-pel…")
        subprocess.run([sys.executable, "-m", "ensurepip", "--user"], capture_output=True,
                       creationflags=_NO_WINDOW, env=env)
        importlib.invalidate_caches()
        if not module_available("pip"):
            return False, "A pip nem érhető el ebben a Pythonban."
    cmd = [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "--no-input",
           "--retries", "2", "--timeout", "20", *extra_args, *packages]
    log("$ " + " ".join(cmd))
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                encoding="utf-8", errors="replace", creationflags=_NO_WINDOW, env=env)
    except OSError as exc:
        return False, f"A pip nem indítható: {exc}"
    out = []
    for line in proc.stdout:
        line = line.rstrip()
        out.append(line)
        log(line)
        if cancelled():
            proc.terminate()
            proc.wait()
            return False, "Megszakítva."
    rc = proc.wait()
    _add_user_site()
    if rc != 0:
        if "externally-managed-environment" in "\n".join(out):
            return False, ("Ez a Python rendszer-szinten kezelt (PEP 668), a pip nem írhat bele. "
                           "Használj virtuális környezetet (python -m venv), vagy telepítsd a csomagot "
                           "a rendszer csomagkezelőjével.")
        if os.name == "nt" and struct.calcsize("P") == 4 and "numpy" in packages:
            return False, (f"A pip hibával állt le (kód: {rc}). Ha nem hálózati a hiba: 32 bites Windowsra a "
                           "numpy-hoz nem adnak ki kész csomagot, a hangminta módhoz 64 bites Python kell.")
        return False, f"A pip hibával állt le (kód: {rc}). A részletek fent láthatók."
    missing = [p for p in packages if not module_available(p)]
    if missing:
        return False, ("A telepítés lefutott, de a következő nem tölthető be: " + ", ".join(missing)
                       + ". Indítsd újra a programot.")
    return True, "Telepítve: " + ", ".join(packages)


def download_ffmpeg(log, progress, cancelled=lambda: False, verify_run=True):
    """ffmpeg.exe letöltése a FFMPEG_DIR mappába. Visszaad: (ok, üzenet).
    progress(letöltött bájt, összes bájt). A zip SHA-256 összegét a kiszolgáló .sha256 fájljával
    veti össze (sérült vagy félbeszakadt letöltés ellen véd); csak az ffmpeg.exe-t csomagolja ki."""
    if not ffmpeg_download_supported():
        return False, ("Az automatikus letöltés csak 64 bites Windowson működik. Linuxon / macOS-en: "
                       "sudo apt install ffmpeg  vagy  brew install ffmpeg")
    headers = {"User-Agent": f"{APP_ID}/{__version__}"}
    part_zip = APP_DATA / "ffmpeg_letoltes.zip.part"
    part_exe = FFMPEG_DIR / "ffmpeg.exe.part"
    try:
        APP_DATA.mkdir(parents=True, exist_ok=True)
        log("Ellenőrző összeg lekérése…")
        with urllib.request.urlopen(urllib.request.Request(FFMPEG_SHA_URL, headers=headers),
                                    timeout=30) as r:
            tokens = r.read(4096).decode("ascii", "replace").split()
        expected = tokens[0].lower() if tokens else ""
        if len(expected) != 64 or any(c not in "0123456789abcdef" for c in expected):
            return False, "A kiszolgáló ellenőrző összege nem értelmezhető."
        log(f"Letöltés: {FFMPEG_URL}")
        digest = hashlib.sha256()
        done = 0
        with urllib.request.urlopen(urllib.request.Request(FFMPEG_URL, headers=headers),
                                    timeout=30) as r, open(part_zip, "wb") as f:
            total = int(r.headers.get("Content-Length") or 0)
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
                digest.update(chunk)
                done += len(chunk)
                progress(done, total)
                if cancelled():
                    return False, "Megszakítva."
        if total and done != total:
            return False, "A letöltés megszakadt (hiányos fájl)."
        if digest.hexdigest() != expected:
            return False, "Az ellenőrző összeg nem egyezik: a letöltött fájl sérült, nem használom."
        log("Ellenőrző összeg rendben, kicsomagolás…")
        with zipfile.ZipFile(part_zip) as z:
            members = [n for n in z.namelist() if n.lower().endswith("/bin/ffmpeg.exe")]
            if not members:
                return False, "A letöltött csomagban nincs ffmpeg.exe."
            FFMPEG_DIR.mkdir(parents=True, exist_ok=True)
            with z.open(members[0]) as src, open(part_exe, "wb") as dst:
                shutil.copyfileobj(src, dst, 1 << 20)
        os.replace(part_exe, FFMPEG_DIR / "ffmpeg.exe")
        if verify_run:
            res = subprocess.run([str(FFMPEG_DIR / "ffmpeg.exe"), "-version"], capture_output=True,
                                 creationflags=_NO_WINDOW, timeout=30)
            if res.returncode != 0:
                (FFMPEG_DIR / "ffmpeg.exe").unlink(missing_ok=True)
                return False, "A kicsomagolt ffmpeg nem indítható."
        return True, f"Telepítve: {FFMPEG_DIR / 'ffmpeg.exe'}"
    except urllib.error.URLError as exc:
        return False, f"Nem sikerült a letöltés (nincs internet vagy elérhetetlen a kiszolgáló): {exc.reason}"
    except (OSError, ValueError, zipfile.BadZipFile, subprocess.SubprocessError) as exc:
        return False, f"Hiba: {type(exc).__name__}: {exc}"
    finally:
        part_zip.unlink(missing_ok=True)
        part_exe.unlink(missing_ok=True)


# ================================================================ műveletek a találatokon
def unique_dest(dest: Path) -> Path:
    if not dest.exists():
        return dest
    n = 1
    while True:
        cand = dest.with_name(f"{dest.stem} ({n}){dest.suffix}")
        if not cand.exists():
            return cand
        n += 1


def _real(p):
    return os.path.normcase(os.path.realpath(str(p)))


def is_inside(child, parent):
    """Igaz, ha a child maga a parent, vagy annak (al)mappájában / fájlja a parent alatt van."""
    c, p = _real(child), _real(parent)
    return c == p or c.startswith(p.rstrip(os.sep) + os.sep)


def check_move_target(items, target: Path):
    """None, ha a célmappa megfelel; különben az elutasítás oka.
    A célmappa nem tartalmazhat egyetlen vizsgált zenefájlt sem (sem megtartandót, sem törlendőt):
    különben a fájlok egymásba ágyazódnának, és a célmappa kihagyása a későbbi keresésekből
    a megtartott zenéket is eltüntetné."""
    if target.exists() and not target.is_dir():
        return "A célhely egy fájl, nem mappa."
    inside = [it for it in items if it.exists and is_inside(it.path, target)]
    if inside:
        return (f"A célmappa ({target}) tartalmazza a vizsgált zenék egy részét ({len(inside)} db, "
                f"pl. {inside[0].fname}), ezért nem használható. Válassz egy olyan mappát, amelyben "
                "nincs a keresett zene - például egy új, üres mappát, vagy a gyökérmappán belüli "
                f"\"{DUP_DIR_NAME}\" mappát.")
    return None


def move_removed(items, root: Path, target: Path):
    """A törlendő fájlok áthelyezése a célmappába, az almappa-szerkezet megtartásával.
    A célmappába kihagyás-jelölő kerül, hogy a következő keresés ne vegye újra bele.
    Visszaad: (áthelyezett darabszám, hibák listája)."""
    moved, errors = 0, []
    problem = check_move_target(items, target)
    if problem:
        return 0, [problem]
    try:
        target.mkdir(parents=True, exist_ok=True)
        marker = target / SKIP_MARKER
        if not marker.exists():
            marker.write_text("Ezt a mappát a zenei duplikációkereső kihagyja a keresésből.\n"
                              "Ha újra át akarod vizsgálni, töröld ezt a fájlt.\n", encoding="utf-8")
    except OSError as exc:
        return 0, [f"A célmappa nem hozható létre vagy nem írható: {exc}"]
    for it in items:
        if not (it.remove and it.exists):
            continue
        try:
            rel = os.path.relpath(it.path, root)
            if rel.startswith(".."):
                rel = it.fname
            dest = unique_dest(target / rel)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(it.path), str(dest))
            moved += 1
        except OSError as exc:
            errors.append(f"{it.fname}: {exc}")
    return moved, errors


def delete_removed(items):
    """A törlendő fájlok végleges törlése. Visszaad: (törölt darabszám, hibák listája)."""
    done, errors = 0, []
    for it in items:
        if not (it.remove and it.exists):
            continue
        try:
            it.path.unlink()
            done += 1
        except OSError as exc:
            errors.append(f"{it.fname}: {exc}")
    return done, errors


def groups_fully_removed(items):
    """Azok a csoportok, ahol minden tagot töröl(ne) a program - ez adatvesztés lenne."""
    groups = {}
    for it in items:
        if it.group:
            groups.setdefault(it.group, []).append(it)
    return [g for g, m in groups.items() if all(x.remove for x in m)]


def fmt_dur(d):
    if d is None:
        return ""
    d = int(round(d))
    return f"{d // 60}:{d % 60:02d}"


def fmt_br(it):
    return f"{'~' if it.vbr else ''}{it.bitrate} kbps" if it.bitrate else ""


def fmt_size(n):
    return f"{n / 1048576:.1f} MB" if n else ""


# ================================================================ felület
class DepsDialog(tk.Toplevel):
    """Külső összetevők (numpy, miniaudio, ffmpeg) letöltése és telepítése. A munka háttérszálon
    fut, a felület egy sorba (queue) kapott üzenetekből frissül (a tkinter nem szálbiztos)."""

    ITEMS = (
        ("numpy", "numpy", "kötelező a hangminta módhoz", "pip, kb. 15-20 MB"),
        ("miniaudio", "miniaudio", "gyors MP3 / FLAC / WAV / OGG dekódolás", "pip, kb. 1 MB"),
        ("ffmpeg", "ffmpeg", "M4A / AAC / WMA / OPUS és tartalék dekóder (opcionális)",
         "letöltés, kb. 115 MB"),
    )

    def __init__(self, app):
        super().__init__(app)
        self.title("Külső összetevők")
        self.transient(app)
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.q = queue.Queue()
        self.running = False
        self.cancel_flag = False
        self.vars, self.checks, self.stat_lbls, self.status = {}, {}, {}, {}

        body = ttk.Frame(self, padding=12)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="A program egyes funkcióihoz külső összetevők kellenek. Jelöld be, amit "
                             "letöltsek és telepítsek:", wraplength=560).pack(anchor="w")
        grid = ttk.Frame(body)
        grid.pack(fill="x", pady=8)
        grid.columnconfigure(0, weight=1)
        for r, (key, name, purpose, how) in enumerate(self.ITEMS):
            self.vars[key] = tk.BooleanVar(value=False)
            self.checks[key] = ttk.Checkbutton(grid, text=f"{name} - {purpose}  [{how}]",
                                               variable=self.vars[key])
            self.checks[key].grid(row=r, column=0, sticky="w", pady=2)
            self.stat_lbls[key] = ttk.Label(grid, width=26, anchor="e")
            self.stat_lbls[key].grid(row=r, column=1, sticky="e", padx=(12, 0))
        note = ("Ez az exe a numpy-t és a miniaudio-t már tartalmazza, ezeket nem lehet utólag "
                "telepíteni. " if IS_FROZEN else "") + (
            "Az ffmpeg a saját felhasználói mappádba kerül (rendszergazdai jog nem kell), a letöltést "
            "SHA-256 összeggel ellenőrzöm." if ffmpeg_download_supported() else
            "Az ffmpeg-et ezen a rendszeren a csomagkezelőddel telepítsd (apt / brew).")
        ttk.Label(body, text=note, foreground="#666", wraplength=560).pack(anchor="w")

        self.prog = ttk.Progressbar(body, mode="determinate")
        self.prog.pack(fill="x", pady=(10, 4))
        logf = ttk.Frame(body)
        logf.pack(fill="both", expand=True)
        self.log = tk.Text(logf, height=9, width=80, state="disabled", wrap="word")
        sb = ttk.Scrollbar(logf, command=self.log.yview)
        self.log.configure(yscrollcommand=sb.set)
        self.log.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        btns = ttk.Frame(body)
        btns.pack(fill="x", pady=(10, 0))
        self.close_btn = ttk.Button(btns, text="Bezár", command=self.close)
        self.close_btn.pack(side="right")
        self.cancel_btn = ttk.Button(btns, text="Megszakítás", command=self.cancel)
        self.cancel_btn.pack(side="right", padx=8)
        self.cancel_btn.state(["disabled"])
        self.go_btn = ttk.Button(btns, text="Letöltés és telepítés", command=self.start)
        self.go_btn.pack(side="right")

        self.refresh_status(preselect=True)
        self.geometry(f"+{app.winfo_rootx() + 70}+{app.winfo_rooty() + 50}")
        self.update_idletasks()
        try:
            self.grab_set()
        except tk.TclError:
            pass

    def installable(self, key):
        if key == "ffmpeg":
            return ffmpeg_download_supported()
        return not IS_FROZEN

    def refresh_status(self, preselect=False):
        self.status = dependency_status()
        for key, *_ in self.ITEMS:
            have = self.status[key]
            can = self.installable(key)
            self.stat_lbls[key].configure(text="telepítve ✓" if have else
                                          ("hiányzik" if can else "hiányzik (nem telepíthető itt)"))
            self.checks[key].state(["disabled"] if (have or not can or self.running) else ["!disabled"])
            if have or not can:
                self.vars[key].set(False)
            elif preselect:
                self.vars[key].set(key != "ffmpeg")      # a ~115 MB-os ffmpeg csak kérésre

    def say(self, text):
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def start(self):
        want = [k for k, v in self.vars.items() if v.get() and not self.status.get(k)]
        if not want:
            self.say("Nincs bejelölt, hiányzó összetevő.")
            return
        self.running, self.cancel_flag = True, False
        self.go_btn.state(["disabled"])
        self.close_btn.state(["disabled"])
        self.cancel_btn.state(["!disabled"])
        for k in self.checks:
            self.checks[k].state(["disabled"])
        self.prog.configure(mode="indeterminate")
        self.prog.start(12)
        threading.Thread(target=self.work, args=(want,), daemon=True).start()
        self.after(100, self.poll)

    def cancel(self):
        self.cancel_flag = True
        self.cancel_btn.state(["disabled"])
        self.say("Megszakítás kérve…")

    def work(self, want):
        """Háttérszál: csak a queue-n át beszél a felülettel."""
        put = self.q.put
        log = lambda s: put(("log", s))                       # noqa: E731
        results = []
        try:
            pk = [m for m in PIP_MODULES if m in want]
            if pk:
                results.append((", ".join(pk),) + pip_install(pk, log, lambda: self.cancel_flag))
            if "ffmpeg" in want and not self.cancel_flag:
                results.append(("ffmpeg",) + download_ffmpeg(
                    log, lambda d, t: put(("prog", d, t)), lambda: self.cancel_flag))
        except Exception as exc:  # noqa: BLE001
            log(f"Váratlan hiba: {type(exc).__name__}: {exc}")
        put(("done", results))

    def poll(self):
        try:
            while True:
                item = self.q.get_nowait()
                if item[0] == "log":
                    self.say(item[1])
                elif item[0] == "prog" and item[2] > 0:
                    self.prog.stop()
                    self.prog.configure(mode="determinate", maximum=item[2], value=item[1])
                else:
                    if item[0] == "done":
                        self.finish(item[1])
                        return
        except queue.Empty:
            pass
        self.after(100, self.poll)

    def finish(self, results):
        self.running = False
        self.prog.stop()
        self.prog.configure(mode="determinate", value=0)
        for name, ok, msg in results:
            self.say(f"{'✓' if ok else '✗'} {name}: {msg}")
        self.go_btn.state(["!disabled"])
        self.close_btn.state(["!disabled"])
        self.cancel_btn.state(["disabled"])
        self.refresh_status()
        if any(ok for _, ok, _ in results) and self.status["numpy"] and (
                self.status["miniaudio"] or self.status["ffmpeg"]):
            self.say("Kész. A hangminta mód használható, újraindítás nem kell: jelöld be a főablakban.")

    def close(self):
        if self.running:
            return          # futó telepítés közben nem zárható be: előbb Megszakítás
        try:
            self.grab_release()
        except tk.TclError:
            pass
        self.destroy()


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"{APP_NAME} v{__version__}")
        self.set_icon()
        self.geometry("1120x720")
        self.minsize(860, 500)

        self.items, self.root_dir = [], None
        self.skipped = 0
        self.busy = False
        self.pending = False
        self.cancel_flag = False

        self.dir_var = tk.StringVar()
        self.recursive_var = tk.BooleanVar(value=True)
        self.mode_vars = {key: tk.BooleanVar(value=(key == "tag")) for key in MODE_LABELS}
        self.combine_var = tk.StringVar(value="and")
        self.use_tol = tk.BooleanVar(value=True)
        self.tol_var = tk.StringVar(value="3")
        self.thr_var = tk.StringVar(value="60")
        self.keep_var = tk.StringVar(value="Legmagasabb bitráta")
        self.only_var = tk.BooleanVar(value=False)
        self.status_var = tk.StringVar(value="Válassz ki egy mappát.")

        pad = {"padx": 8, "pady": 4}
        top = ttk.Frame(self)
        top.pack(fill="x", **pad)
        top.columnconfigure(1, weight=1)
        ttk.Label(top, text="Zenei mappa:").grid(row=0, column=0, sticky="w")
        ttk.Entry(top, textvariable=self.dir_var, state="readonly").grid(row=0, column=1, sticky="ew", padx=6)
        self.open_btn = ttk.Button(top, text="Mappa kiválasztása…", command=self.pick)
        self.open_btn.grid(row=0, column=2)
        self.rescan_btn = ttk.Button(top, text="Újraolvasás", command=self.rescan)
        self.rescan_btn.grid(row=0, column=3, padx=(6, 0))
        ttk.Checkbutton(top, text="Almappákkal együtt", variable=self.recursive_var).grid(
            row=1, column=1, sticky="w", padx=6)

        opt = ttk.LabelFrame(self, text="Mi számítson duplikációnak? (több szempont is bejelölhető)")
        opt.pack(fill="x", **pad)
        for key, text in MODE_LABELS.items():
            ttk.Checkbutton(opt, text=text, variable=self.mode_vars[key],
                            command=self.on_mode).pack(anchor="w", padx=10, pady=1)
        crow = ttk.Frame(opt)
        crow.pack(fill="x", padx=10, pady=(2, 0))
        ttk.Label(crow, text="Több szempont esetén:").pack(side="left")
        self.and_rb = ttk.Radiobutton(crow, text="ÉS - mindegyik szerint egyezzen (szigorúbb)",
                                      value="and", variable=self.combine_var, command=self.regroup)
        self.and_rb.pack(side="left", padx=8)
        self.or_rb = ttk.Radiobutton(crow, text="VAGY - elég, ha bármelyik szerint egyezik (több találat)",
                                     value="or", variable=self.combine_var, command=self.regroup)
        self.or_rb.pack(side="left", padx=8)
        self.and_rb.state(["disabled"])
        self.or_rb.state(["disabled"])
        row = ttk.Frame(opt)
        row.pack(fill="x", padx=10, pady=4)
        self.tol_chk = ttk.Checkbutton(row, text="Csak akkor, ha a hossz eltérése legfeljebb",
                                       variable=self.use_tol, command=self.regroup)
        self.tol_chk.pack(side="left")
        sp = self.tol_spin = ttk.Spinbox(row, from_=0, to=600, width=5, textvariable=self.tol_var,
                                         command=self.regroup)
        sp.pack(side="left", padx=4)
        sp.bind("<Return>", lambda e: self.regroup())
        sp.bind("<FocusOut>", lambda e: self.regroup())
        ttk.Label(row, text="mp").pack(side="left")
        ttk.Label(row, text="     Melyiket tartsa meg:").pack(side="left")
        cb = ttk.Combobox(row, textvariable=self.keep_var, state="readonly", width=22,
                          values=["Legmagasabb bitráta", "Leghosszabb", "Legnagyobb fájlméret",
                                  "Az első (ábécé szerint)"])
        cb.pack(side="left", padx=4)
        cb.bind("<<ComboboxSelected>>", lambda e: self.regroup())

        row2 = ttk.Frame(opt)
        row2.pack(fill="x", padx=10, pady=(0, 4))
        ttk.Label(row2, text="Hangminta módban - hasonlósági küszöb:").pack(side="left")
        self.thr_spin = ttk.Spinbox(row2, from_=30, to=100, width=5, textvariable=self.thr_var,
                                    command=self.regroup)
        self.thr_spin.pack(side="left", padx=4)
        self.thr_spin.bind("<Return>", lambda e: self.regroup())
        self.thr_spin.bind("<FocusOut>", lambda e: self.regroup())
        self.thr_spin.state(["disabled"])
        ttk.Label(row2, text="%   (100% = azonos hang; kisebb érték több találatot ad)").pack(side="left")

        mid = ttk.Frame(self)
        mid.pack(fill="both", expand=True, **pad)
        cols = ("state", "group", "artist", "title", "bitrate", "length", "size", "sim", "source",
                "file", "folder")
        heads = ("Állapot", "Csop.", "Előadó", "Cím", "Bitráta", "Hossz", "Méret", "Hasonl.", "Forrás",
                 "Fájlnév", "Mappa")
        widths = (70, 45, 140, 180, 85, 55, 70, 60, 75, 220, 200)
        self.tree = ttk.Treeview(mid, columns=cols, show="headings", selectmode="browse")
        for c, h, w in zip(cols, heads, widths):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=w, anchor="w", stretch=(c in ("artist", "title", "file", "folder")))
        ys = ttk.Scrollbar(mid, command=self.tree.yview)
        self.tree.configure(yscrollcommand=ys.set)
        self.tree.pack(side="left", fill="both", expand=True)
        ys.pack(side="right", fill="y")
        self.tree.tag_configure("remove", foreground="#b00020")
        self.tree.tag_configure("keepdup", foreground="#1a7f37")
        self.tree.bind("<Double-1>", self.toggle)

        bot = ttk.Frame(self)
        bot.pack(fill="x", **pad)
        ttk.Checkbutton(bot, text="Csak a duplikációk mutatása", variable=self.only_var,
                        command=self.refresh).pack(side="left")
        self.cancel_btn = ttk.Button(bot, text="Megszakítás", command=self.do_cancel)
        self.cancel_btn.state(["disabled"])
        self.cancel_btn.pack(side="right")
        self.prog = ttk.Progressbar(bot, length=200)
        self.prog.pack(side="right", padx=8)

        act = ttk.Frame(self)
        act.pack(fill="x", padx=8, pady=(0, 4))
        self.del_btn = ttk.Button(act, text="Törlendők végleges törlése…", command=self.delete)
        self.del_btn.pack(side="right")
        self.move_btn = ttk.Button(act, text="Törlendők áthelyezése…", command=self.move)
        self.move_btn.pack(side="right", padx=8)
        self.csv_btn = ttk.Button(act, text="Lista mentése CSV-be…", command=self.export_csv)
        self.csv_btn.pack(side="right")
        ttk.Button(act, text="Névjegy…", command=self.about).pack(side="left")
        ttk.Button(act, text="Külső összetevők…", command=self.open_deps).pack(side="left", padx=8)

        ttk.Label(self, textvariable=self.status_var).pack(fill="x", padx=10, pady=(0, 2))
        ttk.Label(self, foreground="#666",
                  text="Tipp: dupla kattintással egy sor állapotát kézzel átkapcsolhatod "
                       "(marad / törlendő). Ajánlott az áthelyezés: a fájlok így visszaállíthatók."
                  ).pack(fill="x", padx=10, pady=(0, 6))
        self._deps_win = None
        self.after(600, self.first_run_check)

    # ---------------------------------------------------------- külső összetevők
    def first_run_check(self):
        """Első indításkor egyszer felajánlja a hiányzó összetevők telepítését (utána csak kérésre)."""
        settings = load_settings()
        if settings.get("deps_prompt_done"):
            return
        settings["deps_prompt_done"] = True
        save_settings(settings)
        if not all(dependency_status().values()):
            self.open_deps()

    def open_deps(self):
        if self._deps_win is not None and self._deps_win.winfo_exists():
            self._deps_win.lift()
            return
        self._deps_win = DepsDialog(self)

    # ---------------------------------------------------------- ikon, névjegy
    def set_icon(self):
        try:
            self._icon = tk.PhotoImage(data=ICON_PNG_B64)   # referencia kell, különben eltűnik
            self.iconphoto(True, self._icon)
        except tk.TclError:
            pass

    def about(self):
        def have(mod):
            try:
                __import__(mod)
                return "van"
            except Exception:  # noqa: BLE001
                return "nincs"
        lines = [f"{APP_NAME}  v{__version__}", "",
                 f"Python: {sys.version.split()[0]} ({sys.platform}, {struct.calcsize('P') * 8} bites)",
                 f"numpy: {have('numpy')}   miniaudio: {have('miniaudio')}   "
                 f"ffmpeg: {find_ffmpeg() or 'nincs'}",
                 f"Processzormagok: {os.cpu_count() or '?'}",
                 f"Hangminta-gyorsítótár: {CACHE_FILE}", "",
                 "A változtatások listája a CHANGELOG.md fájlban található."]
        messagebox.showinfo("Névjegy", "\n".join(lines))

    # ---------------------------------------------------------- betöltés
    def pick(self):
        p = filedialog.askdirectory(title="Zenei mappa kiválasztása",
                                    initialdir=self.dir_var.get() or str(Path.home()))
        if p:
            self.load(Path(p))

    def rescan(self):
        if self.root_dir:
            self.load(self.root_dir)

    def load(self, root: Path):
        self.set_busy(True)
        self.root_dir = root
        self.dir_var.set(str(root))
        self.status_var.set("Mappa bejárása…")
        self.update()
        try:
            paths = scan_folder(root, self.recursive_var.get())
        except OSError as exc:
            self.set_busy(False)
            messagebox.showerror("Hiba", f"A mappa nem olvasható:\n{exc}")
            return
        self.items = []
        total = max(len(paths), 1)
        self.prog.configure(maximum=total, value=0)
        for i, p in enumerate(paths):
            self.items.append(build_item(i, p, root))
            if i % 15 == 0:
                self.prog.configure(value=i)
                self.status_var.set(f"Beolvasás… {i}/{len(paths)}")
                self.update()
        self.prog.configure(value=total)
        self.set_busy(False)
        self.pending = False
        if not self.items:
            self.refresh()
            self.status_var.set("A mappában nem található zenei fájl.")
            return
        self.regroup()

    # ---------------------------------------------------------- csoportosítás
    def settings(self):
        try:
            tol = max(0, int(float(self.tol_var.get()))) if self.use_tol.get() else None
        except ValueError:
            tol = 3
        keep = {"Legmagasabb bitráta": "bitrate", "Leghosszabb": "length",
                "Legnagyobb fájlméret": "size"}.get(self.keep_var.get(), "first")
        try:
            thr = min(100.0, max(1.0, float(self.thr_var.get())))
        except ValueError:
            thr = 60.0
        return self.selected_modes(), tol, keep, thr, self.combine_var.get()

    def selected_modes(self):
        return [key for key, var in self.mode_vars.items() if var.get()]

    def set_busy(self, flag):
        self.busy = flag
        st = ["disabled"] if flag else ["!disabled"]
        for b in (self.open_btn, self.rescan_btn, self.del_btn, self.move_btn, self.csv_btn):
            b.state(st)

    def update_mode_widgets(self):
        modes = self.selected_modes()
        # a hossz-tűrés a tag / fájlnév / hangminta módban számít, a tartalom-hash-nél nem
        st = ["!disabled"] if any(m in ("tag", "name", "sim") for m in modes) else ["disabled"]
        self.tol_chk.state(st)
        self.tol_spin.state(st)
        self.thr_spin.state(["!disabled"] if "sim" in modes else ["disabled"])
        cst = ["!disabled"] if len(modes) >= 2 else ["disabled"]
        self.and_rb.state(cst)
        self.or_rb.state(cst)

    def on_mode(self):
        self.update_mode_widgets()
        self.regroup()

    def do_cancel(self):
        self.cancel_flag = True

    def hash_progress(self, done, total, label="Tartalom összehasonlítása"):
        self.prog.configure(maximum=max(total, 1), value=done)
        self.status_var.set(f"{label}… {done}/{total}")
        self.update()
        if self.cancel_flag:
            raise Cancelled()

    def regroup(self):
        if not self.items:
            return
        if self.busy:  # épp számol: a változtatást a végén érvényesítjük
            self.pending = True
            return
        modes, tol, keep, thr, combine = self.settings()
        if not modes:  # nincs bejelölt szempont: nincs találat
            for it in self.items:
                it.group, it.remove, it.sim = 0, False, 0.0
            self.skipped = 0
            self.refresh()
            return
        heavy = any(m in HASH_MODES or m == "sim" for m in modes)
        done = True
        if heavy:
            self.cancel_flag = False
            self.set_busy(True)
            self.cancel_btn.state(["!disabled"])
        try:
            self.skipped = find_duplicates(self.items, modes, tol, keep, thr=thr, combine=combine,
                                           progress=self.hash_progress if heavy else None)
        except Cancelled:
            done = False
            self.status_var.set("Megszakítva - az eredmény nem változott.")
        except MissingDeps as exc:
            done = False
            if exc.fixable:
                if messagebox.askyesno("Hiányzó összetevő", str(exc) + "\n\nMegnyissam a Külső "
                                       "összetevők ablakot, ahol letölthetők és telepíthetők?"):
                    self.after(150, self.open_deps)
            else:
                messagebox.showerror("Hiányzó csomag", str(exc))
            self.mode_vars["sim"].set(False)  # a hiányzó csomagot csak a hangminta mód igényli
            if not self.selected_modes():
                self.mode_vars["tag"].set(True)
            self.update_mode_widgets()
            self.pending = True  # visszaváltunk az alap módra, és újraszámolunk
        finally:
            if heavy:
                self.cancel_btn.state(["disabled"])
                self.set_busy(False)
        if done:
            self.refresh()
        if self.pending:
            self.pending = False
            self.regroup()

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        rows = self.items
        if self.only_var.get():
            rows = sorted((i for i in self.items if i.group), key=lambda i: (i.group, i.index))
        for it in rows:
            self.tree.insert("", "end", iid=str(it.index), values=self.row(it), tags=self.tags(it))
        self.update_status()

    def row(self, it):
        return ("törlendő" if it.remove else "marad", it.group or "", it.artist, it.title,
                fmt_br(it), fmt_dur(it.duration), fmt_size(it.size),
                f"{it.sim:.0f}%" if it.sim else "", it.source, it.fname, it.folder)

    @staticmethod
    def tags(it):
        if it.remove:
            return ("remove",)
        return ("keepdup",) if it.group else ()

    def update_status(self):
        if not self.selected_modes():
            self.status_var.set("Jelölj be legalább egy szempontot a kereséshez.")
            return
        rem = sum(1 for i in self.items if i.remove)
        groups = len({i.group for i in self.items if i.group})
        saved = sum(i.size for i in self.items if i.remove)
        msg = (f"Összes: {len(self.items)}  |  duplikáció-csoport: {groups}  |  "
               f"marad: {len(self.items) - rem}  |  törlendő: {rem} ({saved / 1048576:.1f} MB)")
        if self.skipped:
            msg += (f"  |  nem vizsgálható (nincs előadó/cím, olvashatatlan, nem dekódolható "
                    f"vagy túl rövid fájl): {self.skipped}")
        self.status_var.set(msg)

    def toggle(self, event):
        iid = self.tree.identify_row(event.y)
        if not iid:
            return
        it = self.items[int(iid)]
        it.remove = not it.remove
        self.tree.item(iid, values=self.row(it), tags=self.tags(it))
        self.update_status()

    # ---------------------------------------------------------- műveletek
    def _check_ready(self):
        if not self.items:
            messagebox.showinfo("Nincs adat", "Előbb válassz ki egy mappát.")
            return None
        n = sum(1 for i in self.items if i.remove and i.exists)
        if not n:
            messagebox.showinfo("Nincs törlendő", "Nincs törlendőnek jelölt fájl.")
            return None
        bad = groups_fully_removed(self.items)
        if bad:
            messagebox.showwarning(
                "Egy csoportból sem maradna fájl",
                "Ezekben a csoportokban minden fájl törlendőnek van jelölve: "
                + ", ".join(str(g) for g in sorted(bad)[:15])
                + ("…" if len(bad) > 15 else "")
                + "\n\nKapcsold vissza legalább az egyiket \"marad\" állapotra (dupla kattintás).")
            return None
        return n

    def move(self):
        n = self._check_ready()
        if not n:
            return
        default = self.root_dir / DUP_DIR_NAME
        p = filedialog.askdirectory(title="Hová helyezzem át a duplikációkat?",
                                    initialdir=str(self.root_dir), mustexist=False)
        target = Path(p) if p else None
        if target is None:
            return
        if is_inside(target, self.root_dir) and is_inside(self.root_dir, target):
            target = default  # a gyökérmappa maga: ne keveredjenek az eredeti fájlok közé
        problem = check_move_target(self.items, target)
        if problem:
            messagebox.showwarning("Nem megfelelő célmappa", problem)
            return
        if not messagebox.askyesno("Áthelyezés",
                                   f"{n} fájl áthelyezése ide:\n{target}\n\n"
                                   "Az almappa-szerkezet megmarad, a célmappa pedig a további "
                                   "keresésekből automatikusan kimarad. Folytassam?"):
            return
        moved, errors = move_removed(self.items, self.root_dir, target)
        self._report("Áthelyezve", moved, errors)

    def delete(self):
        n = self._check_ready()
        if not n:
            return
        size = sum(i.size for i in self.items if i.remove and i.exists) / 1048576
        if not messagebox.askyesno(
                "Végleges törlés",
                f"{n} fájl ({size:.1f} MB) VÉGLEGESEN törlődik, nem kerül a Lomtárba.\n\n"
                "Biztosan törlöd?", icon="warning", default="no"):
            return
        done, errors = delete_removed(self.items)
        self._report("Törölve", done, errors)

    def _report(self, verb, count, errors):
        msg = f"{verb}: {count} fájl."
        if errors:
            msg += f"\n\nHiba ({len(errors)}):\n" + "\n".join(errors[:10])
            if len(errors) > 10:
                msg += "\n…"
        (messagebox.showwarning if errors else messagebox.showinfo)("Kész", msg)
        self.rescan()

    def export_csv(self):
        if not self.items:
            messagebox.showinfo("Mentés", "Előbb válassz ki egy mappát.")
            return
        p = filedialog.asksaveasfilename(
            title="Lista mentése", defaultextension=".csv", initialfile="duplikaciok.csv",
            filetypes=[("CSV", "*.csv"), ("Minden fájl", "*.*")])
        if not p:
            return
        rows = sorted((i for i in self.items if i.group), key=lambda i: (i.group, i.index))
        try:
            with open(p, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f, delimiter=";")
                w.writerow(["Állapot", "Csoport", "Előadó", "Cím", "Bitráta (kbps)", "Hossz (mp)",
                            "Méret (bájt)", "Hasonlóság (%)", "Forrás", "Elérési út"])
                for it in rows:
                    w.writerow(["törlendő" if it.remove else "marad", it.group, it.artist, it.title,
                                it.bitrate or "", round(it.duration) if it.duration else "",
                                it.size, round(it.sim) if it.sim else "", it.source, str(it.path)])
        except OSError as exc:
            messagebox.showerror("Hiba", f"Nem sikerült menteni:\n{exc}")
            return
        messagebox.showinfo("Kész", f"Mentve: {p}\n\n{len(rows)} sor.")


if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()   # exe-ben (PyInstaller) a több processzes számoláshoz kell
    if "--version" in sys.argv[1:]:
        print(f"{APP_NAME} {__version__}")
        sys.exit(0)
    if os.name == "nt":                # a tálcán a saját ikon jelenjen meg, ne a Python-é
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(f"{APP_ID}.{__version__}")
        except Exception:  # noqa: BLE001
            pass
    App().mainloop()
