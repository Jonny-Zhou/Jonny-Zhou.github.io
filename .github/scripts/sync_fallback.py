#!/usr/bin/env python3
"""Sync the static fallback version/size in index.html with the latest
zContainer release (rolling tag `latest`, which carries both the
standard and combo IPAs; both editions share the version number)."""
import json
import os
import re
import urllib.request

API = "https://api.github.com/repos/Jonny-Zhou/zContainer/releases/tags/latest"


def fetch():
    req = urllib.request.Request(API, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "zc-site-sync",
    })
    token = os.environ.get("GH_TOKEN")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.load(r)
    m = re.search(r"\d+\.\d+\.\d+\.\d+", d.get("name") or "")
    assets = {a["name"]: a["size"] for a in d.get("assets", [])}
    std_size = assets.get("zContainer.ipa")
    combo_size = assets.get("zContainer+SideStore.ipa")
    if not m or std_size is None or combo_size is None:
        raise SystemExit("release latest: version or ipa asset missing")
    return m.group(0), std_size, combo_size


def mb(n):
    return f"{n / 1000000:.1f}"


def main():
    version, std_size, combo_size = fetch()
    with open("index.html", encoding="utf-8") as f:
        s = f.read()
    orig = s
    s = re.sub(r"2\.0\.0\.\d+", version, s)
    # Sizes appear in order: standard then combo, zh then en.
    sizes = iter([mb(std_size), mb(combo_size)] * 2)
    s = re.sub(r"(约 |~)[0-9.]+ MB",
               lambda m: m.group(1) + next(sizes) + " MB", s)
    if s == orig:
        print(f"fallback already {version}; no change")
        return
    with open("index.html", "w", encoding="utf-8") as f:
        f.write(s)
    print(f"fallback updated to {version} "
          f"(std {mb(std_size)} MB, combo {mb(combo_size)} MB)")


if __name__ == "__main__":
    main()
