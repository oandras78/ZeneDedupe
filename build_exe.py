#!/usr/bin/env python3
"""Exe készítése PyInstallerrel: ikon és verzióadatok automatikusan, a program __version__-jéből.

Az exe annyi bites, ahány bites Pythonnal építed. A fájlnév tartalmazza: ...-x64.exe / ...-x86.exe.

Használat (Windowson, a program mappájából):
    python build_exe.py            az éppen használt Python bitszámának megfelelő exe
    python build_exe.py --both     64 ÉS 32 bites exe, a Windows "py" indítóval megkeresett Pythonokkal
    python build_exe.py --dry-run  csak a verziófájlt írja ki és kiírja a parancsot, nem épít
                                   (a --both mellé is tehető)

Előfeltétel minden használt Pythonban: pip install pyinstaller numpy miniaudio
(32 bites Pythonhoz a numpy-nak nincs kiadott csomagja: az ilyen exe hangminta mód nélkül készül.)
"""
import platform
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "zene_dupe_kereso.py"
ICO = HERE / "zene_dupe_kereso.ico"
NAME = "ZeneDuplikacioKereso"


def read_version():
    m = re.search(r'^__version__\s*=\s*"(\d+)\.(\d+)\.(\d+)"', SRC.read_text(encoding="utf-8"), re.M)
    if not m:
        sys.exit('Nem találom a __version__ = "x.y.z" sort a programban.')
    return tuple(int(x) for x in m.groups())


def arch_tag():
    if platform.machine().lower() in ("arm64", "aarch64"):
        return "arm64"
    return "x64" if struct.calcsize("P") == 8 else "x86"


def version_info_text(v, exe_name, arch):
    vs = ".".join(map(str, v))
    fv = ", ".join(map(str, v + (0,)))
    # csak ASCII karakter: így minden PyInstaller-verzió hibátlanul beolvassa
    return f"""# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(filevers=({fv}), prodvers=({fv}), mask=0x3f, flags=0x0,
                    OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040E04B0', [
      StringStruct('CompanyName', ''),
      StringStruct('FileDescription', 'Zenei duplikacio kereso ({arch})'),
      StringStruct('FileVersion', '{vs}.0'),
      StringStruct('InternalName', '{NAME}'),
      StringStruct('OriginalFilename', '{exe_name}'),
      StringStruct('ProductName', 'Zenei duplikacio kereso'),
      StringStruct('ProductVersion', '{vs}.0')])]),
    VarFileInfo([VarStruct('Translation', [1038, 1200])])
  ]
)
"""


def have(mod):
    try:
        __import__(mod)
        return True
    except Exception:  # noqa: BLE001
        return False


def build_one(dry):
    v = read_version()
    vs = ".".join(map(str, v))
    arch = arch_tag()
    out_name = f"{NAME}-{vs}-{arch}"
    info = HERE / f"version_info_{arch}.txt"
    info.write_text(version_info_text(v, out_name + ".exe", arch), encoding="utf-8")

    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", "--windowed",
           "--name", out_name, "--icon", str(ICO), "--version-file", str(info),
           "--distpath", str(HERE / "dist"), "--workpath", str(HERE / "build" / arch),
           "--specpath", str(HERE / "build" / arch)]
    if have("miniaudio"):
        cmd += ["--collect-all", "miniaudio"]
    if not (have("numpy") and have("miniaudio")):
        extra = ""
        if arch == "x86":
            extra = " (32 bites Pythonhoz a numpy-nak nincs kiadott csomagja, ez várható)"
        print(f"FIGYELEM: a numpy és/vagy a miniaudio nincs telepítve, ezért ez az exe hangminta mód "
              f"nélkül készül{extra}.\nTelepítés: {sys.executable} -m pip install numpy miniaudio\n")
    cmd.append(str(SRC))

    print(f"Verzió: {vs}   architektúra: {arch}   kimenet: dist\\{out_name}.exe")
    if dry:
        print("(dry-run) parancs:\n  " + " ".join(f'"{c}"' if " " in c else c for c in cmd))
        return 0
    return subprocess.call(cmd)


def build_both(dry):
    """A Windows "py" indítóval a 64 és a 32 bites Python is: mindegyik a saját exe-jét építi."""
    py = shutil.which("py")
    if not py:
        sys.exit('A --both a Windows "py" indítót igényli (a python.org telepítője felteszi). '
                 "Anélkül futtasd a szkriptet külön a két Pythonnal.")
    me = str(Path(__file__).resolve())
    results = {}
    for bits, label in (("64", "x64"), ("32", "x86")):
        sel = f"-3-{bits}"
        if subprocess.run([py, sel, "-c", "pass"], capture_output=True).returncode != 0:
            results[label] = "kihagyva: nincs telepítve " + bits + " bites Python 3"
            continue
        print(f"\n===== {label}: {py} {sel} =====")
        rc = subprocess.call([py, sel, me] + (["--dry-run"] if dry else []))
        results[label] = "kész" if rc == 0 else (
            f"HIBA (kód {rc}); ellenőrizd: py {sel} -m pip install pyinstaller numpy miniaudio")
    print("\nÖsszegzés:")
    for label, text in results.items():
        print(f"  {label}: {text}")
    return 0 if all(t == "kész" or t.startswith("kihagyva") for t in results.values()) else 1


def main():
    dry = "--dry-run" in sys.argv[1:]
    sys.exit(build_both(dry) if "--both" in sys.argv[1:] else build_one(dry))


if __name__ == "__main__":
    main()
