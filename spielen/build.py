#!/usr/bin/env python3
"""Nach jeder Änderung im Ordner spielen/ einmal ausführen: python3 spielen/build.py
Trägt Dateiliste und Version in sw.js ein. Nur so bekommen Spieler, die das Spiel offline gespeichert haben, das Update."""
import glob, hashlib, json, os, re
os.chdir(os.path.dirname(os.path.abspath(__file__)))
files = ["index.html", "engine.js", "manifest.webmanifest"] + sorted(glob.glob("icon-*.png") + glob.glob("fonts/*.woff") + glob.glob("sounds/*.mp3"))
version = hashlib.sha256(b"".join(f.encode() + open(f, "rb").read() for f in files)).hexdigest()[:10]
text = open("sw.js", encoding="utf-8").read()
text = re.sub(r"const VERSION = .*", f"const VERSION = '{version}';", text)
text = re.sub(r"const FILES = .*", "const FILES = " + json.dumps(["./"] + files[1:]) + ";", text)
open("sw.js", "w", encoding="utf-8").write(text)
print("Version", version, "mit", len(files), "Dateien")
