import os
import subprocess
import urllib.request
import xml.etree.ElementTree as ET
import concurrent.futures

ROOT = "/opt/lt02twrp"
MAN = ("https://raw.githubusercontent.com/minimal-manifest-twrp/"
       "platform_manifest_twrp_omni/twrp-4.4-deprecated/default.xml")
# La rama 7.1 de bootable/recovery del manifiesto no compila contra un arbol
# 4.4; usamos TWRP 2.8 (rama android-4.4 de omnirom).
OVERRIDES = {
    "bootable/recovery": ("https://github.com/omnirom/android_bootable_recovery", "android-4.4"),
}

root = ET.fromstring(urllib.request.urlopen(MAN, timeout=60).read())
remotes = {r.get("name"): r.get("fetch") for r in root.findall("remote")}
default_rev = root.find("default").get("revision")

projects = []
for p in root.findall("project"):
    path, name = p.get("path"), p.get("name")
    rev = p.get("revision") or default_rev
    url = remotes[p.get("remote") or "aosp"].rstrip("/") + "/" + name
    if path in OVERRIDES:
        url, rev = OVERRIDES[path]
    projects.append((path, url, rev))


def clone(item):
    path, url, rev = item
    dest = os.path.join(ROOT, path)
    if os.path.isdir(os.path.join(dest, ".git")):
        return "SKIP  %s" % path
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    cmd = ["git", "clone", "--depth", "1", "--branch", rev, "-q", url, dest]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        r = subprocess.run(["git", "clone", "--depth", "1", "-q", url, dest],
                           capture_output=True, text=True)
    if r.returncode == 0:
        return "OK    %s @ %s" % (path, rev)
    return "FAIL  %s @ %s\n      %s" % (path, rev, r.stderr.strip()[:200])


with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
    for res in ex.map(clone, projects):
        print(res, flush=True)
