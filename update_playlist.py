import re
import urllib.request
from urllib.error import URLError, HTTPError

SOURCES = [
    ("Kannada", "https://dearbulut.github.io/iptv/playlists/language/kan.m3u"),
    ("Hindi", "https://dearbulut.github.io/iptv/playlists/language/hin.m3u"),
]

EPG_URL = "https://dearbulut.github.io/iptv/epg/guide.xml.gz"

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


def is_https_stream(url: str) -> int:
    return 1 if url.lower().startswith("https://") else 0


def is_stream_active(url: str, timeout: int = 3) -> bool:
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    request = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return 200 <= response.status < 400
    except (URLError, HTTPError, TimeoutError, ValueError):
        return False


def set_group_title(extinf: str, group_name: str) -> str:
    if 'group-title="' in extinf:
        return re.sub(r'group-title="[^"]*"', f'group-title="{group_name}"', extinf)
    parts = extinf.split(",", 1)
    if len(parts) == 2:
        return f'{parts[0]} group-title="{group_name}",{parts[1]}'
    return f'{extinf} group-title="{group_name}"'


def parse_m3u(content: str, group_name: str):
    entries = []
    current_extinf = None
    extra_opts = []
    for line in content.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("#EXTINF:"):
            current_extinf = set_group_title(line, group_name)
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
    for group_name, source_url in SOURCES:
        try:
            with urllib.request.urlopen(source_url, timeout=15) as response:
                content = response.read().decode("utf-8", errors="ignore")
                all_entries.extend(parse_m3u(content, group_name))
        except Exception as exc:
            print(f"Failed to fetch {source_url}: {exc}")

    output_lines = [f'#EXTM3U x-tvg-url="{EPG_URL}"']
    added_count = 0

    for target in target_names:
        query = target.lower()
        matches = [
            (is_https_stream(url), get_res_score(extinf, url), block_lines, url)
            for name, extinf, url, block_lines in all_entries
            if query in name.lower()
        ]
        if not matches:
            print(f"NOT FOUND in playlists: {target}")
            continue

        # ಮೊದಲು https://, ನಂತರ ರೆಸಲ್ಯೂಷನ್ ಸ್ಕೋರ್ ಆಧಾರದ ಮೇಲೆ ವಿಂಗಡಣೆ
        matches.sort(key=lambda item: (item[0], item[1]), reverse=True)

        selected_block = None
        for _, _, block_lines, url in matches:
            if is_stream_active(url, timeout=3):
                selected_block = block_lines
                break

        if not selected_block:
            selected_block = matches[0][2]
            print(f"FALLBACK added (check failed): {target}")

        output_lines.extend(selected_block)
        added_count += 1

    with open("diya.m3u", "w", encoding="utf-8") as output_file:
        output_file.write("\n".join(output_lines) + "\n")

    print(f"Added {added_count} of {len(target_names)} channels to diya.m3u")


if __name__ == "__main__":
    main()
