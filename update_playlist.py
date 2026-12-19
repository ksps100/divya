import re
import urllib.request
from urllib.error import URLError, HTTPError
from urllib.parse import urlparse

SOURCES = [
    ("Kannada", "https://iptv-org.github.io/iptv/languages/kan.m3u"),
    ("Hindi", "https://iptv-org.github.io/iptv/languages/hin.m3u"),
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


def is_usable_url(url: str) -> bool:
    low = url.lower()
    if not low.startswith("https://"):
        return False
    if "hdnts=" in low:
        return False
    parsed = urlparse(url)
    if parsed.port is not None and parsed.port != 443:
        return False
    return True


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
    has_vlc_opt = False
    for line in content.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("#EXTINF:"):
            current_extinf = set_group_title(line, group_name)
            has_vlc_opt = False
        elif line.startswith("#EXTVLCOPT:") and current_extinf:
            has_vlc_opt = True
        elif not line.startswith("#") and current_extinf:
            if not has_vlc_opt and is_usable_url(line):
                channel_name = current_extinf.split(",")[-1].strip()
                entries.append((channel_name, current_extinf, line))
            current_extinf = None
            has_vlc_opt = False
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

    all_entries = []
    for group_name, source_url in SOURCES:
        try:
            with urllib.request.urlopen(source_url, timeout=45) as response:
                content = response.read().decode("utf-8", errors="ignore")
                all_entries.extend(parse_m3u(content, group_name))
        except Exception as exc:
            print(f"Failed to fetch {source_url}: {exc}")

    output_lines = ["#EXTM3U"]
    added_count = 0

    for target in target_names:
        query = target.lower()
        matches = [
            (get_res_score(extinf, url), extinf, url)
            for name, extinf, url in all_entries
            if query in name.lower()
        ]
        if not matches:
            print(f"SKIPPED (no compatible stream): {target}")
            continue

        matches.sort(key=lambda item: item[0], reverse=True)

        for _, extinf, url in matches:
            if is_stream_active(url, timeout=3):
                output_lines.extend([extinf, url])
                added_count += 1
                break
        else:
            print(f"SKIPPED (inactive): {target}")

    with open("diya.m3u", "w", encoding="utf-8") as output_file:
        output_file.write("\n".join(output_lines) + "\n")

    print(f"Added {added_count} working channels to diya.m3u")


if __name__ == "__main__":
    main()
