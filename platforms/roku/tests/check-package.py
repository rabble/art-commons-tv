"""Verify that the compiled Roku ZIP is a complete sideload package."""
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[3]

CANONICAL_PALETTES = (
    "warm_earth",
    "deep_blues",
    "muted_neutrals",
    "lush_greens",
    "bold_vivid",
    "monochrome_ink",
)

CANONICAL_EXHIBITIONS = (
    "iconic_masterpieces",
    "edo_rain_mist",
    "parks_golden_hour",
    "quiet_dutch_interiors",
    "great_seascapes",
    "night_candlelight",
    "botanical_plates",
    "modern_abstraction",
    "sacred_architecture",
    "global_portraits",
    "winter_snow",
    "autumn_gold",
)


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def check_package(archive):
    with ZipFile(archive) as package:
        require(package.testzip() is None, "Roku archive contains a damaged file")
        names = set(package.namelist())
        required = {"manifest", "source/main.brs", "components/GalleryScene.xml", "components/FeedTask.xml",
                    "assets/starter-catalog.json", "assets/strings.json", "assets/strings-roku.json",
                    "assets/fonts/NotoSansKR-Regular.ttf", "assets/fonts/OFL-NotoSansKR.txt", "LICENSE"}
        require(required <= names, f"Roku archive is missing {sorted(required - names)}")

        manifest = dict(line.split("=", 1) for line in package.read("manifest").decode().splitlines() if line)
        require(manifest.get("title") == "Art Commons TV", "Unexpected Roku channel title")
        main_brs = package.read("source/main.brs").decode()
        require("sub RunScreenSaver(" in main_brs, "Roku main.brs is missing RunScreenSaver entry point")

        references = list(manifest.values())
        for name in names:
            if name.startswith("components/") and name.endswith(".xml"):
                for node in ET.fromstring(package.read(name)).iter():
                    references.extend(node.attrib.values())
        for uri in references:
            if uri.startswith("pkg:/"):
                require(uri[5:] in names, f"Missing Roku package reference {uri}")

        starter = package.read("assets/starter-catalog.json")
        strings = package.read("assets/strings.json")
        roku_strings = json.loads(package.read("assets/strings-roku.json"))
        require(starter == (ROOT / "shared/catalog/starter-catalog.json").read_bytes(), "Starter catalog drifted")
        require(strings == (ROOT / "shared/l10n/strings.json").read_bytes(), "Shared translations drifted")

        for locale in ("en", "ko"):
            table = roku_strings.get(locale, {})
            for slug in CANONICAL_PALETTES:
                require(bool(table.get(f"palette_{slug}")), f"Missing Roku string palette_{slug} ({locale})")
            for slug in CANONICAL_EXHIBITIONS:
                require(bool(table.get(f"exh_{slug}")), f"Missing Roku string exh_{slug} ({locale})")

        artworks = json.loads(starter)["artworks"]
        by_id = {art["id"]: art for art in artworks}
        local_files = [name for name in names if name.startswith("assets/offline/") and name.endswith(".jpg")]
        local_ids = {PurePosixPath(name).stem for name in local_files}
        require(artworks[0]["id"] in local_ids, "Opening artwork has no offline image")
        require(local_ids <= by_id.keys(), f"Missing catalog metadata for {sorted(local_ids - by_id.keys())}")
        starter_categories = {slug for art in artworks for slug in art["categories"]}
        categories = {slug for art_id in local_ids for slug in by_id[art_id]["categories"]}
        require(categories == starter_categories, f"Offline assets omit a starter category: {sorted(starter_categories - categories)}")
        require(starter_categories <= set(json.loads(strings)["categories"]["en"]), "Starter catalog uses unknown category")
        for name in local_files:
            image = package.read(name)
            require(image[:2] == b"\xff\xd8" and image[-2:] == b"\xff\xd9", f"Invalid offline JPEG {name}")

    print(f"Roku ZIP verified with {len(artworks)} artwork records, {len(local_ids)} offline images "
          f"covering {len(categories)} starter categories, and RunScreenSaver entry point")


if __name__ == "__main__":
    check_package(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist/tv/art-commons-tv-roku.zip")
