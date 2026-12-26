import ctypes, hashlib, json, os, queue, re, shutil, shlex, threading, time, zipfile
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, simpledialog, ttk
import urllib.error
import urllib.request
import socket
import subprocess
import tempfile
import urllib.parse
import random
import webbrowser
from tkinter import font as tkfont

try:
    from PIL import Image, ImageDraw, ImageOps, ImageTk
except ImportError:
    Image = None

try:
    import requests
except ImportError:
    requests = None

VERSION = "1.0.0"
GITHUB_URL = "https://github.com/USERNAME/ModHub"
APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(APP_DIR, "games_db.json")
CACHE_FILE = os.path.join(APP_DIR, "api_cache.json")
PROFILES_FILE = os.path.join(APP_DIR, "profiles.json")
BG, CARD, LINE, FG, MUTED = "#111317", "#181b20", "#272b33", "#f3f4f6", "#8b949e"
BLUE, HOVER = "#2563eb", "#1d4ed8"
SKIP_DIRS = {"windows", "system32", "syswow64", "winsxs", "programdata", "$recycle.bin",
             "system volume information", "node_modules", ".git", "mods_backup", "config_backup", "appdata"}

_GAMES = {
 "Minecraft": (0, "Minecraft.exe,MinecraftLauncher.exe,javaw.exe", ".jar", "mods",
     {"data_root": "%APPDATA%/.minecraft", "paths": ["%APPDATA%/.minecraft"], "alias": ["minecraft"]}),
 "GTA V": (271590, "GTA5.exe", ".asi,.oiv,.rpf,.ini,.dll,.cs,.vb", ".", {"manual": [".oiv", ".rpf"], "alias": ["gta"]}),
 "Geometry Dash": (322170, "GeometryDash.exe", ".geode,.dll", "geode/mods", {}),
 "Euro Truck Simulator 2": (227300, "eurotrucks2.exe", ".scs", "mod",
     {"data_root": "%DOCS%/Euro Truck Simulator 2", "paths": ["%DOCS%/Euro Truck Simulator 2"]}),
 "Terraria": (105600, "tModLoader.exe,Terraria.exe", ".tmod", "Mods",
     {"data_root": "%DOCS%/My Games/Terraria/tModLoader"}),
 "Skyrim Special Edition": (489830, "SkyrimSE.exe", ".esp,.esm,.bsa", "Data", {"partial": True, "alias": ["skyrim"]}),
 "Fallout 4": (377160, "Fallout4.exe", ".esp,.esm,.ba2", "Data", {"partial": True, "alias": ["fallout 4", "fallout4"]}),
 "Cyberpunk 2077": (1091500, "Cyberpunk2077.exe", ".archive,.reds", "archive/pc/mod",
     {"up": 2, "manual": [".reds"], "alias": ["cyberpunk"]}),
 "The Witcher 3": (292030, "witcher3.exe", ".bundle,.w3strings", "mods", {"up": 2, "manual": True, "alias": ["witcher"]}),
 "Stardew Valley": (413150, "StardewModdingAPI.exe,Stardew Valley.exe", ".dll,.json", "Mods",
     {"manual": True, "alias": ["stardew"]}),
 "Garry's Mod": (4000, "gmod.exe,hl2.exe", ".gma", "garrysmod/addons", {"check": "garrysmod"}),
 "Half-Life 2": (220, "hl2.exe", ".vpk", "hl2/custom", {"check": "hl2"}),
 "BeamNG.drive": (284160, "BeamNG.drive.exe", ".zip", "mods", {"alias": ["beamng"]}),
 "Assetto Corsa": (244210, "acs.exe", ".zip,.kn5", "content", {"partial": True, "manual": True, "alias": ["assetto"]}),
 "S.T.A.L.K.E.R.": (4500, "xrEngine.exe", ".db,.xdb", "gamedata",
     {"up": 1, "partial": True, "manual": True, "alias": ["stalker"]}),
 "Hollow Knight": (367520, "hollow_knight.exe", ".dll", "hollow_knight_Data/Managed/Mods",
     {"manual": True, "alias": ["hollow"]}),
 "Subnautica": (264710, "Subnautica.exe", ".dll", "BepInEx/plugins", {}),
 "Valheim": (892970, "valheim.exe", ".dll", "BepInEx/plugins", {}),
 "RimWorld": (294100, "RimWorldWin64.exe", ".xml,.dll", "Mods", {"manual": True}),
 "Lethal Company": (1966720, "Lethal Company.exe", ".dll", "BepInEx/plugins", {"alias": ["lethal"]}),
}
_M, _P = {"manual": True}, {"partial": True}
def _d(root, **more):
    return dict(more, data_root=root)
for _row in (
 (1118200, "People Playground", "People Playground.exe", ".zip", "Mods", _M),
 (1167630, "Teardown", "teardown.exe", ".zip", "mods", _d("%DOCS%/Teardown", manual=True)),
 (516750, "My Summer Car", "mysummercar.exe", ".dll", "Mods", {}),
 (1248130, "Farming Simulator 22", "FarmingSimulator2022.exe", ".zip", "mods",
     _d("%DOCS%/My Games/FarmingSimulator2022", alias=["farming"])),
 (1465360, "SnowRunner", "SnowRunner.exe", ".pak,.zip", "mods", _M),
 (270880, "American Truck Simulator", "amtrucks.exe", ".scs", "mod", _d("%DOCS%/American Truck Simulator")),
 (108600, "Project Zomboid", "ProjectZomboid64.exe", ".zip", "mods",
     _d("%USERPROFILE%/Zomboid", manual=True, alias=["zomboid"])),
 (221100, "DayZ", "DayZ_x64.exe", ".pbo", "addons", _M),
 (107410, "Arma 3", "arma3_x64.exe", ".pbo", "addons", _M),
 (251570, "7 Days to Die", "7DaysToDie.exe", ".zip", "Mods", _M),
 (250900, "The Binding of Isaac: Rebirth", "isaac-ng.exe", ".zip", "mods", {"manual": True, "alias": ["isaac"]}),
 (588650, "Dead Cells", "deadcells.exe", ".pak", "mods", _M),
 (646570, "Slay the Spire", "SlayTheSpire.exe", ".jar", "mods", {"alias": ["spire"]}),
 (322330, "Don't Starve Together", "dontstarve_steam_x64.exe", ".zip", "mods", {"manual": True, "up": 1, "alias": ["starve"]}),
 (427520, "Factorio", "factorio.exe", ".zip", "mods", _d("%APPDATA%/Factorio")),
 (526870, "Satisfactory", "FactoryGame.exe", ".pak,.zip", "FactoryGame/Mods", _M),
 (220200, "Kerbal Space Program", "KSP_x64.exe", ".zip", "GameData", {"manual": True, "partial": True, "alias": ["kerbal"]}),
 (255710, "Cities: Skylines", "Cities.exe", ".dll,.crp", "Files/Mods", {"manual": True, "alias": ["skylines"]}),
 (261550, "Mount & Blade II: Bannerlord", "Bannerlord.exe", ".zip", "Modules", {"manual": True, "partial": True, "up": 2, "alias": ["bannerlord"]}),
 (1245620, "Elden Ring", "eldenring.exe", ".dll,.bin", "mod", _M),
 (374320, "Dark Souls III", "DarkSoulsIII.exe", ".dll,.dcx", "mod", {"manual": True, "alias": ["dark souls"]}),
 (550, "Left 4 Dead 2", "left4dead2.exe", ".vpk", "left4dead2/addons", {"alias": ["left4dead"]}),
 (620, "Portal 2", "portal2.exe", ".vpk", "portal2/addons", {"alias": ["portal"]}),
 (22380, "Fallout: New Vegas", "FalloutNV.exe", ".esp,.esm,.bsa", "Data", {"partial": True, "alias": ["new vegas"]}),
 (22330, "The Elder Scrolls IV: Oblivion", "Oblivion.exe", ".esp,.esm,.bsa", "Data", {"partial": True, "alias": ["oblivion"]})):
    _GAMES[_row[1]] = (_row[0],) + _row[2:]
_MC = ["https://static0.gamerantimages.com/wordpress/wp-content/uploads/2026/08/"
       "minecraft-modern-key-art-1.jpg?w=1600&h=900&fit=crop",
       "https://www.minecraft.net/content/dam/minecraftnet/games/minecraft/key-art/MCL_FALL26_.Net_1170x500.jpg"]
DEFAULT_DB = {}
for _name, (_id, _exes, _ext, _target, _more) in _GAMES.items():
    _u = "https://cdn.akamai.steamstatic.com/steam/apps/%d/" % _id
    DEFAULT_DB[_name] = dict(_more, exes=_exes.split(","), ext=_ext.split(","), target=_target, art={
        "poster": [_u + "library_600x900.jpg", _u + "header.jpg"],
        "background": [_u + "page_bg_generated_v6b.jpg", _u + "library_hero.jpg", _u + "header.jpg"]} if _id else
        {"poster": _MC, "background": _MC})

VANILLA = re.compile(r"((falloutnv|oblivion|deadmoney|honesthearts|oldworldblues|lonesomeroad|gunrunners|knights|shiveringisles|skyrim|update|dawnguard|hearthfires|dragonborn|fallout4|dlc)[^/]*\.(esm|bsa|ba2)"
                     r"|cc[a-z]{3}(sse|fo4)[^/]*\.(es[mpl]|bsa|ba2))$", re.I)
GENERIC = {".ini", ".cs", ".vb", ".dll", ".json", ".xml", ".zip", ".db", ".xdb"}
STRICT = GENERIC | {".rpf", ".scs", ".vpk", ".bundle", ".w3strings", ".kn5", ".archive",
                    ".esp", ".esm", ".bsa", ".ba2", ".jar", ".reds", ".pak", ".pbo", ".bin", ".crp", ".dcx"}


def load_json(path, default):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save_json(path, data):
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(path + ".tmp", path)



SETTINGS_FILE = os.path.join(APP_DIR, "settings.json")
SETTINGS = dict({"folders": [], "mode": "copy", "backup": True, "auto": True, "interval": 5,
                 "modrinth": True, "accent": "#2563eb", "language": "ru", "overlay": False,
                 "game_options": {}}, **load_json(SETTINGS_FILE, {}))
if "music" in SETTINGS:
    SETTINGS.pop("music", None)
    try:
        save_json(SETTINGS_FILE, SETTINGS)
    except OSError:
        pass
SETTINGS.setdefault("overlay", False)
SETTINGS.setdefault("game_options", {})
if SETTINGS.get("language") not in ("ru", "en"):
    SETTINGS["language"] = "ru"

_TRANSLATION_PAIRS = {
    "Поиск игры...": "Search games...",
    "Нет на устройстве": "Not installed",
    "Найти игры": "Find games",
    "Играть": "Play",
    "Базовые DLL": "Required DLL files",
    "Папки для сканирования": "Folders to scan",
    "Установка и работа": "Installation and behavior",
    "Добавить свою игру": "Add a game",
    "Выбрать .exe файл игры...": "Select game .exe...",
    "Оформление": "Appearance",
    "Обслуживание и о программе": "Maintenance and about",
    "Моя сборка": "My modpack",
    "Установить (0)": "Install (0)",
    "Уже открыт.": "Already running.",
    "Архив ScriptHookV_*.zip не найден за 10 минут.": "ScriptHookV_*.zip archive was not found within 10 minutes.",
    "мод": "mod",
    "мода": "mods",
    "модов": "mods",
    "Ищу…": "Searching…",
    "Каталог": "Library",
    "Нужны новое название и папка внутри игры.": "Enter a new name and a folder inside the game.",
    "Установленные": "Installed",
    "Все игры": "All games",
    "Скачать и установить недостающие DLL": "Download and install missing DLL files",
    "В корень игры": "Game root",
    "Скрипты": "Scripts",
    "Пакеты OpenIV": "OpenIV packages",
    "Скачайте архив с открывшейся страницы в Downloads или на диск D:. ModHub распакует его сам.": "Download the archive from the opened page to Downloads or drive D:. ModHub will extract it automatically.",
    "Копирование (надёжно, для Winlator и флешек)": "Copy files (reliable; recommended for Winlator and removable drives)",
    "Симлинки (без дублирования; иначе копия)": "Symbolic links (no duplicate files; falls back to copying)",
    "Резервная копия перед установкой": "Back up files before installation",
    "Проверять моды через Modrinth": "Check mods with Modrinth",
    "Автосмена фонов": "Rotate backgrounds automatically",
    "Кэш": "Cache",
    "Очищен. Картинки скачаются при следующем запуске.": "Cleared. Images will be downloaded the next time the app starts.",
    "Все моды в одном месте": "All your mods in one place",
    "Библиотека": "Library",
    "Установлена": "Installed",
    " · +%d нов.": " · +%d new",
    "Папка игры: ": "Game folder: ",
    "Не вижу здесь файл игры. Всё равно выбрать?": "The game executable was not found here. Select this folder anyway?",
    "Настройки": "Settings",
    "Запуск": "Launch",
    "Установка": "Installation",
    "OpenIV не найден": "OpenIV not found",
    "Да: выбрать OpenIV.exe\nНет: открыть страницу загрузки": "Yes: select OpenIV.exe\nNo: open the download page",
    "Папка с играми или модами": "Folder containing games or mods",
    "+ Добавить папку": "+ Add folder",
    "Удалить": "Remove",
    "Название": "Name",
    "Папка модов внутри игры": "Mods folder inside the game",
    "Файл игры": "Game executable",
    "Сброс": "Reset",
    "Удалить свои игры и привязанные пути?": "Remove custom games and linked paths?",
    "Очистить кэш картинок": "Clear image cache",
    "Сбросить базу игр": "Reset game database",
    "Открыть GitHub проекта": "Open project on GitHub",
    "Сохранить и назад": "Save and go back",
    "Добавить": "Add",
    "Выбран": "Selected",
    "Конфликт": "Conflict",
    "Выбраны две версии одного мода.": "Two versions of the same mod are selected.",
    "Эти файлы ставятся только вручную.": "These files must be installed manually.",
    "Установить": "Install",
    "Ставлю…": "Installing…",
    "Сборки модов для твоих игр": "Modpacks for your games",
    "Установленные (%d)": "Installed (%d)",
    "Все игры (%d)": "All games (%d)",
    "Игры не найдены. Открой «Все игры».": "No games found. Open “All games”.",
    "Чем запускать: ": "Choose how to launch ",
    "Указать папку с GTA5.exe": "Select the folder containing GTA5.exe",
    "Запустить OpenIV": "Launch OpenIV",
    "Найти OpenIV": "Locate OpenIV",
    "Создать папки mods и scripts": "Create mods and scripts folders",
    "Жду загрузку...": "Waiting for download...",
    "Всё на месте": "Everything is ready",
    "Открыть в OpenIV": "Open in OpenIV",
    "Добавить в каталог": "Add to library",
    "Указать папку вручную": "Choose folder manually",
    "Назад": "Back",
    "Установить (%d)": "Install (%d)",
    "Модов нет": "No mods found",
    "Игра закрыта? Ставим в папку:\n": "Is the game closed? Install to folder:\n",
    "Готово": "Done",
    "Программы": "Applications",
    "Папки": "Folders",
    "Отсутствуют базовые DLL для работы модов\n": "Required DLL files are missing for mods to work\n",
    "Переустановить": "Reinstall",
    "новая": "latest",
    "старая": "older",
    "копий: %d": "copies: %d",
    "Установлено без копии.": "Installed without a backup.",
    "Ошибка": "Error",
    "%d сек": "%d sec",
    "Копия: ": "Backup: ",
    "%s\nКопии: %s": "%s\nBackups: %s",
    "Ошибка поиска": "Scan error",
    "не найден": "not found",
    "Поделиться": "Share",
    "Импорт": "Import",
    "Язык интерфейса": "Interface language",
    "Профили сборок": "Mod profiles",
    "Новый профиль": "New profile",
    "Имя профиля": "Profile name",
    "Удалить профиль": "Delete profile",
    "Создать профиль": "Create profile",
    "Нет сохранённых профилей": "No saved profiles",
    "Настройки игры": "Game settings",
    "Оверлей": "Overlay",
    "Тест": "Test",
    "Параметры запуска": "Launch options",
    "Экспорт настроек": "Export settings",
    "Импорт настроек": "Import settings",
    "Сохранить": "Save",
    "Выберите архив или файл конфигурации": "Select an archive or configuration file",
    "Конфигурация игры": "Game configuration",
    "Настройки экспортированы": "Settings exported",
    "Настройки импортированы": "Settings imported",
    "Не найдено конфигурационных файлов.": "No configuration files found.",
    "Профиль сохранён.": "Profile saved.",
    "Вы действительно хотите удалить профиль?": "Do you really want to delete this profile?",
    "Конфигурации и ZIP": "Configurations and ZIP",
    "Все файлы": "All files",
    "Архив готов": "Archive created",
    "Экспорт сборки": "Export modpack",
    "Импорт сборки": "Import modpack",
    "Подготовка архива...": "Creating archive...",
    "Импортирование сборки...": "Importing modpack...",
    "Сборка сохранена:": "Modpack saved:",
    "Импортировано файлов: %d": "Files imported: %d",
    "Экспортировано файлов: %d": "Files exported: %d",
    "В сборке нет подходящих файлов для этой игры.": "The modpack contains no files supported by this game.",
    "Сборка предназначена для другой игры.": "This modpack was created for a different game.",
    "В архиве нет подходящих модов.": "The archive contains no supported mods.",
    "В архиве нет нужных файлов: ": "The archive does not contain the required files: ",
    "Не удалось создать архив: ": "Could not create archive: ",
    "Не удалось импортировать сборку: ": "Could not import modpack: ",
    "Резервная копия: ": "Backup: ",
    "Выберите ZIP-архив сборки": "Select a modpack ZIP archive",
    "Сохранить сборку как": "Save modpack as",
    "ZIP-архивы": "ZIP archives",
}
TRANSLATIONS = {
    "ru": {key: key for key in _TRANSLATION_PAIRS},
    "en": _TRANSLATION_PAIRS,
}


def tr(text):
    language = SETTINGS.get("language", "ru")
    return TRANSLATIONS.get(language, TRANSLATIONS["ru"]).get(text, text)


ACCENTS = {"#2563eb": "#1d4ed8", "#10b981": "#059669", "#8b5cf6": "#7c3aed", "#f97316": "#ea580c"}


def documents_dir():
    try:
        buf = ctypes.create_unicode_buffer(520)
        if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0 and buf.value:
            return buf.value
    except (AttributeError, OSError):
        pass
    return os.path.join(os.path.expanduser("~"), "Documents")


def expand(path):
    path = path.replace("%DOCS%", documents_dir())
    return os.path.normpath(os.path.expandvars(path))


def sha1_of(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def version_tuple(version):
    return tuple(int(x) for x in re.findall(r"\d+", version or "")[:5])


def name_and_version(filename):
    stem = os.path.splitext(filename)[0]
    m = re.search(r"[-_ +]+(?:mc|v)?(\d+(?:\.\d+)+.*)$|[-_ ]+v(\d+.*)$", stem, re.I)
    if m:
        return stem[:m.start()] or stem, m.group(1) or m.group(2)
    return stem, ""


def read_metadata(path):
    try:
        with zipfile.ZipFile(path) as z:
            names = set(z.namelist())

            def text(n):
                if z.getinfo(n).file_size > 1 << 20:
                    return ""
                return z.read(n).decode("utf-8-sig", "replace")

            for n in ("fabric.mod.json", "quilt.mod.json", "mod.json", "manifest.json"):
                if n in names:
                    d = json.loads(text(n), strict=False)
                    d = d.get("quilt_loader", d)
                    extra = d.get("metadata", {})
                    title = d.get("name") or extra.get("name") or d.get("id")
                    if title:
                        kind = "geode" if n == "mod.json" else "mc"
                        return {"id": str(d.get("id") or title), "name": str(title), "kind": kind,
                                "version": str(d.get("version") or d.get("version_number") or "")}
            for n in ("META-INF/mods.toml", "META-INF/neoforge.mods.toml"):
                if n in names:
                    block = text(n).split("[[mods]]", 1)[-1]
                    def get(key):
                        m = re.search(r'^\s*%s\s*=\s*["\']([^"\']*)' % key, block, re.M)
                        return m.group(1) if m else ""
                    if get("modId"):
                        ver = get("version")
                        return {"id": get("modId"), "name": get("displayName") or get("modId"),
                                "kind": "mc", "version": "" if "$" in ver else ver}
            if "mcmod.info" in names:
                d = json.loads(text("mcmod.info"), strict=False)
                d = (d.get("modList", []) if isinstance(d, dict) else d)[0]
                return {"id": d["modid"], "name": d.get("name", d["modid"]),
                        "kind": "mc", "version": str(d.get("version", ""))}
            if "manifest.sii" in names:
                return {"kind": "ets"}
    except Exception:
        pass
    return {}


def http_json(url):
    headers = {"User-Agent": "UniversalModManager/1.0"}
    if requests:
        r = requests.get(url, headers=headers, timeout=4)
        if r.status_code == 404:
            return None
        r.raise_for_status()
        return r.json()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=4) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def modrinth_lookup(mods, status):
    cache = load_json(CACHE_FILE, {})
    todo, offline = queue.Queue(), threading.Event()
    for m in mods:
        if m["sha1"] not in cache:
            todo.put(m["sha1"])
    total = todo.qsize()

    def worker():
        while not offline.is_set():
            try:
                sha = todo.get_nowait()
            except queue.Empty:
                return
            try:
                v = http_json("https://api.modrinth.com/v2/version_file/%s?algorithm=sha1" % sha)
                info = None
                if v:
                    p = http_json("https://api.modrinth.com/v2/project/" + v["project_id"]) or {}
                    info = {"id": p.get("slug") or v["project_id"], "name": p.get("title") or v["name"],
                            "version": v["version_number"], "description": p.get("description", ""),
                            "compat": ", ".join(v.get("loaders", []) + v.get("game_versions", [])[-4:])}
                cache[sha] = info
            except Exception:
                offline.set()

    if total and SETTINGS["modrinth"]:
        status("Поиск в Modrinth: %d файлов..." % total)
        threads = [threading.Thread(target=worker, daemon=True) for _ in range(6)]
        for t in threads:
            t.start()
        deadline = time.time() + 5
        for t in threads:
            t.join(max(0, deadline - time.time()))
        offline.set()
        try:
            save_json(CACHE_FILE, dict(cache))
        except OSError:
            pass
    for m in mods:
        if cache.get(m["sha1"]):
            m.update(cache[m["sha1"]])


def scan_roots():
    home = os.path.expanduser("~")
    roots = [(os.path.join(home, d), 4) for d in ("Downloads", "Desktop", "Documents")]
    roots += [(documents_dir(), 4), (os.environ.get("APPDATA", ""), 4)]
    for base in ("C:/Program Files (x86)/Steam", "C:/Program Files/Steam", "D:/Steam", "D:/SteamLibrary"):
        libs = [base]
        try:
            with open(os.path.join(base, "steamapps", "libraryfolders.vdf"), encoding="utf-8") as f:
                libs += [p.replace("\\\\", "\\") for p in re.findall(r'"path"\s+"([^"]+)"', f.read())]
        except OSError:
            pass
        roots += [(os.path.join(lib, "steamapps", "common"), 5) for lib in libs]
    roots += [("D:\\", 4), ("C:\\", 4)]
    return [(os.path.normpath(p), d) for p, d in roots if p and os.path.isdir(p)]


def assign(path, ext, meta, db, games):
    folder = os.path.normcase(os.path.dirname(path))
    low = folder.lower()
    hinted = bool(set(low.split(os.sep)) & {"mods", "mod", "download", "downloads"}) or low == "d:\\"
    kind = {"mc": "Minecraft", "geode": "Geometry Dash", "ets": "Euro Truck Simulator 2"}.get(meta.get("kind"))
    if kind == "Euro Truck Simulator 2" and "american truck" in low:
        kind = "American Truck Simulator"
    if ext in (".jar", ".zip", ".geode") and kind in db:
        return kind
    names = [g for g, r in db.items() if ext in r["ext"]]
    for g in names:
        if g in games and db[g]["target"] != ".":
            target = os.path.normcase(target_dir(db[g], games[g]))
            if folder == target or folder.startswith(target + os.sep):
                return g
    if ext in STRICT and not hinted:
        return None
    for g in names:
        if any(a in low for a in [g.lower()] + db[g].get("alias", [])):
            return g
    if ext in GENERIC:
        return None
    if len(names) > 1:
        names = [g for g in names if g in games]
    return names[0] if len(names) == 1 else None


def scan(db, status):
    games, found, mods, seen_dirs, seen_files = {}, [], [], {}, set()
    exts = {e for r in db.values() for e in r["ext"]} | {".zip"}
    exe_games, markers, extra = {}, {".minecraft": "Minecraft", "euro truck simulator 2": "Euro Truck Simulator 2"}, []
    for name, rule in db.items():
        for exe in rule["exes"]:
            exe_games.setdefault(exe.lower(), []).append(name)
        for p in [rule.get("custom")] + rule.get("paths", []):
            if p and os.path.isdir(expand(p)):
                games.setdefault(name, expand(p))
                if p == rule.get("custom"):
                    target = target_dir(rule, expand(p))
                    if os.path.isdir(target) and rule["target"] != ".":
                        extra.append((target, 2))

    deadline, last = time.time() + 20, 0
    for root, depth in [(f, 5) for f in SETTINGS["folders"] if os.path.isdir(f)] + extra + scan_roots():
        stack = [(root, depth)]
        while stack and time.time() < deadline:
            folder, left = stack.pop()
            key = os.path.normcase(folder)
            if seen_dirs.get(key, -1) >= left:
                continue
            seen_dirs[key] = left
            try:
                with os.scandir(folder) as it:
                    entries = list(it)
            except OSError:
                continue
            for e in entries:
                try:
                    low = e.name.lower()
                    if e.is_dir(follow_symlinks=False):
                        if markers.get(low) in db:
                            games.setdefault(markers[low], e.path)
                        if left > 0 and low not in SKIP_DIRS:
                            stack.append((e.path, left - 1))
                        continue
                    for name in exe_games.get(low, []):
                        rule = db[name]
                        if low == "javaw.exe" and ".minecraft" not in e.path.lower():
                            continue
                        base = folder
                        for _ in range(rule.get("up", 0)):
                            base = os.path.dirname(base)
                        if rule.get("check") and not os.path.isdir(os.path.join(base, rule["check"])):
                            continue
                        data = rule.get("data_root")
                        games.setdefault(name, expand(data) if data else base)
                        EXE_PATHS.setdefault(name, e.path)
                        break
                    ext = os.path.splitext(low)[1]
                    if ext in exts and os.path.normcase(e.path) not in seen_files and not VANILLA.match(e.name):
                        seen_files.add(os.path.normcase(e.path))
                        found.append((e.path, e.name, ext, e.stat().st_size))
                except OSError:
                    continue

    unique = {}
    for path, file, ext, size in found:
        meta = read_metadata(path) if ext in (".jar", ".zip", ".geode") else {}
        game = assign(path, ext, meta, db, games)
        if not game:
            continue
        base, ver = name_and_version(file)
        m = {"game": game, "path": path, "file": file, "id": meta.get("id") or base,
             "name": meta.get("name") or base, "version": meta.get("version") or ver,
             "has_meta": "id" in meta, "size": size}
        try:
            m["sha1"] = sha1_of(path)
        except OSError:
            continue
        first = unique.setdefault((game, m["sha1"]), m)
        if first is not m:
            first.setdefault("copies", []).append(path)
    mods = list(unique.values())
    modrinth_lookup([m for m in mods if not m["has_meta"] and m["file"].lower().endswith(".jar")], status)
    return games, mods, time.time() >= deadline


EXE_PATHS = {}
SHV_PAGE = "http://www.dev-c.com/gtav/scripthookv/"
SHVDN_API = "https://api.github.com/repos/scripthookvdotnet/scripthookvdotnet/releases/latest"


def find_file(dirs, names, depth=3):
    found, stack = {}, [(expand(d), depth) for d in dirs]
    deadline = time.time() + 8
    while stack and time.time() < deadline:
        folder, left = stack.pop(0)
        try:
            with os.scandir(folder) as it:
                for e in it:
                    if e.is_dir(follow_symlinks=False):
                        if left and e.name.lower() not in SKIP_DIRS:
                            stack.append((e.path, left - 1))
                    else:
                        found.setdefault(e.name.lower(), e.path)
        except OSError:
            continue
        if names[0].lower() in found:
            break
    return next((found[n.lower()] for n in names if n.lower() in found), None)


def extract(archive, root, wanted):
    # basename only, so archive paths cannot escape the game folder
    count = 0
    with zipfile.ZipFile(archive) as z:
        for member in z.namelist():
            name = member.rsplit("/", 1)[-1]
            if name and wanted(member, name):
                with open(os.path.join(root, name), "wb") as f:
                    f.write(z.read(member))
                count += 1
    if not count:
        raise RuntimeError(tr("В архиве нет нужных файлов: ") + os.path.basename(archive))


def install_dotnet(root):
    release = http_json(SHVDN_API) or {}
    url = next(a["browser_download_url"] for a in release.get("assets", []) if a["name"].lower().endswith(".zip"))
    req = urllib.request.Request(url, headers={"User-Agent": "ModHub"})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = r.read(30 << 20)
    archive = _temp_zip(data)
    try:
        extract(archive, root,
                lambda m, n: n.lower().startswith("scripthookvdotnet") and n.lower().endswith((".asi", ".dll")))
    finally:
        os.remove(archive)


def _temp_zip(data):
    handle, name = tempfile.mkstemp(suffix=".zip")
    with os.fdopen(handle, "wb") as f:
        f.write(data)
    return name


def install_hook(root, need):
    start = time.time()
    wanted = {"bin/" + n.lower() for n in need}
    while time.time() - start < 600:
        for folder in (os.path.join(os.path.expanduser("~"), "Downloads"), "D:\\"):
            try:
                zips = [e.path for e in os.scandir(folder)
                        if e.name.lower().startswith("scripthookv_") and e.name.lower().endswith(".zip")
                        and e.stat().st_mtime > start - 86400]
            except OSError:
                continue
            for archive in sorted(zips, key=os.path.getmtime, reverse=True):
                if zipfile.is_zipfile(archive):
                    return extract(archive, root, lambda m, n: m.lower() in wanted)
        time.sleep(2)
    raise RuntimeError(tr("Архив ScriptHookV_*.zip не найден за 10 минут."))


def gta_target(root, mod):
    sub = "scripts" if os.path.splitext(mod["file"])[1].lower() in (".dll", ".cs", ".vb") else ""
    return os.path.join(root, sub, mod["file"])


def detect_game(exe):
    folder = os.path.dirname(exe)
    root = folder
    while os.path.basename(root).lower() in ("bin", "x64", "win64", "binaries", "bin64"):
        root = os.path.dirname(root)
    name = os.path.splitext(os.path.basename(exe))[0]
    if re.search(r"^(game|start|launcher|play)$|shipping|win64", name, re.I):
        name = os.path.basename(root)
    name = re.sub(r"(?<=[a-z])(?=[A-Z])|[_]+", " ", name).strip()
    appid = 0
    for query in (name, os.path.basename(root)):
        try:
            items = (http_json("https://store.steampowered.com/api/storesearch/?term=%s&l=english&cc=US"
                               % urllib.parse.quote(query)) or {}).get("items", [])
        except Exception:
            break
        if items:
            name, appid = items[0]["name"], items[0]["id"]
            break
    target = "mods"
    paks = [os.path.join(root, d, "Content", "Paks") for d in [""] + os.listdir(root)]
    pak = next((p for p in paks if os.path.isdir(p)), None)
    if os.path.isdir(os.path.join(root, "BepInEx")):
        target = "BepInEx/plugins"
    elif pak:
        target = os.path.relpath(os.path.join(pak, "~mods"), root).replace(os.sep, "/")
    else:
        target = next((d for d in ("Data", "Mods", "mods") if os.path.isdir(os.path.join(root, d))), "mods")
    return {"name": name, "appid": appid, "root": root, "target": target, "exe": exe}


def mod_key(mod_id):
    return re.sub(r"[\W_]+", "", mod_id.lower())


def target_dir(rule, root):
    return os.path.normpath(os.path.join(root, rule["target"]))


def installed_files(rule, root):
    exts = [".asi"] if rule["target"] == "." else rule["ext"] + [".zip"]
    try:
        with os.scandir(target_dir(rule, root)) as it:
            return [e.path for e in it if e.is_file() and os.path.splitext(e.name)[1].lower() in exts
                    and not VANILLA.match(e.name)]
    except OSError:
        return []


def place(src, dst):
    # temp file first: never write through an existing symlink
    tmp = dst + ".new"
    if os.path.lexists(tmp):
        os.remove(tmp)
    linked = False
    if SETTINGS["mode"] == "link":
        try:
            os.symlink(os.path.abspath(src), tmp)
            linked = True
        except (OSError, NotImplementedError):
            pass
    if not linked:
        shutil.copy2(src, tmp)
    os.replace(tmp, dst)


def install(rule, root, selected):
    target = target_dir(rule, root)
    os.makedirs(target, exist_ok=True)

    def dest(m):
        name = m["file"]
        if name.lower().endswith(".zip") and m["game"] == "Minecraft":
            name = name[:-4] + ".jar"
        return os.path.join(target, name)

    plan = [(m["path"], dest(m)) for m in selected]
    keys = {mod_key(m["id"]) for m in selected}
    sources = {os.path.normcase(s) for s, _ in plan}
    partial = rule["target"] == "." or rule.get("partial")
    old = []
    for p in ([] if rule.get("partial") else installed_files(rule, root)):
        key = mod_key(read_metadata(p).get("id") or name_and_version(os.path.basename(p))[0])
        if key in keys and os.path.normcase(p) not in sources:
            old.append(p)
    backup = None
    if SETTINGS["backup"]:
        backup = os.path.join(root, "mods_backup", datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
        if partial:
            os.makedirs(backup)
            for p in set(old + [d for _, d in plan if os.path.isfile(d)]):
                shutil.copy2(p, backup)
        else:
            shutil.copytree(target, backup, ignore_dangling_symlinks=True)
    for p in old:
        if backup:
            os.remove(p)
        else:
            os.replace(p, p + ".disabled")
    for src, dst in plan:
        if os.path.normcase(src) != os.path.normcase(dst):
            place(src, dst)
    return backup


INITIALS = {"Minecraft": "MC", "Geometry Dash": "GD", "GTA V": "GTA", "Euro Truck Simulator 2": "ETS"}
FONT = "Segoe UI"


def F(size, bold=False):
    return (FONT, size, "bold" if bold else "normal")


def art_path(game, kind):
    return os.path.join(APP_DIR, "assets_cache", "%s_%s.jpg" % (re.sub(r"\W+", "_", game), kind))


def download_art(db, done):
    if Image is None:
        return
    for game, rule in db.items():
        for kind, urls in rule.get("art", {}).items():
            path = art_path(game, kind)
            for url in ([] if os.path.exists(path) else urls):
                try:
                    os.makedirs(os.path.dirname(path), exist_ok=True)
                    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(req, timeout=4) as r:
                        data = r.read(8 << 20)
                    with open(path + ".tmp", "wb") as f:
                        f.write(data)
                    with Image.open(path + ".tmp") as im:
                        im.verify()
                    os.replace(path + ".tmp", path)
                    if kind == "poster":
                        done()
                    break
                except Exception:
                    pass


def plural(n):
    if SETTINGS.get("language", "ru") == "en":
        return "mod" if n == 1 else "mods"
    if n % 10 == 1 and n % 100 != 11:
        return "мод"
    return "мода" if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else "модов"


def button(parent, text, command, primary=True):
    text = tr(text)
    normal, over = (BLUE, HOVER) if primary else (LINE, "#343a45")
    b = tk.Button(parent, text=text, command=command, font=F(10, True), bg=normal, fg=FG,
                  activebackground=over, activeforeground=FG, disabledforeground=MUTED,
                  relief="flat", bd=0, padx=16, pady=6, cursor="hand2", highlightthickness=0)
    b.base, b.over = normal, over
    b.bind("<Enter>", lambda e: b.configure(bg=b.over))
    b.bind("<Leave>", lambda e: b.configure(bg=b.base))
    return b


def label(parent, text, size=9, color=FG, bg=None, bold=False):
    return tk.Label(parent, text=tr(text), fg=color, bg=bg or parent["bg"], anchor="w",
                    justify="left", font=F(size, bold))


class Scrollable(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=BG)
        canvas = tk.Canvas(self, bg=BG, highlightthickness=0)
        bar = tk.Scrollbar(self, command=canvas.yview, width=16)
        self.body = tk.Frame(canvas, bg=BG)
        win = canvas.create_window(0, 0, window=self.body, anchor="nw")
        self.body.bind("<Configure>", lambda e: canvas.configure(
            scrollregion=(0, 0, e.width, max(e.height, canvas.winfo_height()))))
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(win, width=e.width))
        canvas.configure(yscrollcommand=bar.set)
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(-1 if e.delta > 0 else 1, "units"))
        bar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)


class Stage(tk.Canvas):
    def __init__(self, app):
        super().__init__(app.body, bg=BG, highlightthickness=0, yscrollincrement=30)
        self.app, self.slide_no, self.keep, self.resize_job = app, 0, [], None
        self.lazy, self.lazy_job, self.search_job = [], None, None
        self.make_search()
        self.scroll = tk.Scrollbar(self, command=self.yview, width=16)
        self.configure(yscrollcommand=self.scrolled)
        self.bind("<Configure>", self.resized)
        self.bind_all("<MouseWheel>", self.wheel)
        self.job = self.after(5000, self.next_slide)

    def destroy(self):
        for job in (self.job, self.resize_job, self.lazy_job, self.search_job):
            if job:
                self.after_cancel(job)
        super().destroy()

    def resized(self, event):
        if self.resize_job:
            self.after_cancel(self.resize_job)
        self.resize_job = self.after(120, self.draw)

    def wheel(self, event):
        if self.scroll.winfo_ismapped():
            self.yview_scroll(-2 if event.delta > 0 else 2, "units")

    def scrolled(self, first, last):
        self.scroll.set(first, last)
        self.coords("bg", 0, self.canvasy(0))

    def background(self):
        if not self.app.bg_game:
            self.app.pick_bg()
        size = (max(self.winfo_width(), 100), max(self.winfo_height(), 100))
        self.current = self.app.picture(self.app.bg_game or "", "background", size)
        return self.current or ""

    def next_slide(self):
        if SETTINGS["auto"]:
            self.app.next_bg()
        self.job = self.after(int(SETTINGS["interval"]) * 1000, self.next_slide)

    def typed(self, *_):
        if self.search_job:
            self.after_cancel(self.search_job)
        self.search_job = self.after(150, lambda: (self.yview_moveto(0), self.draw()))

    def make_search(self):
        hint = tr("Поиск игры...")
        self.query = tk.StringVar(self, hint)
        self.search = tk.Entry(self, textvariable=self.query, width=13, font=F(10), bg=CARD, fg=MUTED,
                               insertbackground=FG, relief="flat", highlightthickness=1,
                               highlightbackground=LINE, highlightcolor=BLUE)

        def focus(active):
            if active and self.query.get() == hint:
                self.query.set("")
                self.search.configure(fg=FG)
            elif not active and not self.query.get():
                self.search.configure(fg=MUTED)
                self.query.set(hint)

        self.search.bind("<FocusIn>", lambda e: focus(True))
        self.search.bind("<FocusOut>", lambda e: focus(False))
        self.query.trace_add("write", self.typed)

    def set_tab(self, tab):
        self.app.tab = tab
        if tab == "gta":
            return self.after(1, self.app.show_library)
        self.yview_moveto(0)
        self.draw()

    def draw(self):
        app, w, h = self.app, self.winfo_width(), self.winfo_height()
        if self.lazy_job:
            self.after_cancel(self.lazy_job)
            self.lazy_job = None
        self.delete("!search")
        for old in self.winfo_children():
            if old not in (self.scroll, self.search):
                old.destroy()
        self.lazy = []
        self.create_image(0, 0, anchor="nw", image=self.background(), tags="bg")
        height = h
        if app.games is None:
            self.delete("search")
            self.create_text(w // 2, h // 2 - 55, text=tr("Все моды в одном месте"), fill=FG, font=F(16, True))
            self.create_text(w // 2, h // 2 - 22, fill=MUTED, font=F(10),
                             text=tr("Ищу…") if app.scanning else tr("Сборки модов для твоих игр"))
            find = button(self, "Найти игры", app.start_scan)
            if app.scanning:
                find.configure(state="disabled")
            self.create_window(w // 2, h // 2 + 25, window=find)
        else:
            self.create_text(24, 28, anchor="w", text=tr("Библиотека"), fill=FG, font=F(16, True))
            if not self.find_withtag("search"):
                self.create_window(0, 0, anchor="e", window=self.search, tags="search")
            self.coords("search", w - 24, 28)
            x = 175
            for tab, text in (("installed", tr("Установленные (%d)") % len(app.games)),
                              ("all", tr("Все игры (%d)") % len(app.db)),
                              ("gta", "GTA V")):
                item = self.create_text(x, 30, anchor="w", text=text, font=F(10, True),
                                        fill=FG if app.tab == tab else MUTED, tags=tab)
                box = self.bbox(item)
                if app.tab == tab:
                    self.create_line(box[0], 44, box[2], 44, fill=BLUE, width=2)
                self.tag_bind(tab, "<Button-1>", lambda e, t=tab: self.set_tab(t))
                x = box[2] + 24
            names = [g for g in app.db if g in app.games]
            if app.tab == "all":
                names += [g for g in app.db if g not in app.games]
            text = self.query.get().strip().lower()
            if text and text not in ("поиск игры...", "search games..."):
                names = [g for g in names if text in g.lower()]
            if not names:
                self.create_text(w // 2, h // 2, text=tr("Игры не найдены. Открой «Все игры»."),
                                 fill=MUTED, font=F(11))
            cols = max(1, (w - 32) // 196)
            left = (w - cols * 196 + 16) // 2
            for i, name in enumerate(names):
                x, y = left + i % cols * 196, 58 + i // cols * 276
                self.poster(i, name, x, y)
                height = max(height, y + 280)
        self.configure(scrollregion=(0, 0, w, height))
        if height > h:
            self.scroll.place(relx=1, rely=0, relheight=1, anchor="ne")
        else:
            self.scroll.place_forget()
        self.coords("bg", 0, self.canvasy(0))
        self.load_next()

    def load_next(self):
        self.lazy_job = None
        if not self.lazy:
            return
        name, kind, item, text = self.lazy.pop(0)
        image = self.app.picture(name, kind, (180, 260))
        if image:
            self.itemconfig(item, image=image)
            self.delete(text)
        self.lazy_job = self.after(300, self.load_next)

    def poster(self, i, name, x, y):
        app, tag, root = self.app, "game%d" % i, self.app.games.get(name)
        kind = "poster" if root else "dim"
        self.create_rectangle(x, y, x + 180, y + 260, fill=CARD, width=0, tags=tag)
        initials = "".join(word[0] for word in name.split())[:3].upper()
        text = self.create_text(x + 90, y + 105, text=initials, fill=FG if root else MUTED,
                                font=F(32, True), tags=tag)
        image = app.images.get((art_path(name, "poster"), kind))
        item = self.create_image(x, y, anchor="nw", image=image or "", tags=tag)
        if image:
            self.delete(text)
        elif Image and os.path.exists(art_path(name, "poster")):
            self.lazy.append((name, kind, item, text))
        status = tr("Нет на устройстве")
        if root:
            self.create_rectangle(x + 8, y + 8, x + 96, y + 28, fill=BG, width=0, tags=tag)
            self.create_text(x + 52, y + 18, text=tr("Установлена"), fill=FG, font=F(9), tags=tag)
            installed = installed_files(app.db[name], root)
            have = {os.path.basename(p).lower() for p in installed}
            new = sum(1 for m in app.mods if m["game"] == name and m["file"].lower() not in have)
            status = "%d %s" % (len(installed), plural(len(installed)))
            if new:
                status += tr(" · +%d нов.") % new
        self.create_text(x + 10, y + 228, anchor="sw", width=162, text=name,
                         fill=FG if root else MUTED, font=F(13, True), tags=tag)
        self.create_text(x + 10, y + 248, anchor="sw", text=status, fill=MUTED, font=F(9), tags=tag)
        frame = self.create_rectangle(x, y, x + 180, y + 260, outline=LINE, tags=tag)
        self.tag_bind(tag, "<Enter>", lambda e: (self.itemconfig(frame, outline=BLUE, width=2),
                                                 self.configure(cursor="hand2")))
        self.tag_bind(tag, "<Leave>", lambda e: (self.itemconfig(frame, outline=LINE, width=1),
                                                 self.configure(cursor="")))
        self.tag_bind(tag, "<Button-1>", lambda e: app.show_mods(name))


class App(tk.Tk):
    def __init__(self):
        global FONT
        super().__init__()
        families = set(tkfont.families(self))
        FONT = next((f for f in ("Segoe UI", "Arial", "Tahoma") if f in families), "TkDefaultFont")
        self.title("ModHub")
        self.protocol("WM_DELETE_WINDOW", self.close_app)
        self.geometry("920x620")
        self.minsize(660, 460)
        self.configure(bg=BG)
        saved = load_json(DB_FILE, None)
        self.db = saved
        if not saved or len(saved) < 40:
            self.db = json.loads(json.dumps(DEFAULT_DB))
            for name, rule in (saved or {}).items():
                if name not in self.db:
                    self.db[name] = rule
                elif rule.get("custom"):
                    self.db[name]["custom"] = rule["custom"]
            try:
                if saved:
                    shutil.copy2(DB_FILE, DB_FILE + ".bak")
                save_json(DB_FILE, self.db)
            except OSError:
                pass
        self.tab, self.pending, self.bg_cache, self.bg_game = "installed", False, {}, None
        self.apply_accent()
        self.view, self.dll_busy = None, False
        self.current_game = None
        self.game_process = None
        self.overlay_window = None
        self.overlay_label = None
        self.overlay_after = None
        self.overlay_test_until = None
        self.cpu_sample = None
        self.modpack_ui_state = {}
        self.settings_draft = None
        self.settings_draft_getter = None
        if "GTA V" in self.db:
            self.db["GTA V"]["ext"] = DEFAULT_DB["GTA V"]["ext"]
        self.games, self.mods, self.scanning = None, [], False
        self.events, self.images, self.stage, self.tick = queue.Queue(), {}, None, 0

        header = tk.Frame(self, bg=CARD, height=52)
        header.pack(fill="x")
        header.pack_propagate(False)
        label(header, "ModHub", 16, bold=True).pack(side="left", padx=18)
        button(header, "⚙", self.show_settings, False).pack(side="right", padx=(0, 14))
        self.lang_button = button(header, "RU | EN", self.toggle_language, False)
        self.lang_button.pack(side="right", padx=6)
        button(header, "↻", self.next_bg, False).pack(side="right", padx=6)
        self.find = button(header, "Найти игры", self.start_scan)
        self.line = tk.Canvas(self, height=2, bg=LINE, highlightthickness=0)
        self.line.pack(fill="x")
        self.body = tk.Frame(self, bg=BG)
        self.body.pack(fill="both", expand=True)
        self.show_library()
        self.fetch_art()
        self.poll()

    def picture(self, game, kind, size):
        wide = kind in ("background", "banner")
        path = art_path(game, "background" if wide else "poster")
        if Image is None or not os.path.exists(path):
            return None
        cache = self.bg_cache if wide else self.images
        key = (path, size) if wide else (path, kind)
        if key not in cache:
            if wide and len(cache) >= 8:
                cache.pop(next(iter(cache)))
            try:
                with Image.open(path) as im:
                    picture = ImageOps.fit(im.convert("RGB"), size)
                low = 160 if kind == "dim" else 0
                mask = Image.new("L", (1, 100))
                mask.putdata([135 + i if wide else max(low, (i - 50) * 5) for i in range(100)])
                dark = Image.new("RGB", size, BG)
                cache[key] = ImageTk.PhotoImage(Image.composite(dark, picture, mask.resize(size)))
            except Exception:
                return None
        return cache[key]

    def fetch_art(self):
        threading.Thread(target=download_art, daemon=True,
                         args=(dict(self.db), lambda: self.events.put(self.refresh))).start()

    def pick_bg(self):
        ready = [g for g in self.db if os.path.exists(art_path(g, "background")) and g != self.bg_game]
        if ready:
            self.bg_game = random.choice(ready)

    def next_bg(self):
        self.pick_bg()
        if self.stage and self.stage.winfo_exists():
            self.stage.itemconfig("bg", image=self.stage.background())

    def apply_accent(self):
        global BLUE, HOVER
        BLUE = SETTINGS["accent"] if SETTINGS["accent"] in ACCENTS else "#2563eb"
        HOVER = ACCENTS[BLUE]

    # worker threads talk to Tk only through this queue
    def poll(self):
        while not self.events.empty():
            self.events.get()()
        self.after(150, self.poll)

    def refresh(self):
        def redraw():
            self.pending = False
            if self.stage and self.stage.winfo_exists():
                self.stage.draw()
        if not self.pending:
            self.pending = True
            self.after(1500, redraw)

    def clear(self):
        self.view = None
        for w in self.body.winfo_children():
            w.destroy()

    def show_library(self):
        self.current_game = None
        self.clear()
        self.view = "library"
        if self.tab == "gta" and self.games is not None:
            self.find.pack(side="right", padx=14)
            return self.show_gta()
        self.stage = Stage(self)
        self.stage.pack(fill="both", expand=True)
        if self.games is not None:
            self.find.pack(side="right", padx=14)

    def animate(self):
        self.line.delete("all")
        if self.scanning:
            width = self.line.winfo_width()
            self.tick = (self.tick + 18) % (width + 160)
            self.line.create_rectangle(self.tick - 160, 0, self.tick, 2, fill=BLUE, width=0)
            self.after(40, self.animate)

    def start_scan(self):
        if self.scanning:
            return
        self.scanning = True
        self.find.configure(state="disabled", text=tr("Ищу…"))
        self.show_library()
        self.animate()

        def work():
            try:
                result = scan(dict(self.db), lambda text: None)
                self.events.put(lambda: self.scan_done(result[0], result[1]))
            except Exception as error:
                msg = str(error)
                self.events.put(lambda: (messagebox.showerror(tr("Ошибка поиска"), msg),
                                         self.scan_done(self.games, self.mods)))

        threading.Thread(target=work, daemon=True).start()

    def scan_done(self, games, mods):
        self.scanning, self.games, self.mods = False, games, mods
        self.find.configure(state="normal", text=tr("Найти игры"))
        self.show_library()

    def bind_folder(self, game):
        folder = filedialog.askdirectory(title=tr("Папка игры: ") + game)
        if not folder:
            return
        rule = self.db[game]
        known = any(os.path.isfile(os.path.join(folder, sub, exe)) for exe in rule["exes"]
                    for sub in ("", "bin", "bin/x64", "Bin64"))
        if not known and not rule.get("data_root") and not messagebox.askyesno(
                game, "Не вижу здесь файл игры. Всё равно выбрать?"):
            return
        rule["custom"] = os.path.normpath(folder)
        try:
            save_json(DB_FILE, self.db)
        except OSError as error:
            messagebox.showwarning(game, str(error))
        self.tab = "gta" if game == "GTA V" else "installed"
        self.start_scan()

    def save_settings(self):
        try:
            save_json(SETTINGS_FILE, SETTINGS)
        except OSError as error:
            messagebox.showwarning(tr("Настройки"), str(error))

    def close_app(self):
        self.close_overlay()
        self.destroy()

    def toggle_language(self):
        language = "en" if SETTINGS.get("language", "ru") == "ru" else "ru"
        if self.view == "settings" and self.settings_draft_getter:
            self.settings_draft = self.settings_draft_getter()
            self.settings_draft["language"] = language
        SETTINGS["language"] = language
        self.save_settings()
        if self.view == "settings":
            self.show_settings()
        elif self.view == "mods" and self.current_game:
            self.show_mods(self.current_game)
        else:
            self.show_library()

    def add_game(self, info, name, target):
        t = os.path.normpath(target.replace("\\", "/"))
        if not name or name in self.db or t == "." or os.path.isabs(t) or ":" in t or t.startswith(".."):
            return messagebox.showwarning(tr("Каталог"), tr("Нужны новое название и папка внутри игры."))
        rule = {"exes": [os.path.basename(info["exe"])], "ext": [".zip", ".dll", ".pak"], "target": t,
                "partial": True, "custom": info["root"], "appid": info.get("appid", 0)}
        if info["appid"]:
            u = "https://cdn.akamai.steamstatic.com/steam/apps/%d/" % info["appid"]
            rule["art"] = {"poster": [u + "library_600x900.jpg", u + "header.jpg"],
                           "background": [u + "page_bg_generated_v6b.jpg", u + "header.jpg"]}
        db = dict(self.db)
        db[name] = rule
        try:
            save_json(DB_FILE, db)
        except OSError as error:
            return messagebox.showerror(tr("Каталог"), str(error))
        self.db = db
        self.games = dict(self.games or {}, **{name: info["root"]})
        SETTINGS.setdefault("exe", {})[name] = info["exe"]
        self.save_settings()
        self.fetch_art()
        self.tab = "installed"
        self.show_library()

    def play_button(self, parent, game):
        b = button(parent, "Играть", lambda: self.play(game))
        b.base, b.over = "#16a34a", "#15803d"
        b.configure(bg=b.base, activebackground=b.over)
        return b

    def play(self, game):
        root = self.games[game]
        exe = SETTINGS.get("exe", {}).get(game)
        if not exe or not os.path.isfile(exe):
            if game == "Minecraft":
                exe = find_file(
                                [root, "%APPDATA%/PrismLauncher", "%LOCALAPPDATA%/Programs",
                                 "%ProgramFiles(x86)%/Minecraft Launcher",
                                 os.path.expanduser("~/Desktop"), os.path.expanduser("~/Downloads"), "D:/"],
                                ["MinecraftLauncher.exe", "TLauncher.exe", "PrismLauncher.exe", "MultiMC.exe"], 2)
            elif game == "GTA V":
                exe = find_file([root], ["PlayGTAV.exe", "GTA5.exe"], 0)
            else:
                exe = EXE_PATHS.get(game) or find_file([root], self.db[game]["exes"])
        if not exe:
            exe = filedialog.askopenfilename(title=tr("Чем запускать: ") + game, filetypes=[(tr("Программы"), "*.exe")])
            if not exe:
                return
            SETTINGS.setdefault("exe", {})[game] = exe
            self.save_settings()
        options = SETTINGS.setdefault("game_options", {}).setdefault(game, {})
        launch_args = options.get("launch_args", "").strip()
        try:
            arguments = shlex.split(launch_args) if launch_args else []
            self.game_process = subprocess.Popen([exe] + arguments, cwd=os.path.dirname(exe))
        except (OSError, ValueError) as error:
            return messagebox.showerror(tr("Запуск"), str(error))
        if SETTINGS.get("overlay", False):
            self.show_overlay(test=False)
        self.iconify()

    def game_settings_button(self, parent, game):
        return button(parent, "Настройки игры", lambda: self.show_game_settings(game), False)

    def show_game_settings(self, game):
        options = SETTINGS.setdefault("game_options", {}).setdefault(game, {})
        window = tk.Toplevel(self)
        window.title(tr("Настройки игры") + " — " + game)
        window.configure(bg=BG)
        window.resizable(False, False)
        window.transient(self)
        window.geometry("440x205")
        window.grab_set()

        panel = tk.Frame(window, bg=CARD, padx=14, pady=10, highlightthickness=1,
                         highlightbackground=LINE)
        panel.pack(fill="both", expand=True, padx=10, pady=10)
        overlay_var = tk.BooleanVar(window, bool(SETTINGS.get("overlay", False)))
        overlay_row = tk.Frame(panel, bg=CARD)
        overlay_row.pack(fill="x", pady=(0, 7))
        check = tk.Checkbutton(overlay_row, text=tr("Оверлей"), variable=overlay_var,
                               bg=CARD, fg=FG, selectcolor=BG, activebackground=CARD,
                               activeforeground=FG, font=F(10), anchor="w", highlightthickness=0,
                               command=lambda: self.set_overlay_enabled(overlay_var.get()))
        check.pack(side="left")
        test_button = button(overlay_row, "Тест", lambda: self.show_overlay(test=True), False)
        test_button.configure(font=F(8, True), padx=8, pady=2)
        test_button.pack(side="left", padx=(8, 0))
        label(panel, "Параметры запуска", 9, MUTED).pack(fill="x")
        args_var = tk.StringVar(window, options.get("launch_args", ""))
        args_entry = tk.Entry(panel, textvariable=args_var, font=F(10), bg=BG, fg=FG,
                              insertbackground=FG, relief="flat", highlightthickness=1,
                              highlightbackground=LINE, highlightcolor=BLUE)
        args_entry.pack(fill="x", ipady=4, pady=(3, 9))

        def save_and_close():
            options["launch_args"] = args_var.get().strip()
            SETTINGS.setdefault("game_options", {})[game] = options
            SETTINGS["overlay"] = bool(overlay_var.get())
            self.save_settings()
            window.destroy()

        button(panel, "Сохранить", save_and_close).pack(anchor="e", pady=(9, 0))
        window.protocol("WM_DELETE_WINDOW", save_and_close)

    def set_overlay_enabled(self, enabled):
        SETTINGS["overlay"] = bool(enabled)
        self.save_settings()

    def _system_metrics(self):
        cpu = "N/A"
        ram = "N/A"
        try:
            kernel32 = ctypes.windll.kernel32
            class FILETIME(ctypes.Structure):
                _fields_ = [("low", ctypes.c_uint32), ("high", ctypes.c_uint32)]
            get_system_times = kernel32.GetSystemTimes
            get_system_times.argtypes = (ctypes.POINTER(FILETIME), ctypes.POINTER(FILETIME), ctypes.POINTER(FILETIME))
            get_system_times.restype = ctypes.c_int
            idle, kernel, user = FILETIME(), FILETIME(), FILETIME()
            if get_system_times(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
                def value(item):
                    return (item.high << 32) | item.low
                current = (value(idle), value(kernel), value(user))
                if self.cpu_sample is not None:
                    old = self.cpu_sample
                    idle_delta = current[0] - old[0]
                    total_delta = (current[1] - old[1]) + (current[2] - old[2])
                    if total_delta > 0:
                        cpu = "%.0f%%" % max(0, min(100, 100 * (total_delta - idle_delta) / total_delta))
                self.cpu_sample = current
        except (AttributeError, OSError, TypeError):
            pass
        try:
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_uint32), ("dwMemoryLoad", ctypes.c_uint32),
                            ("ullTotalPhys", ctypes.c_uint64), ("ullAvailPhys", ctypes.c_uint64),
                            ("ullTotalPageFile", ctypes.c_uint64), ("ullAvailPageFile", ctypes.c_uint64),
                            ("ullTotalVirtual", ctypes.c_uint64), ("ullAvailVirtual", ctypes.c_uint64),
                            ("ullAvailExtendedVirtual", ctypes.c_uint64)]
            memory = MEMORYSTATUSEX()
            memory.dwLength = ctypes.sizeof(memory)
            get_memory_status = ctypes.windll.kernel32.GlobalMemoryStatusEx
            get_memory_status.argtypes = (ctypes.POINTER(MEMORYSTATUSEX),)
            get_memory_status.restype = ctypes.c_int
            if get_memory_status(ctypes.byref(memory)):
                used = memory.ullTotalPhys - memory.ullAvailPhys
                ram = "%.1fG" % (used / (1024 ** 3))
        except (AttributeError, OSError, TypeError):
            pass
        return cpu, ram

    def show_overlay(self, test=False):
        self.close_overlay()
        self.cpu_sample = None
        window = tk.Toplevel(self)
        self.overlay_window = window
        window.overrideredirect(True)
        window.attributes("-topmost", True)
        try:
            window.attributes("-alpha", 0.86)
        except tk.TclError:
            pass
        window.configure(bg="#080a0d")
        panel = tk.Frame(window, bg="#080a0d", padx=9, pady=5, highlightthickness=0)
        panel.pack(fill="both", expand=True)
        self.overlay_label = tk.Label(panel, text="FPS N/A | CPU N/A | RAM N/A",
                                      bg="#080a0d", fg=FG, justify="left", anchor="w",
                                      font=F(9, True), padx=1, pady=1)
        self.overlay_label.pack(fill="both", expand=True)
        for widget in (window, panel, self.overlay_label):
            widget.bind("<Double-Button-1>", lambda event: self.close_overlay())
        window.update_idletasks()
        x = max(0, window.winfo_screenwidth() - window.winfo_reqwidth() - 16)
        window.geometry("+%d+16" % x)
        self.overlay_test_until = time.time() + 10 if test else None
        self._update_overlay()

    def _update_overlay(self):
        if not self.overlay_window or not self.overlay_window.winfo_exists():
            return
        process = getattr(self, "game_process", None)
        if self.overlay_test_until is None and process is not None:
            try:
                if process.poll() is not None:
                    self.close_overlay()
                    return
            except OSError:
                pass
        if self.overlay_test_until is not None and time.time() >= self.overlay_test_until:
            self.close_overlay()
            return
        cpu, ram = self._system_metrics()
        self.overlay_label.configure(text="FPS N/A | CPU %s | RAM %s" % (cpu, ram))
        self.overlay_after = self.after(1000, self._update_overlay)

    def close_overlay(self):
        if self.overlay_after:
            try:
                self.after_cancel(self.overlay_after)
            except tk.TclError:
                pass
            self.overlay_after = None
        window = self.overlay_window
        self.overlay_window = None
        self.overlay_label = None
        self.overlay_test_until = None
        if window is not None:
            try:
                if window.winfo_exists():
                    window.destroy()
            except tk.TclError:
                pass

    def show_gta(self):
        self.current_game = None
        self.clear()
        self.view, self.bg_game = "gta", "GTA V"
        tabs = tk.Frame(self.body, bg=BG)
        tabs.pack(fill="x", padx=16, pady=8)
        for tab, text in (("installed", "Установленные"), ("all", "Все игры"), ("gta", "GTA V")):
            def go(t=tab):
                self.tab = t
                self.show_library()
            button(tabs, text, go, tab == "gta").pack(side="left", padx=(0, 6))
        root = self.games.get("GTA V")
        if not root or not os.path.isfile(os.path.join(root, "GTA5.exe")):
            button(self.body, "Указать папку с GTA5.exe",
                   lambda: self.bind_folder("GTA V")).pack(expand=True)
            return
        self.play_button(tabs, "GTA V").pack(side="right")
        self.game_settings_button(tabs, "GTA V").pack(side="right", padx=(0, 8))
        area = Scrollable(self.body)
        area.pack(fill="both", expand=True, padx=16)

        def block(title):
            f = tk.Frame(area.body, bg=CARD, padx=14, pady=10, highlightthickness=1,
                         highlightbackground=LINE)
            f.pack(fill="x", pady=4, padx=(0, 6))
            label(f, title, 11, bold=True).pack(fill="x", pady=(0, 6))
            return f

        f = block("OpenIV")
        openiv = SETTINGS.get("openiv", "")
        openiv = openiv if os.path.isfile(openiv) else ""
        if openiv:
            button(f, "Запустить OpenIV", lambda: self.run_openiv(openiv)).pack(side="left")
        else:
            button(f, "Найти OpenIV", self.find_openiv).pack(side="left")
        missing_dirs = [d for d in ("mods", "scripts") if not os.path.isdir(os.path.join(root, d))]
        if openiv and missing_dirs:
            def make():
                try:
                    for d in missing_dirs:
                        os.makedirs(os.path.join(root, d), exist_ok=True)
                except OSError as error:
                    messagebox.showerror(tr("Папки"), str(error))
                self.show_gta()
            button(f, "Создать папки mods и scripts", make, False).pack(side="left", padx=8)

        f = block("Базовые DLL")
        missing = [n for n in ("ScriptHookV.dll", "dinput8.dll", "ScriptHookVDotNet.asi")
                   if not os.path.isfile(os.path.join(root, n))]
        if missing:
            label(f, tr("Отсутствуют базовые DLL для работы модов\n") + ", ".join(missing), 10).pack(fill="x")
            fix = button(f, "Скачать и установить недостающие DLL", lambda: self.fix_dlls(root, missing))
            fix.pack(anchor="w", pady=4)
            if self.dll_busy:
                fix.configure(state="disabled", text=tr("Жду загрузку..."))
        else:
            label(f, "Всё на месте", 10, MUTED).pack(fill="x")

        mods = [m for m in self.mods if m["game"] == "GTA V" and m["file"].lower() != "desktop.ini"]
        for title, exts in (("В корень игры", (".asi", ".ini")), ("Скрипты", (".dll", ".cs", ".vb")),
                            ("Пакеты OpenIV", (".oiv", ".rpf"))):
            rows = [m for m in mods if os.path.splitext(m["file"])[1].lower() in exts]
            if not rows:
                continue
            f = block(title)
            for m in rows[:60]:
                row = tk.Frame(f, bg=CARD)
                row.pack(fill="x", pady=2)
                if exts[0] == ".oiv":
                    b = button(row, "Открыть в OpenIV", lambda p=m["path"]: self.run_openiv(openiv, p), False)
                    if not openiv:
                        b.configure(state="disabled")
                else:
                    done = os.path.isfile(gta_target(root, m))
                    b = button(row, "Переустановить" if done else "Установить",
                               lambda mod=m: self.install_gta(root, mod), not done)
                b.pack(side="right")
                label(row, m["file"][:45], 10).pack(fill="x")

    def run_openiv(self, openiv, file=None):
        try:
            subprocess.Popen([openiv] + ([file] if file else []), cwd=os.path.dirname(openiv))
        except OSError as error:
            messagebox.showerror("OpenIV", str(error))

    def install_gta(self, root, mod):
        dst = gta_target(root, mod)
        try:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if os.path.normcase(dst) != os.path.normcase(mod["path"]):
                if os.path.isfile(dst) and SETTINGS["backup"]:
                    backup = os.path.join(root, "mods_backup", datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
                    os.makedirs(backup)
                    shutil.copy2(dst, backup)
                place(mod["path"], dst)
        except OSError as error:
            messagebox.showerror(tr("Установка"), str(error))
        self.show_gta()

    def find_openiv(self):
        def done(found):
            if not found:
                answer = messagebox.askyesnocancel(
                    tr("OpenIV не найден"), tr("Да: выбрать OpenIV.exe\nНет: открыть страницу загрузки"))
                if answer:
                    found = filedialog.askopenfilename(filetypes=[("OpenIV", "*.exe")])
                elif answer is False:
                    webbrowser.open("https://openiv.com/")
            if found:
                SETTINGS["openiv"] = found
                self.save_settings()
                if self.view == "gta":
                    self.show_gta()

        def work():
            found = find_file(["%LOCALAPPDATA%/New Technology Studio/Apps/OpenIV", "%ProgramFiles%",
                               "%ProgramFiles(x86)%", "D:/"], ["OpenIV.exe"])
            self.events.put(lambda: done(found))

        threading.Thread(target=work, daemon=True).start()

    def fix_dlls(self, root, missing):
        self.dll_busy = True
        hook = [n for n in missing if n != "ScriptHookVDotNet.asi"]
        if hook:
            webbrowser.open(SHV_PAGE)
            messagebox.showinfo("ScriptHookV", tr("Скачайте архив с открывшейся страницы в Downloads или на диск D:. ModHub распакует его сам."))
        self.show_gta()

        def work():
            errors = []
            jobs = [lambda: install_dotnet(root)] if "ScriptHookVDotNet.asi" in missing else []
            if hook:
                jobs.append(lambda: install_hook(root, hook))
            for job in jobs:
                try:
                    job()
                except Exception as error:
                    errors.append(str(error))
            self.events.put(lambda: finish(errors))

        def finish(errors):
            self.dll_busy = False
            if errors:
                messagebox.showerror("DLL", "\n".join(errors))
            if self.view == "gta":
                self.show_gta()

        threading.Thread(target=work, daemon=True).start()

    def show_settings(self):
        self.current_game = None
        self.clear()
        self.view = "settings"
        area = Scrollable(self.body)
        area.pack(fill="both", expand=True, padx=16, pady=8)
        draft = self.settings_draft or SETTINGS
        folders = list(draft["folders"])
        mode, accent = tk.StringVar(self, draft["mode"]), tk.StringVar(self, draft["accent"])
        interval = tk.IntVar(self, draft["interval"])
        language = tk.StringVar(self, draft.get("language", "ru"))
        flags = {k: tk.BooleanVar(self, draft.get(k, False)) for k in ("backup", "auto", "modrinth", "overlay")}

        self.settings_draft_getter = lambda: dict(
            folders=list(folders), mode=mode.get(), accent=accent.get(), interval=interval.get(),
            language=language.get(), **{key: value.get() for key, value in flags.items()})
        dark = dict(bg=CARD, fg=FG, selectcolor=BG, activebackground=CARD, activeforeground=FG,
                    highlightthickness=0, font=F(10), anchor="w")

        def block(title):
            f = tk.Frame(area.body, bg=CARD, padx=14, pady=10, highlightthickness=1,
                         highlightbackground=LINE)
            f.pack(fill="x", pady=4, padx=(0, 6))
            label(f, title, 11, bold=True).pack(fill="x", pady=(0, 6))
            return f

        def entry(parent, text):
            label(parent, text, 9, MUTED).pack(fill="x")
            e = tk.Entry(parent, font=F(10), bg=BG, fg=FG, insertbackground=FG, relief="flat")
            e.pack(fill="x", ipady=4, pady=(0, 4))
            return e

        f = block("Язык интерфейса")
        tk.Radiobutton(f, text="Русский", variable=language, value="ru", **dark).pack(side="left", padx=(0, 16))
        tk.Radiobutton(f, text="English", variable=language, value="en", **dark).pack(side="left")

        f = block("Папки для сканирования")
        box = tk.Listbox(f, height=4, bg=BG, fg=FG, font=F(10), relief="flat", highlightthickness=0,
                         selectbackground=BLUE)
        box.pack(fill="x")
        for p in folders:
            box.insert("end", p)

        def add_folder():
            p = filedialog.askdirectory(title=tr("Папка с играми или модами"))
            if p and os.path.normpath(p) not in folders:
                folders.append(os.path.normpath(p))
                box.insert("end", folders[-1])

        def remove_folder():
            for i in reversed(box.curselection()):
                box.delete(i)
                del folders[i]

        button(f, "+ Добавить папку", add_folder).pack(side="left", pady=6)
        button(f, "Удалить", remove_folder, False).pack(side="left", padx=8)

        f = block("Установка и работа")
        for value, text in (("copy", "Копирование (надёжно, для Winlator и флешек)"),
                            ("link", "Симлинки (без дублирования; иначе копия)")):
            tk.Radiobutton(f, text=tr(text), variable=mode, value=value, **dark).pack(fill="x")
        for key, text in (("backup", "Резервная копия перед установкой"),
                          ("modrinth", "Проверять моды через Modrinth"), ("auto", "Автосмена фонов")):
            tk.Checkbutton(f, text=tr(text), variable=flags[key], **dark).pack(fill="x")
        overlay_row = tk.Frame(f, bg=CARD)
        overlay_row.pack(fill="x")
        tk.Checkbutton(overlay_row, text=tr("Оверлей"), variable=flags["overlay"], **dark).pack(side="left")
        test_button = button(overlay_row, "Тест", lambda: self.show_overlay(test=True), False)
        test_button.configure(font=F(8, True), padx=8, pady=2)
        test_button.pack(side="left", padx=(8, 0))
        for seconds in (5, 15, 30):
            tk.Radiobutton(f, text=tr("%d сек") % seconds, variable=interval, value=seconds,
                           **dark).pack(side="left", padx=(0, 12))

        f = block("Добавить свою игру")
        form = tk.Frame(f, bg=CARD)

        def show_found(info):
            if not form.winfo_exists():
                return
            pick.configure(state="normal")
            for w in form.winfo_children():
                w.destroy()
            label(form, "Steam AppID: %s\n%s" % (info["appid"] or tr("не найден"), info["root"]), 9, MUTED).pack(fill="x")
            name, target = entry(form, "Название"), entry(form, "Папка модов внутри игры")
            name.insert(0, info["name"])
            target.insert(0, info["target"])
            button(form, "Добавить в каталог",
                   lambda: self.add_game(info, name.get().strip(), target.get().strip())).pack(anchor="w")

        def choose():
            exe = filedialog.askopenfilename(title=tr("Файл игры"), filetypes=[(tr("Программы"), "*.exe")])
            if not exe:
                return
            pick.configure(state="disabled")

            def work():
                try:
                    info = detect_game(os.path.normpath(exe))
                    self.events.put(lambda: show_found(info))
                except Exception as error:
                    msg = str(error)
                    self.events.put(lambda: messagebox.showerror(tr("Каталог"), msg))

            threading.Thread(target=work, daemon=True).start()

        pick = button(f, "Выбрать .exe файл игры...", choose)
        pick.pack(anchor="w")
        form.pack(fill="x", pady=4)

        f = block("Оформление")
        squares = []

        def paint(color):
            accent.set(color)
            for c, b in squares:
                b.configure(text="✓" if c == color else " ")

        for color in ACCENTS:
            b = tk.Button(f, width=3, bg=color, activebackground=color, fg=FG, relief="flat",
                          command=lambda c=color: paint(c))
            b.pack(side="left", padx=(0, 8))
            squares.append((color, b))
        paint(accent.get())

        f = block("Обслуживание и о программе")

        def clear_cache():
            shutil.rmtree(os.path.join(APP_DIR, "assets_cache"), ignore_errors=True)
            self.images.clear()
            self.bg_cache.clear()
            messagebox.showinfo(tr("Кэш"), tr("Очищен. Картинки скачаются при следующем запуске."))

        def reset_db():
            if not messagebox.askyesno(tr("Сброс"), tr("Удалить свои игры и привязанные пути?")):
                return
            try:
                if os.path.exists(DB_FILE):
                    shutil.copy2(DB_FILE, DB_FILE + ".bak")
                save_json(DB_FILE, DEFAULT_DB)
            except OSError as error:
                return messagebox.showerror(tr("Сброс"), str(error))
            self.db, self.games, self.mods = json.loads(json.dumps(DEFAULT_DB)), None, []
            self.find.pack_forget()
            self.show_library()

        button(f, "Очистить кэш картинок", clear_cache, False).pack(anchor="w", pady=2)
        button(f, "Сбросить базу игр", reset_db, False).pack(anchor="w", pady=2)
        label(f, "ModHub v" + VERSION, 9, MUTED).pack(fill="x", pady=4)
        button(f, "Открыть GitHub проекта", lambda: webbrowser.open(GITHUB_URL), False).pack(anchor="w")

        def save():
            SETTINGS.update({k: v.get() for k, v in flags.items()}, folders=folders, mode=mode.get(),
                            interval=interval.get(), accent=accent.get(), language=language.get())
            try:
                save_json(SETTINGS_FILE, SETTINGS)
            except OSError as error:
                messagebox.showerror(tr("Настройки"), str(error))
            self.settings_draft = None
            self.settings_draft_getter = None
            self.apply_accent()
            self.find.base, self.find.over = BLUE, HOVER
            self.find.configure(bg=BLUE, activebackground=HOVER)
            self.show_library()

        button(area.body, "Сохранить и назад", save).pack(anchor="w", pady=10)

    def show_mods(self, game):
        if game == "GTA V" and game in self.games:
            self.tab = "gta"
            return self.show_library()
        self.current_game = game
        self.clear()
        self.view = "mods"
        self.bg_game = game
        banner = self.picture(game, "banner", (max(self.body.winfo_width(), 660), 100))
        if banner:
            top_art = tk.Label(self.body, image=banner, bd=0, bg=BG)
            top_art.image = banner
            top_art.pack(fill="x")
        if game not in self.games:
            label(self.body, game, 16, bold=True).pack(pady=(30, 16))
            button(self.body, "Указать папку вручную", lambda: self.bind_folder(game)).pack()
            button(self.body, "Назад", self.show_library, False).pack(pady=10)
            return
        root, rule = self.games[game], self.db[game]
        top = tk.Frame(self.body, bg=BG)
        top.pack(fill="x", padx=16, pady=10)
        button(top, "←", self.show_library, False).pack(side="left")
        label(top, game, 16, bold=True).pack(side="left", padx=12)
        self.play_button(top, game).pack(side="right")
        self.game_settings_button(top, game).pack(side="right", padx=(0, 8))

        bottom = tk.Frame(self.body, bg=CARD, padx=16, pady=10)
        bottom.pack(side="bottom", fill="x")
        saved_pack_state = self.modpack_ui_state.get(game, {})
        profiles_data = load_json(PROFILES_FILE, {})
        profile_bucket = profiles_data.get(game, {}) if isinstance(profiles_data, dict) else {}
        if not isinstance(profile_bucket, dict):
            profile_bucket = {}
        saved_profiles = {name: list(paths) for name, paths in profile_bucket.items()
                          if name != "__selected__" and isinstance(paths, list)}
        active_profile = profile_bucket.get("__selected__", "")
        if active_profile not in saved_profiles:
            active_profile = sorted(saved_profiles)[0] if saved_profiles else ""
        profile_var = tk.StringVar(self, active_profile)
        profile_style = ttk.Style(self)
        try:
            profile_style.configure("ModHub.TCombobox", fieldbackground=BG, background=CARD,
                                    foreground=FG, arrowcolor=FG, bordercolor=LINE,
                                    lightcolor=LINE, darkcolor=LINE)
            profile_style.map("ModHub.TCombobox", fieldbackground=[("readonly", BG)],
                              foreground=[("readonly", FG)])
        except tk.TclError:
            pass
        label(bottom, "Профили сборок", 9, MUTED).pack(side="left", padx=(0, 8))
        profile_combo = ttk.Combobox(bottom, textvariable=profile_var, values=sorted(saved_profiles),
                                     state="readonly", width=19, style="ModHub.TCombobox")
        profile_combo.pack(side="left", ipady=3)
        chosen = {}
        selected_paths = set(saved_pack_state.get("paths", []))
        mod_buttons = {}
        mod_records = {}
        status = tk.StringVar(self, "")
        status_label = label(bottom, "", 9, MUTED)
        status_label.configure(textvariable=status)
        status_label.pack(side="left", fill="x", expand=True, padx=8)
        share = button(bottom, "Поделиться", lambda: export_pack(), False)
        share.pack(side="left", padx=(6, 0))
        import_button = button(bottom, "Импорт", lambda: import_pack(), False)
        import_button.pack(side="left", padx=(6, 0))
        add_profile_button = button(bottom, "+", lambda: add_profile(), False)
        add_profile_button.pack(side="left", padx=(6, 0))
        delete_profile_button = button(bottom, "Удалить", lambda: delete_profile(), False)
        delete_profile_button.pack(side="left", padx=(4, 0))
        go = button(bottom, "Установить (0)", lambda: run())
        go.pack(side="right", padx=(8, 0))
        go.configure(text=tr("Установить (%d)") % len(chosen),
                     state="normal" if chosen else "disabled")

        def persist_profile_selection():
            name = profile_var.get().strip()
            paths = [item["path"] for item in chosen.values()]
            self.modpack_ui_state[game] = {"name": name, "paths": paths}
            if name and name in saved_profiles:
                profiles = load_json(PROFILES_FILE, {})
                bucket = profiles.setdefault(game, {})
                bucket[name] = paths
                bucket["__selected__"] = name
                save_json(PROFILES_FILE, profiles)
                saved_profiles[name] = list(paths)

        def update_selection_buttons():
            selected_keys = set(chosen)
            for number, btn in mod_buttons.items():
                active = number in selected_keys
                btn.base = BLUE if active else LINE
                btn.over = HOVER if active else "#343a45"
                btn.configure(text=tr("Выбран") if active else tr("Добавить"),
                              bg=btn.base, activebackground=btn.over)
            go.configure(text=tr("Установить (%d)") % len(chosen),
                         state="normal" if chosen else "disabled")

        def pick(number, mod, btn):
            if chosen.pop(number, None):
                pass
            else:
                chosen[number] = mod
            persist_profile_selection()
            update_selection_buttons()

        def load_profile(event=None):
            name = profile_var.get().strip()
            if not name or name not in saved_profiles:
                return
            paths = {os.path.normcase(path) for path in saved_profiles[name]}
            chosen.clear()
            for number, mod in mod_records.items():
                if os.path.normcase(mod["path"]) in paths:
                    chosen[number] = mod
            profile_bucket["__selected__"] = name
            profiles = load_json(PROFILES_FILE, {})
            profiles.setdefault(game, {})["__selected__"] = name
            save_json(PROFILES_FILE, profiles)
            self.modpack_ui_state[game] = {"name": name, "paths": [m["path"] for m in chosen.values()]}
            update_selection_buttons()

        def add_profile():
            name = simpledialog.askstring(tr("Создать профиль"), tr("Имя профиля"), parent=self)
            if name is None:
                return
            name = name.strip()
            if not name:
                return
            if name == "__selected__" or name in saved_profiles:
                return messagebox.showwarning(tr("Профили сборок"), tr("Имя профиля") + ": " + name)
            paths = [item["path"] for item in chosen.values()]
            profiles = load_json(PROFILES_FILE, {})
            bucket = profiles.setdefault(game, {})
            bucket[name] = paths
            bucket["__selected__"] = name
            try:
                save_json(PROFILES_FILE, profiles)
            except OSError as error:
                return messagebox.showerror(tr("Профили сборок"), str(error))
            saved_profiles[name] = paths
            profile_combo.configure(values=sorted(saved_profiles))
            profile_var.set(name)
            self.modpack_ui_state[game] = {"name": name, "paths": paths}
            status.set(tr("Профиль сохранён."))

        def delete_profile():
            name = profile_var.get().strip()
            if not name or name not in saved_profiles:
                return
            if not messagebox.askyesno(tr("Удалить профиль"), tr("Вы действительно хотите удалить профиль?")):
                return
            profiles = load_json(PROFILES_FILE, {})
            bucket = profiles.setdefault(game, {})
            bucket.pop(name, None)
            remaining = sorted(key for key in bucket if key != "__selected__" and isinstance(bucket.get(key), list))
            next_name = remaining[0] if remaining else ""
            if next_name:
                bucket["__selected__"] = next_name
            else:
                bucket.pop("__selected__", None)
            try:
                save_json(PROFILES_FILE, profiles)
            except OSError as error:
                return messagebox.showerror(tr("Профили сборок"), str(error))
            saved_profiles.pop(name, None)
            profile_combo.configure(values=remaining)
            profile_var.set(next_name)
            chosen.clear()
            if next_name:
                paths = {os.path.normcase(path) for path in saved_profiles[next_name]}
                for number, mod in mod_records.items():
                    if os.path.normcase(mod["path"]) in paths:
                        chosen[number] = mod
            update_selection_buttons()
            status.set("")

        profile_combo.bind("<<ComboboxSelected>>", load_profile)

        area = Scrollable(self.body)
        area.pack(fill="both", expand=True, padx=16)
        groups = {}
        for m in self.mods:
            if m["game"] == game:
                groups.setdefault(mod_key(m["id"]), []).append(m)
        if not groups:
            label(area.body, "Модов нет", 13, MUTED).pack(pady=40)
        number = 0
        for group in sorted(groups.values(), key=lambda g: g[0]["name"].lower()):
            group.sort(key=lambda m: version_tuple(m["version"]), reverse=True)
            newest = version_tuple(group[0]["version"])
            for m in group:
                number += 1
                row = tk.Frame(area.body, bg=CARD, padx=12, pady=8,
                               highlightthickness=1, highlightbackground=LINE)
                row.pack(fill="x", pady=3, padx=(0, 6))
                add = button(row, "Добавить", None, False)
                add.configure(width=8, command=lambda n=number, mod=m, b=add: pick(n, mod, b))
                mod_buttons[number] = add
                mod_records[number] = m
                if os.path.normcase(m["path"]) in {os.path.normcase(path) for path in selected_paths}:
                    chosen[number] = m
                add.pack(side="right")
                label(row, m["name"][:52], 11, bold=True).pack(fill="x")
                tags = [m["version"] or "?", os.path.basename(os.path.dirname(m["path"])) or m["path"][:3]]
                if len(group) > 1 and newest:
                    tags.append(tr("новая") if version_tuple(m["version"]) == newest else tr("старая"))
                if m.get("copies"):
                    tags.append(tr("копий: %d") % (len(m["copies"]) + 1))
                label(row, "  ·  ".join(tags), 9, MUTED).pack(fill="x")

        if active_profile:
            load_profile()
        else:
            update_selection_buttons()

        def run():
            mods = list(chosen.values())
            name = profile_var.get().strip() or tr("Моя сборка")
            if len({mod_key(m["id"]) for m in mods}) < len(mods) or \
                    len({m["file"].lower() for m in mods}) < len(mods):
                return messagebox.showwarning(tr("Конфликт"), tr("Выбраны две версии одного мода."))
            manual = rule.get("manual", [])
            if manual is True or any(os.path.splitext(m["file"])[1].lower() in manual for m in mods):
                return messagebox.showwarning(game, tr("Эти файлы ставятся только вручную."))
            if not messagebox.askyesno(tr("Установить"), tr("Игра закрыта? Ставим в папку:\n") + target_dir(rule, root)):
                return
            go.configure(state="disabled", text=tr("Ставлю…"))

            def finish(show, title, text):
                show(tr(title), tr(text))
                self.show_library()

            def work():
                try:
                    backup = install(rule, root, mods)
                    result = (messagebox.showinfo, "Готово", tr("Копия: ") + backup if backup else "Установлено без копии.")
                    profiles = load_json(PROFILES_FILE, {})
                    profile_bucket = profiles.setdefault(game, {})
                    profile_bucket[name] = [m["path"] for m in mods]
                    profile_bucket["__selected__"] = name
                    save_json(PROFILES_FILE, profiles)
                except Exception as error:
                    result = (messagebox.showerror, "Ошибка",
                              tr("%s\nКопии: %s") % (error, os.path.join(root, "mods_backup")))
                self.events.put(lambda: finish(*result))

            threading.Thread(target=work).start()

        def game_identifier():
            if self.db[game].get("appid"):
                return self.db[game]["appid"]
            for name, row in _GAMES.items():
                if name == game:
                    return row[0]
            return game

        def set_pack_controls(enabled):
            state = "normal" if enabled else "disabled"
            for control in (share, import_button):
                try:
                    if control.winfo_exists():
                        control.configure(state=state)
                except tk.TclError:
                    pass

        def set_pack_status(text):
            try:
                if status_label.winfo_exists():
                    status.set(text)
            except tk.TclError:
                pass

        def export_pack():
            home = os.path.expanduser("~")
            initial_dir = "D:\\" if os.path.isdir("D:\\") else os.path.join(home, "Downloads")
            if not os.path.isdir(initial_dir):
                initial_dir = home
            pack_filename = re.sub(r'[<>:"/\\|?*]+', "_", profile_var.get().strip() or tr("Моя сборка"))
            filename = filedialog.asksaveasfilename(
                title=tr("Сохранить сборку как"),
                defaultextension=".zip",
                filetypes=[(tr("ZIP-архивы"), "*.zip")],
                initialdir=initial_dir,
                initialfile=pack_filename + ".zip")
            if not filename:
                return
            pack_name = profile_var.get().strip() or tr("Моя сборка")
            selected = list(chosen.values())
            if selected:
                source_files = [(m["path"], m["file"]) for m in selected]
            else:
                source_files = [(path, os.path.basename(path)) for path in installed_files(rule, root)]
            source_files = [(path, name) for path, name in source_files if os.path.isfile(path)]
            if not source_files:
                return messagebox.showwarning(tr("Экспорт сборки"), tr("В архиве нет подходящих модов."))

            set_pack_status(tr("Подготовка архива..."))
            set_pack_controls(False)

            def work_export():
                try:
                    manifest_files = []
                    used_names = set()
                    with zipfile.ZipFile(filename, "w", zipfile.ZIP_DEFLATED) as archive:
                        for source, original_name in source_files:
                            base = os.path.basename(original_name) or os.path.basename(source)
                            stem, ext = os.path.splitext(base)
                            candidate, index = base, 2
                            while candidate.lower() in used_names:
                                candidate = "%s_%d%s" % (stem, index, ext)
                                index += 1
                            used_names.add(candidate.lower())
                            archive_name = "mods/" + candidate
                            archive.write(source, archive_name)
                            manifest_files.append({
                                "file": candidate,
                                "archive": archive_name,
                                "size": os.path.getsize(source),
                                "sha1": sha1_of(source),
                            })
                        manifest = {
                            "game_id": game_identifier(),
                            "game": game,
                            "pack_name": pack_name,
                            "files": manifest_files,
                        }
                        archive.writestr("modpack.json", json.dumps(manifest, ensure_ascii=False, indent=2))
                    result = (True, len(manifest_files), "")
                except Exception as error:
                    result = (False, 0, str(error))
                self.events.put(lambda: finish_export(result))

            def finish_export(result):
                set_pack_controls(True)
                if result[0]:
                    set_pack_status(tr("Архив готов"))
                    messagebox.showinfo(tr("Экспорт сборки"), tr("Экспортировано файлов: %d") % result[1] + "\n" + tr("Сборка сохранена:") + "\n" + filename)
                else:
                    set_pack_status(tr("Ошибка"))
                    messagebox.showerror(tr("Экспорт сборки"), tr("Не удалось создать архив: ") + result[2])

            threading.Thread(target=work_export, daemon=True).start()

        def import_pack():
            home = os.path.expanduser("~")
            initial_dir = os.path.join(home, "Downloads")
            if not os.path.isdir(initial_dir):
                initial_dir = home
            filename = filedialog.askopenfilename(
                title=tr("Выберите ZIP-архив сборки"),
                filetypes=[(tr("ZIP-архивы"), "*.zip")],
                initialdir=initial_dir)
            if not filename:
                return
            set_pack_status(tr("Импортирование сборки..."))
            set_pack_controls(False)

            def work_import():
                imported_paths = []
                backup_dir = None
                try:
                    target = target_dir(rule, root)
                    os.makedirs(target, exist_ok=True)
                    allowed = {ext.lower() for ext in rule["ext"]} | {".zip"}
                    with zipfile.ZipFile(filename, "r") as archive:
                        names = set(archive.namelist())
                        manifest = {}
                        if "modpack.json" in names:
                            info = archive.getinfo("modpack.json")
                            if info.file_size > (2 << 20):
                                raise RuntimeError(tr("В архиве нет подходящих модов."))
                            manifest = json.loads(archive.read("modpack.json").decode("utf-8-sig"))
                            manifest_id = manifest.get("game_id")
                            if manifest_id is not None and str(manifest_id) not in (str(game_identifier()), game):
                                raise RuntimeError(tr("Сборка предназначена для другой игры."))
                        entries = manifest.get("files", []) if isinstance(manifest, dict) else []
                        candidates = []
                        if entries:
                            for item in entries:
                                if isinstance(item, str):
                                    member = item
                                    requested_name = os.path.basename(item.replace("\\", "/"))
                                elif isinstance(item, dict):
                                    member = item.get("archive") or item.get("path") or item.get("file") or ""
                                    requested_name = item.get("file") or item.get("name") or os.path.basename(member.replace("\\", "/"))
                                else:
                                    continue
                                if member in names:
                                    candidates.append((member, requested_name))
                        else:
                            candidates = [(member, os.path.basename(member.replace("\\", "/")))
                                          for member in archive.namelist() if not member.endswith("/")
                                          and member.lower() != "modpack.json"]

                        if not SETTINGS["backup"]:
                            backup_dir = None
                        else:
                            backup_dir = os.path.join(root, "mods_backup", datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
                            os.makedirs(backup_dir, exist_ok=True)

                        used_names = set()
                        for member, requested_name in candidates:
                            name = os.path.basename(str(requested_name).replace("\\", "/"))
                            if not name or name in (".", "..") or os.path.splitext(name)[1].lower() not in allowed:
                                continue
                            if name.lower() in used_names:
                                continue
                            used_names.add(name.lower())
                            destination = os.path.join(target, name)
                            if os.path.isfile(destination) and backup_dir:
                                shutil.copy2(destination, os.path.join(backup_dir, name))
                            temporary = destination + ".importing"
                            with archive.open(member, "r") as source, open(temporary, "wb") as output:
                                shutil.copyfileobj(source, output)
                            os.replace(temporary, destination)
                            imported_paths.append(destination)
                    if not imported_paths:
                        raise RuntimeError(tr("В архиве нет подходящих модов."))
                    result = (True, imported_paths, backup_dir, "")
                except Exception as error:
                    result = (False, imported_paths, backup_dir, str(error))
                self.events.put(lambda: finish_import(result))

            def finish_import(result):
                set_pack_controls(True)
                if not result[0]:
                    set_pack_status(tr("Ошибка"))
                    messagebox.showerror(tr("Импорт сборки"), tr("Не удалось импортировать сборку: ") + result[3])
                    return
                paths = result[1]
                for path in paths:
                    metadata = read_metadata(path)
                    filename_only = os.path.basename(path)
                    base, version = name_and_version(filename_only)
                    record = {
                        "game": game,
                        "path": path,
                        "file": filename_only,
                        "id": metadata.get("id") or base,
                        "name": metadata.get("name") or base,
                        "version": metadata.get("version") or version,
                        "has_meta": "id" in metadata,
                        "size": os.path.getsize(path),
                    }
                    try:
                        record["sha1"] = sha1_of(path)
                    except OSError:
                        continue
                    self.mods = [m for m in self.mods if os.path.normcase(m.get("path", "")) != os.path.normcase(path)]
                    self.mods.append(record)
                set_pack_status(tr("Архив готов"))
                details = tr("Импортировано файлов: %d") % len(paths)
                if result[2]:
                    details += "\n" + tr("Резервная копия: ") + result[2]
                messagebox.showinfo(tr("Импорт сборки"), details)
                if self.view == "mods" and self.current_game == game:
                    self.show_mods(game)

            threading.Thread(target=work_import, daemon=True).start()


def single_instance(port=47653):
    lock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            lock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        lock.bind(("127.0.0.1", port))
        lock.listen(1)
    except OSError:
        lock.close()
        return None
    return lock


if __name__ == "__main__":
    guard = single_instance()
    if guard:
        App().mainloop()
    else:
        window = tk.Tk()
        window.withdraw()
        messagebox.showinfo("ModHub", tr("Уже открыт."))
        window.destroy()
