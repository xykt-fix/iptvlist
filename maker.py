#!/usr/bin/python3
"""Generate M3U playlists from the markdown channel lists in lists/."""

import re
from pathlib import Path

COUNTRY_CODES = {
    "bg": "BG", "international": "US", "es": "ES",
}


class Channel:
    """A single channel entry parsed from a markdown list line."""

    def __init__(self, group, md_line, country_code=""):
        self.group = group.replace('"', '')
        self.country_code = country_code
        md_line = md_line.strip()
        parts = md_line.split("|")
        self.number = parts[1].strip().replace('"', '')
        self.name = parts[2].strip().replace('"', '')
        self.url = parts[3].strip()
        self.url = self.url[self.url.find("(") + 1:self.url.rfind(")")]
        self.logo = parts[4].strip()
        self.logo = self.logo[self.logo.find('src="') + 5:self.logo.rfind('"')].replace('"', '')
        self.chno = self.number if self.number and self.number != "0" else None
        if len(parts) > 6:
            self.epg = parts[5].strip().replace('"', '')
        else:
            self.epg = None

    def to_m3u_line(self):
        """Render this channel as a #EXTINF entry followed by its URL."""
        country = f' tvg-country="{self.country_code}"' if self.country_code else ""
        chno = f' tvg-chno="{self.chno}"' if self.chno else ""
        epg = f' tvg-id="{self.epg}"' if self.epg else ""
        tvg_name = re.sub(r'\s*[Ⓐ-ⓩ]+\s*$', '', self.name)
        return (
            f'#EXTINF:-1 tvg-name="{tvg_name}" tvg-logo="{self.logo}"{epg}{chno}{country}'
            f' group-title="{self.group}",{self.name}\n{self.url}'
        )


def main():
    """Build the combined playlist.m3u8 and one per-country playlist."""
    base_dir = Path(__file__).resolve().parent
    lists_dir = base_dir / "lists"
    dir_playlists = base_dir / "playlists"
    dir_playlists.mkdir(exist_ok=True)

    all_channels = []

    for md_file in sorted(lists_dir.glob("*.md")):
        stem = md_file.stem.lower()
        country_code = COUNTRY_CODES.get(stem, "")
        group_name = stem.replace("_", " ").title()
        country_channels = []

        with md_file.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                # Skip headers, table dividers, and non-table lines
                if not line.startswith("|") or line.startswith("| #") or line.startswith("| :"):
                    continue
                parts = line.split("|")
                if len(parts) < 5 or not parts[3].strip():
                    continue
                try:
                    ch = Channel(group_name, line, country_code)
                    if ch.url:
                        country_channels.append(ch)
                        all_channels.append(ch)
                except Exception as e:
                    print(f"Skipping malformed line in {md_file.name}: {line} ({e})")

        if country_channels:
            out_file = dir_playlists / f"playlist_{stem}.m3u8"
            with out_file.open("w", encoding="utf-8") as out:
                out.write("#EXTM3U\n")
                for ch in country_channels:
                    out.write(ch.to_m3u_line() + "\n")

    # Write combined master playlist
    master_file = dir_playlists / "playlist.m3u8"
    with master_file.open("w", encoding="utf-8") as master:
        master.write("#EXTM3U\n")
        for ch in all_channels:
            master.write(ch.to_m3u_line() + "\n")

    print(f"Generated playlists with {len(all_channels)} total channels.")


if __name__ == "__main__":
    main()
