#!/usr/bin/env python3
"""Write releases.json: the release lists of every tool shown on the download page.

The page reads this file from its own site instead of asking api.github.com from every
visitor's browser (GitHub allows only 60 anonymous requests per hour per address).
Run by .github/workflows/update-releases.yml with GitHub's own token (5000 requests/hour).

The tools are taken from the data-repo="..." attributes in index.html, so a new card needs
no change here. Only the few fields the page uses are kept. The file is rewritten only when
something changed or when it is older than 20 hours (so the page can tell the data is fresh).
"""
import datetime
import json
import os
import re
import sys
import urllib.request

OWNER = "FrancisOtieno-Hub"
KEEP_RELEASES = 5
REFRESH_HOURS = 20


def repos_in_page(path="index.html"):
    html = open(path, encoding="utf-8").read()
    seen = []
    for name in re.findall(r'data-repo="([A-Za-z0-9._-]+)"', html):
        if name not in seen:
            seen.append(name)
    return seen


def fetch_releases(repo):
    url = "https://api.github.com/repos/%s/%s/releases?per_page=10" % (OWNER, repo)
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "windows-tools-releases-json"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        data = json.load(r)
    if not isinstance(data, list):
        raise ValueError("unexpected answer for " + repo)
    return data


def trim(releases):
    """only the fields the page uses; no drafts"""
    out = []
    for r in releases:
        if r.get("draft"):
            continue
        assets = []
        for a in r.get("assets") or []:
            item = {"name": a.get("name"), "size": a.get("size"),
                    "browser_download_url": a.get("browser_download_url")}
            if a.get("digest"):
                item["digest"] = a["digest"]
            assets.append(item)
        out.append({"tag_name": r.get("tag_name"), "draft": False, "prerelease": bool(r.get("prerelease")),
                    "published_at": r.get("published_at"), "html_url": r.get("html_url"),
                    "body": r.get("body") or "", "assets": assets})
        if len(out) == KEEP_RELEASES:
            break
    return out


def main(path="releases.json", page="index.html", now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    try:
        previous = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        previous = {}
    old_repos = previous.get("repos") if isinstance(previous.get("repos"), dict) else {}

    repos, failed = {}, []
    for name in repos_in_page(page):
        try:
            repos[name] = trim(fetch_releases(name))
            print("ok     %-28s %d release(s)" % (name, len(repos[name])))
        except Exception as exc:  # keep the last good data of this tool
            failed.append(name)
            print("FAILED %-28s %s" % (name, exc))
            if name in old_repos:
                repos[name] = old_repos[name]
    if not repos or len(failed) == len(repos_in_page(page)):
        print("nothing could be fetched; releases.json left as it is")
        return 1

    fresh = False
    try:
        age = now - datetime.datetime.fromisoformat(previous["generated"].replace("Z", "+00:00"))
        fresh = datetime.timedelta(0) <= age < datetime.timedelta(hours=REFRESH_HOURS)
    except (KeyError, ValueError, AttributeError):
        pass
    if repos == old_repos and fresh:
        print("no change; releases.json is recent, not rewritten")
        return 0
    data = {"generated": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "repos": repos}
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("wrote %s (%d tool(s)%s)" % (path, len(repos), ", %d kept from before" % len(failed) if failed else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
