import os
import subprocess
import urllib.request
import xml.etree.ElementTree as ET
import concurrent.futures

ROOT = "/opt/lt02twrp"
MAN = ("https://raw.githubusercontent.com/minimal-manifest-twrp/"
       "platform_manifest_twrp_omni/twrp-4.4-deprecated/default.xml")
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


def git(*args, cwd=None):
    return subprocess.run(["git"] + list(args), cwd=cwd, capture_output=True, text=True)


def expected_ref(rev):
    # el manifiesto usa refs/tags/... para AOSP y nombres de rama para omnirom
    if rev.startswith("refs/"):
        return rev
    return "refs/heads/" + rev


def check(item):
    path, url, rev = item
    d = os.path.join(ROOT, path)
    if not os.path.isdir(os.path.join(d, ".git")):
        return (path, url, rev, None, "MISSING")
    head = git("rev-parse", "HEAD", cwd=d).stdout.strip()
    ref = expected_ref(rev)
    ls = git("ls-remote", url, ref).stdout.strip().splitlines()
    if not ls:
        return (path, url, rev, head, "REF_NOT_FOUND %s" % ref)
    want = None
    for line in ls:
        sha, name = line.split("\t")
        if name.endswith("^{}"):
            want = sha
            break
    if want is None:
        want = ls[0].split("\t")[0]
    if head == want:
        return (path, url, rev, head, "OK")
    return (path, url, rev, head, "MISMATCH want=%s" % want)


results = []
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
    for r in ex.map(check, projects):
        results.append(r)
        if r[4] != "OK":
            print("%-14s %-45s %s" % (r[4].split()[0], r[0], r[2]), flush=True)

bad = [r for r in results if r[4] != "OK"]
print("\nTOTAL %d  BAD %d" % (len(results), len(bad)))

with open("/tmp/bad_projects.txt", "w") as f:
    for path, url, rev, head, st in bad:
        f.write("%s\t%s\t%s\n" % (path, url, rev))
