"""Verify that the compiled Roku ZIP is a complete sideload package."""
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[3]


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
        require(starter == (ROOT / "shared/catalog/starter-catalog.json").read_bytes(), "Starter catalog drifted")
        require(strings == (ROOT / "shared/l10n/strings.json").read_bytes(), "Shared translations drifted")
        artworks = json.loads(starter)["artworks"]
        by_id = {art["id"]: art for art in artworks}
        local_files = [name for name in names if name.startswith("assets/offline/") and name.endswith(".jpg")]
        local_ids = {PurePosixPath(name).stem for name in local_files}
        require(artworks[0]["id"] in local_ids, "Opening artwork has no offline image")
        require(local_ids <= by_id.keys(), f"Missing catalog metadata for {sorted(local_ids - by_id.keys())}")
        categories = {slug for art_id in local_ids for slug in by_id[art_id]["categories"]}
        known_categories = set(json.loads(strings)["categories"]["en"])
        starter_categories = {slug for art in artworks for slug in art["categories"]}
        require(categories <= known_categories, "Offline assets reference unknown category")
        require(starter_categories <= categories, "Offline assets omit a starter category")
        for name in local_files:
            image = package.read(name)
            require(image[:2] == b"\xff\xd8" and image[-2:] == b"\xff\xd9", f"Invalid offline JPEG {name}")

    print(f"Roku ZIP verified with {len(artworks)} artwork records and {len(local_ids)} offline images "
          f"covering {len(categories)} categories")


if __name__ == "__main__":
    check_package(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist/tv/art-commons-tv-roku.zip")
