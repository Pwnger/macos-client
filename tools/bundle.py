"""Makes Pwnger.app out of the program and everything it needs from Homebrew:
    python3 tools/bundle.py <pwnger> <lyrebird> <Pwnger.app>"""
import pathlib
import re
import shutil
import subprocess
import sys
import tomllib

ROOT = pathlib.Path(__file__).resolve().parent.parent
program, lyrebird, app = map(pathlib.Path, sys.argv[1:])
brew = pathlib.Path(subprocess.run(["brew", "--prefix"], check=True, capture_output=True, text=True).stdout.strip())
inside = {name: app / "Contents" / name for name in ("MacOS", "Frameworks", "Resources")}
for folder in inside.values():
    folder.mkdir(parents=True)


def libraries(file):
    """What it loads, without its own name and without what belongs to macOS."""
    lines = subprocess.run(["otool", "-L", file], check=True, capture_output=True, text=True).stdout.splitlines()[1:]
    names = [line.split(" (")[0].strip() for line in lines]
    return [n for n in names if not n.startswith(("/usr/lib/", "/System/")) and pathlib.Path(n).name != file.name]


def find(name, near):
    """The file behind a name; `near` is the folder of the one that asks."""
    tail = re.sub(r"^@(rpath|loader_path|executable_path)/", "", name)
    for place in (pathlib.Path(name), near / tail, brew / "lib" / pathlib.Path(name).name):
        if place.is_absolute() and place.exists():
            return place.resolve()
    sys.exit(f"not found: {name}")


shutil.copy(program, inside["MacOS"] / "pwnger")
shutil.copy(lyrebird, inside["MacOS"] / "lyrebird")
todo, taken = [(inside["MacOS"] / "pwnger", program.resolve().parent)], {}
while todo:
    file, near = todo.pop()
    change = []
    for name in libraries(file):
        source, short = find(name, near), pathlib.Path(name).name
        if short not in taken:
            taken[short] = source
            copy = inside["Frameworks"] / short
            shutil.copy(source, copy)
            copy.chmod(0o755)
            todo.append((copy, source.parent))
        change += ["-change", name, f"@executable_path/../Frameworks/{short}"]
    if file.parent == inside["Frameworks"]:
        change += ["-id", f"@executable_path/../Frameworks/{file.name}"]
    if change:
        subprocess.run(["install_name_tool", *change, file], check=True, stderr=subprocess.DEVNULL)

share = inside["Resources"] / "share"
schemas = share / "glib-2.0/schemas"
schemas.mkdir(parents=True)
shutil.copy(brew / "share/glib-2.0/schemas/gschemas.compiled", schemas)
for theme in ("hicolor/index.theme", "Adwaita/index.theme"):
    (share / "icons" / theme).parent.mkdir(parents=True)
    shutil.copy(brew / "share/icons" / theme, share / "icons" / theme)
shutil.copytree(brew / "share/icons/Adwaita/symbolic", share / "icons/Adwaita/symbolic")

for keg in {pathlib.Path(*source.parts[: source.parts.index("Cellar") + 3]) for source in taken.values()}:
    for text in keg.iterdir():
        if text.is_file() and re.match(r"(COPYING|LICEN[CS]E)", text.name, re.I):
            place = inside["Resources"] / "licenses" / keg.parent.name
            place.mkdir(parents=True, exist_ok=True)
            shutil.copy(text, place)
shutil.copy(ROOT / "LICENSE", inside["Resources"] / "LICENSE.txt")
shutil.copy(ROOT / "assets/pwnger.icns", inside["Resources"])
version = tomllib.loads((ROOT / "Cargo.toml").read_text())["package"]["version"]
(app / "Contents/Info.plist").write_text((ROOT / "assets/Info.plist").read_text().replace("@VERSION@", version))
size = sum(f.stat().st_size for f in app.rglob("*") if f.is_file())
print(f"{len(taken)} libraries, {size / 1e6:.0f} MB in all")
