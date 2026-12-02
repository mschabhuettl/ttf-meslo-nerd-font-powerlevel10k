#!/usr/bin/env python3
"""Follow the upstream MesloLGS NF fonts and cross-check them against the AUR package.

  watch.py check    look for a new upstream commit that changes the four fonts and adopt it
  watch.py verify   check that fonts, spec and state.json agree

Upstream (romkatv/powerlevel10k-media) is the source of truth. `check` prints one result (also
written to $GITHUB_OUTPUT as `result`):
  unchanged   nothing to do
  state-only  state.json changed (cross-check confirmed, or new commit without font changes)
  release     new fonts adopted: fonts, spec and state.json were updated; `tag` is set
  blocked     a change that must not be released (reason in the issue)
`issue` is `true` when --issue-file holds a report for the owner; `issue_title` is its title.

Version: the Nerd Fonts patcher version in the fonts' own version string (name ID 5, for example
"Version 1.210;Nerd Fonts 2.3.3" gives 2.3.3). Equal version, new commit: Release + 1.

AUR cross-check (RPC v5 and PKGBUILD text from cgit, parsed as text and never executed):
  match           same font checksums: "cross-checked"
  behind          AUR pins an older upstream commit: release anyway, "not yet cross-checked"
  mismatch        checksums or version disagree for the same files: no release, issue
  other-upstream  the AUR takes its sources from somewhere else: issue only
  unreachable     AUR not usable right now: treated like "behind"
"""

import argparse
import datetime
import hashlib
import json
import os
import re
import shlex
import struct
import sys
import urllib.error
import urllib.parse
import urllib.request

PKGNAME = "ttf-meslo-nerd-font-powerlevel10k"
UPSTREAM = "https://github.com/romkatv/powerlevel10k-media"
UPSTREAM_API = "https://api.github.com/repos/romkatv/powerlevel10k-media"
UPSTREAM_RAW = "https://raw.githubusercontent.com/romkatv/powerlevel10k-media"
AUR_RPC = "https://aur.archlinux.org/rpc/v5/info?arg[]=" + PKGNAME
AUR_PKGBUILD = "https://aur.archlinux.org/cgit/aur.git/plain/PKGBUILD?h=" + PKGNAME
LICENSE_FILE = "MesloLGS NF License.txt"
STALE_DAYS = 30

# Upstream file name -> file name in fonts/ and in the RPM.
FONTS = {
    "MesloLGS NF Regular.ttf": "MesloLGS-NF-Regular.ttf",
    "MesloLGS NF Bold.ttf": "MesloLGS-NF-Bold.ttf",
    "MesloLGS NF Italic.ttf": "MesloLGS-NF-Italic.ttf",
    "MesloLGS NF Bold Italic.ttf": "MesloLGS-NF-Bold-Italic.ttf",
}

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = PKGNAME + ".spec"
STATE = "state.json"
CROSS_CHECKED, NOT_YET = "cross-checked", "not yet cross-checked"


class Unmappable(Exception):
    """Something upstream or in the AUR that this script cannot map onto the package."""


def sha256(data):
    return hashlib.sha256(data).hexdigest()


# ---- Reading fonts and PKGBUILDs ---------------------------------------------------------

def nerd_fonts_version(data):
    """The Nerd Fonts version from the name table (name ID 5) of a TrueType font."""
    try:
        num_tables = struct.unpack_from(">H", data, 4)[0]
        for i in range(num_tables):
            tag, _, offset, _ = struct.unpack_from(">4sIII", data, 12 + 16 * i)
            if tag == b"name":
                break
        else:
            raise Unmappable("font has no name table")
        _, count, string_offset = struct.unpack_from(">HHH", data, offset)
        for i in range(count):
            platform, _, _, name_id, length, start = struct.unpack_from(">HHHHHH", data, offset + 6 + 12 * i)
            if name_id == 5:
                raw = data[offset + string_offset + start:offset + string_offset + start + length]
                text = raw.decode("utf-16-be" if platform in (0, 3) else "latin-1")
                m = re.search(r"Nerd Fonts (\d+(?:\.\d+)+)", text)
                if m:
                    return m.group(1)
    except struct.error:
        raise Unmappable("font is not a readable TrueType file")
    raise Unmappable("no 'Nerd Fonts X.Y.Z' in the font's version string")


def parse_pkgbuild(text):
    """The top-level variables of a PKGBUILD as str or list values."""
    variables = {}
    assign = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)=", re.M)
    try:
        for m in assign.finditer(text):
            name, start = m.group(1), m.end()
            if name in variables:
                raise Unmappable("%s is assigned twice" % name)
            if text.startswith("(", start):
                end = text.index(")", start)
                variables[name] = shlex.split(text[start + 1:end], comments=True)
            else:
                end = text.find("\n", start)
                words = shlex.split(text[start:end if end >= 0 else len(text)], comments=True)
                variables[name] = words[0] if len(words) == 1 else words
    except ValueError as e:
        raise Unmappable("cannot parse the PKGBUILD: %s" % e)
    return variables


def map_pkgbuild(text):
    """Map a PKGBUILD to {pkgver, commit, fonts: {rpm name: sha256}} or raise Unmappable.
    Only a PKGBUILD that takes exactly the four fonts from one commit of upstream maps."""
    v = parse_pkgbuild(text)
    for name in ("_commit", "pkgver", "source", "sha256sums"):
        if name not in v:
            raise Unmappable("%s is missing" % name)
    if not isinstance(v["_commit"], str) or not re.fullmatch(r"[0-9a-f]{40}", v["_commit"]):
        raise Unmappable("_commit is not a full commit hash: %r" % (v["_commit"],))
    if not isinstance(v["pkgver"], str) or not isinstance(v.get("pkgname", PKGNAME), str):
        raise Unmappable("pkgver is not a single value")
    sources, sums = v["source"], v["sha256sums"]
    if not isinstance(sources, list) or not isinstance(sums, list) or len(sources) != len(sums):
        raise Unmappable("source and sha256sums do not form matching arrays")
    prefix = "%s/raw/%s/" % (UPSTREAM, v["_commit"])
    fonts = {}
    for source, checksum in zip(sources, sums):
        url = source.split("::", 1)[-1]
        for name in ("_commit", "pkgver", "pkgname"):
            value = v.get(name, PKGNAME if name == "pkgname" else None)
            url = url.replace("${%s}" % name, value).replace("$" + name, value)
        upstream_name = urllib.parse.unquote(url[len(prefix):]) if url.startswith(prefix) else None
        if upstream_name not in FONTS or not re.fullmatch(r"[0-9a-f]{64}", checksum):
            raise Unmappable("source is not one of the four fonts of %s: %s" % (UPSTREAM, url))
        fonts[FONTS[upstream_name]] = checksum
    if len(sources) != len(FONTS) or len(fonts) != len(FONTS):
        raise Unmappable("expected exactly the four MesloLGS NF fonts as sources")
    return {"pkgver": v["pkgver"], "commit": v["_commit"], "fonts": fonts}


# ---- The outside world (replaced by a fake in the tests) ---------------------------------

class Live:
    """Upstream on GitHub and the AUR, over HTTP."""

    @staticmethod
    def get(url):
        headers = {"User-Agent": PKGNAME + "-watch"}
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        if token and url.startswith("https://api.github.com/"):
            headers["Authorization"] = "Bearer " + token
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as resp:
            return resp.read()

    def head(self):
        """The newest upstream commit that changed any of the four fonts."""
        newest = None
        for name in FONTS:
            url = "%s/commits?path=%s&per_page=1" % (UPSTREAM_API, urllib.parse.quote(name))
            commits = json.loads(self.get(url))
            if not commits:
                raise Unmappable("no upstream commit found for %s" % name)
            c = commits[0]
            found = {"commit": c["sha"], "date": c["commit"]["committer"]["date"],
                     "message": c["commit"]["message"].splitlines()[0]}
            if newest is None or found["date"] > newest["date"]:
                newest = found
        return newest

    def fetch(self, commit, name):
        return self.get("%s/%s/%s" % (UPSTREAM_RAW, commit, urllib.parse.quote(name)))

    def aur(self):
        """(version from the RPC, PKGBUILD text)"""
        results = json.loads(self.get(AUR_RPC))["results"]
        if len(results) != 1:
            raise ValueError("AUR RPC returned %d results" % len(results))
        return results[0]["Version"], self.get(AUR_PKGBUILD).decode("utf-8", errors="replace")

    def compare(self, base, head):
        """GitHub's status of `head` relative to `base`: ahead, behind, identical or diverged."""
        return json.loads(self.get("%s/compare/%s...%s" % (UPSTREAM_API, base, head)))["status"]


# ---- Files -------------------------------------------------------------------------------

def read(root, path, mode="r"):
    with open(os.path.join(root, path), mode) as f:
        return f.read()


def write(root, path, data):
    with open(os.path.join(root, path), "wb" if isinstance(data, bytes) else "w") as f:
        f.write(data)


def dump(state):
    return json.dumps(state, indent=2, sort_keys=True) + "\n"


def version_key(version):
    return [int(n) for n in version.split(".")]


def update_spec(spec, version, release, commit, today):
    spec = re.sub(r"(?m)^(%global commit ).*$", lambda m: m.group(1) + commit, spec)
    spec = re.sub(r"(?m)^(Version:\s+).*$", lambda m: m.group(1) + version, spec)
    spec = re.sub(r"(?m)^(Release:\s+)\d+", lambda m: m.group(1) + str(release), spec)
    author = re.search(r"(?m)^%changelog\n\* \w{3} \w{3} \d{2} \d{4} (.+?) - ", spec).group(1)
    day = "%s %s %02d %d" % (("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")[today.weekday()],
                             ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct",
                              "Nov", "Dec")[today.month - 1], today.day, today.year)
    entry = "* %s %s - %s-%d\n- Update to MesloLGS NF %s from upstream commit %s\n\n" % (
        day, author, version, release, version, commit[:12])
    return spec.replace("%changelog\n", "%changelog\n" + entry, 1)


# ---- The check ---------------------------------------------------------------------------

class Outcome:
    def __init__(self, result="unchanged"):
        self.result = result
        self.tag = None
        self.issue = None      # (title, body)
        self.notes = []
        self.writes = {}       # path -> data, only filled for a change


def cross_check(src, commit, sums, version):
    """Compare our upstream commit, checksums and version with the AUR:
    (status, detail, the AUR's version or None)."""
    try:
        rpc_version, pkgbuild = src.aur()
    except (OSError, ValueError, KeyError) as e:
        return "unreachable", "AUR not usable: %s" % e, None
    try:
        aur = map_pkgbuild(pkgbuild)
    except Unmappable as e:
        return "other-upstream", str(e), rpc_version
    if rpc_version.rsplit("-", 1)[0] != aur["pkgver"]:
        return "unreachable", "AUR RPC says %s but the PKGBUILD says %s" % (rpc_version, aur["pkgver"]), None
    if aur["fonts"] == sums:
        if aur["pkgver"] != version:
            return "mismatch", "same fonts, but the AUR calls them %s and the fonts say %s" % (
                aur["pkgver"], version), rpc_version
        return "match", "AUR %s pins the same fonts" % rpc_version, rpc_version
    if aur["commit"] == commit:
        return "mismatch", "AUR %s pins the same commit %s, but with different checksums" % (
            rpc_version, commit), rpc_version
    try:
        relation = src.compare(aur["commit"], commit)
    except (OSError, ValueError, KeyError) as e:
        return "unreachable", "cannot compare commits: %s" % e, rpc_version
    if relation == "ahead":
        return "behind", "AUR %s pins the older commit %s" % (rpc_version, aur["commit"]), rpc_version
    return "mismatch", "AUR %s pins commit %s, which is %s relative to ours (%s)" % (
        rpc_version, aur["commit"], relation, commit), rpc_version


def issue(title, detail, state):
    body = "%s\n\nRecorded state:\n\n``````json\n%s``````\n" % (detail[:4000], dump(state)[:4000])
    return title, body


def check(src, root, today):
    """Decide what to do. Returns an Outcome holding the files to write; writes nothing itself."""
    state = json.loads(read(root, STATE))
    out = Outcome()
    try:
        head = src.head()
    except Unmappable as e:
        out.result, out.issue = "blocked", issue("Watch: upstream change cannot be released", str(e), state)
        return out

    if head["commit"] == state["upstream"]["commit"]:
        status, detail, aur_version = cross_check(src, state["upstream"]["commit"], state["fonts"], state["version"])
        out.notes.append("no new upstream commit; AUR cross-check: %s (%s)" % (status, detail))
        recorded = state["aur"]["status"]
        if status in ("mismatch", "other-upstream"):
            out.issue = issue("Watch: AUR cross-check failed (%s)" % status, detail, state)
        elif status == "match" and recorded != CROSS_CHECKED:
            state["aur"] = {"status": CROSS_CHECKED, "version": aur_version}
            out.result, out.writes[STATE] = "state-only", dump(state)
        elif status in ("behind", "unreachable") and recorded != CROSS_CHECKED:
            since = datetime.date.fromisoformat(state["aur"]["since"])
            if (today - since).days >= STALE_DAYS:
                out.issue = issue("Watch: still not cross-checked against the AUR",
                                  "Not cross-checked since %s. Latest result: %s" % (since, detail), state)
        return out

    try:
        files = {name: src.fetch(head["commit"], name) for name in FONTS}
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
        detail = "Upstream commit %s (%s): a font is missing (%s)" % (head["commit"], head["message"], e.url)
        out.result, out.issue = "blocked", issue("Watch: upstream change cannot be released", detail, state)
        return out
    sums = {FONTS[name]: sha256(data) for name, data in files.items()}
    if sums == state["fonts"]:
        state["upstream"] = head
        out.result, out.writes[STATE] = "state-only", dump(state)
        out.notes.append("upstream commit %s has the same fonts as the recorded state" % head["commit"])
        return out

    try:
        versions = {nerd_fonts_version(data) for data in files.values()}
        if len(versions) != 1:
            raise Unmappable("the fonts disagree on the Nerd Fonts version: %s" % ", ".join(sorted(versions)))
        version = versions.pop()
        if version_key(version) < version_key(state["version"]):
            raise Unmappable("version %s is older than the released %s" % (version, state["version"]))
    except Unmappable as e:
        detail = "Upstream commit %s (%s): %s" % (head["commit"], head["message"], e)
        out.result, out.issue = "blocked", issue("Watch: upstream change cannot be released", detail, state)
        return out

    status, detail, aur_version = cross_check(src, head["commit"], sums, version)
    out.notes.append("AUR cross-check: %s (%s)" % (status, detail))
    if status == "mismatch":
        out.result = "blocked"
        out.issue = issue("Watch: AUR cross-check mismatch, not released",
                          "Upstream commit %s (%s): %s" % (head["commit"], head["message"], detail), state)
        return out
    if status == "other-upstream":
        out.issue = issue("Watch: AUR cross-check failed (other-upstream)", detail, state)

    release = state["release"] + 1 if version == state["version"] else 1
    if status == "match":
        aur = {"status": CROSS_CHECKED, "version": aur_version}
    else:
        aur = {"status": NOT_YET, "since": today.isoformat()}
    state.update(upstream=head, version=version, release=release, fonts=dict(sorted(sums.items())), aur=aur)
    for name, data in files.items():
        out.writes["fonts/" + FONTS[name]] = data
    try:
        out.writes["fonts/MesloLGS-NF-License.txt"] = src.fetch(head["commit"], LICENSE_FILE)
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
    out.writes[SPEC] = update_spec(read(root, SPEC), version, release, head["commit"], today)
    out.writes[STATE] = dump(state)
    out.result, out.tag = "release", "v%s-%d" % (version, release)
    return out


def verify(root):
    state = json.loads(read(root, STATE))
    spec = read(root, SPEC)
    errors = []
    for name, checksum in state["fonts"].items():
        data = read(root, "fonts/" + name, "rb")
        if sha256(data) != checksum:
            errors.append("fonts/%s does not match %s" % (name, STATE))
        try:
            if nerd_fonts_version(data) != state["version"]:
                errors.append("fonts/%s is not Nerd Fonts %s" % (name, state["version"]))
        except Unmappable as e:
            errors.append("fonts/%s: %s" % (name, e))
    for pattern, want in ((r"%global commit (\S+)", state["upstream"]["commit"]),
                          (r"Version:\s+(\S+)", state["version"]),
                          (r"Release:\s+(\d+)", str(state["release"]))):
        m = re.search("(?m)^" + pattern, spec)
        if not m or m.group(1) != want:
            errors.append("spec %r is %r, %s says %r" % (pattern, m and m.group(1), STATE, want))
    for e in errors:
        print("error: " + e, file=sys.stderr)
    if not errors:
        print("ok: fonts, spec and %s agree on %s-%d" % (STATE, state["version"], state["release"]))
    return 1 if errors else 0


def emit(**outputs):
    for key, value in outputs.items():
        print("%s=%s" % (key, value))
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                f.write("%s=%s\n" % (key, value))


def run_check(src, root, today, dry_run=False, issue_file=None):
    out = check(src, root, today)
    for note in out.notes:
        print(note)
    for path, data in sorted(out.writes.items()):
        print("%s %s" % ("would write" if dry_run else "write", path))
        if not dry_run:
            write(root, path, data)
    if out.issue:
        print("issue: %s\n%s" % out.issue)
        if issue_file and not dry_run:
            with open(issue_file, "w") as f:
                f.write(out.issue[1])
    emit(result=out.result, tag=out.tag or "", issue=str(bool(out.issue)).lower(),
         issue_title=out.issue[0] if out.issue else "")
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("check", help="look for a new upstream commit and adopt it")
    p.add_argument("--dry-run", action="store_true", help="show what would happen, write nothing")
    p.add_argument("--issue-file", help="write the issue text here")
    p.add_argument("--root", default=ROOT, help="the repository to work on (default: this one)")
    p = sub.add_parser("verify", help="check fonts, spec and state")
    p.add_argument("--root", default=ROOT)
    args = parser.parse_args()
    if args.command == "verify":
        return verify(args.root)
    today = datetime.datetime.now(datetime.timezone.utc).date()
    run_check(Live(), args.root, today, args.dry_run, args.issue_file)
    return 0


if __name__ == "__main__":
    sys.exit(main())
