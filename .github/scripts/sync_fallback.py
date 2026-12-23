#!/usr/bin/env python3
"""Sync the static fallback version/size in index.html with the latest
zContainer releases (rolling tags zc / zc-ss). Combo (zc-ss) is the
authority for the version number; both editions share the number."""
import json
import os
import re
import sys
import urllib.request

API = "https://api.github.com/repos/Jonny-Zhou/zContainer/releases/tags/"


def fetch(tag):
    req = urllib.request.Request(API + tag, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "zc-site-sync",
    })
    token = os.environ.get("GH_TOKEN")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.load(r)
    m = re.search(r"\d+\.\d+\.\d+\.\d+", d.get("name") or "")
    ipa = next((a for a in d.get("assets", [])
                if a["name"].lower().endswith(".ipa")), None)
    if not m or not ipa:
        raise SystemExit(f"release {tag}: version or ipa asset missing")
    return m.group(0), ipa["size"]


def mb(n):
    return f"{n / 1000000:.1f}"


def main():
    std_v, std_size = fetch("zc")
    combo_v, combo_size = fetch("zc-ss")
    if std_v != combo_v:
        # Combo publishes first; standard may lag briefly. Wait for both
        # to agree so the fallback never shows a half-published pair.
        print(f"versions differ (zc={std_v}, zc-ss={combo_v}); skipping")
        return
    with open("index.html", encoding="utf-8") as f:
        s = f.read()
    orig = s
    s = re.sub(r"2\.0\.0\.\d+", combo_v, s)
    # Sizes appear in order: standard then combo, zh then en.
    sizes = iter([mb(std_size), mb(combo_size)] * 2)
    s = re.sub(r"(约 |~)[0-9.]+ MB",
               lambda m: m.group(1) + next(sizes) + " MB", s)
    if s == orig:
        print(f"fallback already {combo_v}; no change")
        return
    with open("index.html", "w", encoding="utf-8") as f:
        f.write(s)
    print(f"fallback updated to {combo_v} "
          f"(std {mb(std_size)} MB, combo {mb(combo_size)} MB)")


if __name__ == "__main__":
    main()
