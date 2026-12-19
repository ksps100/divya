import re
import urllib.request

SOURCES = [
    "https://iptv-org.github.io/iptv/languages/kan.m3u",
    "https://iptv-org.github.io/iptv/languages/hin.m3u",
]

PLAYLIST_PATH = "diya.m3u"


def normalize_name(name: str) -> str:
    name = re.sub(r"\(.*?\)", "", name)
    name = re.sub(r"\b(HD|SD|FHD|4K|India)\b", "", name, flags=re.IGNORECASE)
    return re.sub(r"[^a-z0-9]", "", name.lower())


def fetch_source_map() -> dict:
    found = {}
    headers = {"User-Agent": "Mozilla/5.0"}
    for url in SOURCES:
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as resp:
                lines = resp.read().decode("utf-8", errors="ignore").splitlines()
        except Exception as exc:
            print(f"Source fetch failed ({url}): {exc}")
            continue

        last_name = None
        for line in lines:
            line = line.strip()
            if not line:
                continue
            if line.startswith("#EXTINF:"):
                last_name = normalize_name(line.split(",")[-1])
            elif not line.startswith("#") and last_name:
                if line.startswith("https://") and "hdnts=" not in line.lower():
                    found.setdefault(last_name, line)
                last_name = None
    return found


def main():
    with open(PLAYLIST_PATH, "r", encoding="utf-8") as f:
        lines = f.read().splitlines()

    source_map = fetch_source_map()
    out = []
    updated = 0
    i = 0

    while i < len(lines):
        line = lines[i]
        if line.startswith("#EXTINF:") and i + 1 < len(lines):
            out.append(line)
            next_line = lines[i + 1].strip()
            if not next_line.startswith("#"):
                key = normalize_name(line.split(",")[-1])
                new_url = source_map.get(key)
                if new_url and new_url != next_line:
                    out.append(new_url)
                    updated += 1
                else:
                    out.append(next_line)
                i += 2
                continue
        out.append(line)
        i += 1

    with open(PLAYLIST_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")

    print(f"Updated {updated} channel URLs in {PLAYLIST_PATH}")


if __name__ == "__main__":
    main()
