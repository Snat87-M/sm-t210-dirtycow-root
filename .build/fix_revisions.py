import os
import shutil
import subprocess
import concurrent.futures

ROOT = "/opt/lt02twrp"

items = []
with open("/tmp/bad_projects.txt") as f:
    for line in f:
        path, url, rev = line.rstrip("\n").split("\t")
        items.append((path, url, rev))


def fix(item):
    path, url, rev = item
    dest = os.path.join(ROOT, path)
    branch = rev.replace("refs/tags/", "").replace("refs/heads/", "")
    if os.path.isdir(dest):
        shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    r = subprocess.run(["git", "clone", "--depth", "1", "--branch", branch, "-q", url, dest],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return "FAIL %s\n     %s" % (path, r.stderr.strip()[:160])
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=dest,
                          capture_output=True, text=True).stdout.strip()
    return "OK   %s @ %s (%s)" % (path, branch, head[:10])


with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
    for res in ex.map(fix, items):
        print(res, flush=True)
