import re
import urllib.request
from urllib.error import URLError, HTTPError

SOURCES = [
    "https://dearbulut.github.io/iptv/playlists/language/kan.m3u",
    "https://dearbulut.github.io/iptv/playlists/language/hin.m3u",
]

RES_PRIORITY = {
    "2160p": 4,
    "4k": 4,
    "1080p": 3,
    "720p": 2,
    "576p": 1,
    "480p": 1,
    "360p": 0,
}


def get_res_score(extinf: str, url: str) -> int:
    text = f"{extinf} {url}".lower()
    for key, score in RES_PRIORITY.items():
        if key in text:
            return score
    match = re.search(r"(\d{3,4})p", text)
    if match:
        return int(match.group(1))
    return -1


def is_stream_active(url: str, timeout: int = 8) -> bool:
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    request = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return 200 <= response.status < 400
    except (URLError, HTTPError, TimeoutError, ValueError):
        return False


def parse_m3u(content: str):
    entries = []
    current_extinf = None
    extra_opts = []
    for line in content.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("#EXTINF:"):
            current_extinf = line
            extra_opts = []
        elif line.startswith("#EXTVLCOPT:") and current_extinf:
            extra_opts.append(line)
        elif not line.startswith("#") and current_extinf:
            channel_name = current_extinf.split(",")[-1].strip()
            block_lines = [current_extinf] + extra_opts + [line]
            entries.append((channel_name, current_extinf, line, block_lines))
            current_extinf = None
            extra_opts = []
    return entries


def load_channels_txt(path: str = "channels.txt"):
    with open(path, "r", encoding="utf-8") as file:
        return [
            line.strip()
            for line in file
            if line.strip() and not line.strip().startswith("#")
        ]


def main():
    target_names = load_channels_txt("channels.txt")
    print(f"Total channels in channels.txt: {len(target_names)}")

    all_entries = []
    for source_url in SOURCES:
        try:
            with urllib.request.urlopen(source_url, timeout=15) as response:
                content = response.read().decode("utf-8", errors="ignore")
                all_entries.extend(parse_m3u(content))
        except Exception as exc:
            print(f"Failed to fetch {source_url}: {exc}")

    output_lines = ["#EXTM3U"]
    added_count = 0

    for target in target_names:
        query = target.lower()
        matches = [
            (get_res_score(extinf, url), block_lines, url)
            for name, extinf, url, block_lines in all_entries
            if query in name.lower()
        ]
        if not matches:
            print(f"NOT FOUND in playlists: {target}")
            continue

        matches.sort(key=lambda item: item[0], reverse=True)

        selected_block = None
        for _, block_lines, url in matches:
            if is_stream_active(url):
                selected_block = block_lines
                break

        if not selected_block:
            selected_block = matches[0][1]
            print(f"FALLBACK high-res added (check failed): {target}")

        output_lines.extend(selected_block)
        added_count += 1

    with open("diya.m3u", "w", encoding="utf-8") as output_file:
        output_file.write("\n".join(output_lines) + "\n")

    print(f"Added {added_count} of {len(target_names)} channels to diya.m3u")


if __name__ == "__main__":
    main()
