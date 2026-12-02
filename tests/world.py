"""A fake upstream and AUR for the watch tests and tests/run-scenarios.py."""

import copy
import importlib.util
import os
import struct
import tempfile
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
_spec = importlib.util.spec_from_file_location("watch", os.path.join(REPO, "scripts", "watch.py"))
watch = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(watch)

OLD, NEW = "a" * 40, "b" * 40
AUR_OTHER = "c" * 40


def make_font(nf_version, salt=""):
    """The smallest TrueType file with a name table holding a Nerd Fonts version string."""
    text = ("Version 1.210;Nerd Fonts " + nf_version).encode("utf-16-be")
    name = struct.pack(">HHH", 0, 1, 18) + struct.pack(">HHHHHH", 3, 1, 0x409, 5, len(text), 0) + text
    header = struct.pack(">4sHHHH", b"\0\1\0\0", 1, 16, 0, 0)
    return header + struct.pack(">4sIII", b"name", 0, 28, len(name)) + name + salt.encode()


def fonts(nf_version, salt=""):
    return {name: make_font(nf_version, salt + name) for name in watch.FONTS}


def sums(files):
    return {watch.FONTS[n]: watch.sha256(d) for n, d in files.items()}


def pkgbuild(commit, pkgver, files, base=watch.UPSTREAM):
    names = [n.replace(" ", "%20") for n in watch.FONTS]
    source = "\n".join('        "%s::%s/raw/$_commit/%s"' % (watch.FONTS[n][:-4] + "-$pkgver.ttf", base, q)
                       for n, q in zip(watch.FONTS, names))
    checks = "\n".join("        '%s'" % watch.sha256(files[n]) for n in watch.FONTS)
    return ("pkgname=%s\n_commit='%s'\npkgver=%s\npkgrel=1\nsource=(\n%s\n)\nsha256sums=(\n%s\n)\n"
            % (watch.PKGNAME, commit, pkgver, source.strip(), checks.strip()))


class World:
    def __init__(self, commit, files, aur=None, relation="ahead", message="update MesloLGS NF"):
        self.files = files
        self.head_ = {"commit": commit, "date": "2026-01-01T00:00:00Z", "message": message}
        self.aur_ = aur            # (rpc version, PKGBUILD text) or an exception
        self.relation = relation

    def head(self):
        return self.head_

    def fetch(self, commit, name):
        assert commit == self.head_["commit"]
        return self.files.get(name, b"licence text")

    def aur(self):
        if isinstance(self.aur_, Exception):
            raise self.aur_
        return self.aur_

    def compare(self, base, head):
        return self.relation


def state(aur="cross-checked", since="2026-11-01", version="2.3.3", release=1):
    files = fonts(version)
    return {
        "upstream": {"commit": OLD, "date": "2025-01-01T00:00:00Z", "message": "update MesloLGS NF to v" + version},
        "version": version, "release": release, "fonts": dict(sorted(sums(files).items())),
        "aur": {"status": aur, "version": version + "-1"} if aur == "cross-checked"
        else {"status": "not yet cross-checked", "since": since},
    }


def aur_for(commit, version, files):
    return (version + "-1", pkgbuild(commit, version, files))


def scenarios():
    """name -> (recorded state, world). Today in all of them is 2026-12-02."""
    old, new, newer = fonts("2.3.3"), fonts("2.4.0"), fonts("2.4.0", "x")
    cases = {}
    cases["no change"] = (state(), World(OLD, old, aur_for(OLD, "2.3.3", old)))
    cases["new upstream commit, AUR behind"] = (state(), World(NEW, new, aur_for(OLD, "2.3.3", old)))
    cases["new upstream commit, AUR already there"] = (state(), World(NEW, new, aur_for(NEW, "2.4.0", new)))
    cases["new commit, same version"] = (state(), World(NEW, fonts("2.3.3", "fix"), aur_for(OLD, "2.3.3", old)))
    cases["mismatch: AUR same commit, other checksums"] = (state(), World(NEW, new, aur_for(NEW, "2.4.0", newer)))
    cases["AUR other upstream, no new commit"] = (state(), World(OLD, old, (
        "2.3.3-1", pkgbuild(OLD, "2.3.3", old, base="https://example.org/other"))))
    cases["AUR other upstream, new commit"] = (state(), World(NEW, new, (
        "2.4.0-1", pkgbuild(NEW, "2.4.0", new, base="https://example.org/other"))))
    cases["AUR now matches, was not yet cross-checked"] = (state("not yet"), World(OLD, old, aur_for(OLD, "2.3.3", old)))
    cases["AUR still behind after 40 days"] = (state("not yet", since="2026-10-20"), World(
        OLD, old, aur_for(AUR_OTHER, "2.2.0", fonts("2.2.0")), relation="ahead"))
    cases["AUR unreachable, new commit"] = (state(), World(NEW, new, OSError("connection refused")))
    cases["new commit without font changes"] = (state(), World(NEW, old, aur_for(OLD, "2.3.3", old)))
    cases["older version upstream"] = (state(version="2.4.0"), World(NEW, fonts("2.3.3"), None))
    cases["no version in the fonts"] = (state(), World(NEW, {n: b"\0\1\0\0\0\0" for n in watch.FONTS}, None))
    return cases


def make_root(st):
    """A scratch copy of the repository files the check reads and writes."""
    root = tempfile.mkdtemp(prefix="watch-")
    os.mkdir(os.path.join(root, "fonts"))
    shutil.copy(os.path.join(REPO, watch.SPEC), root)
    watch.write(root, watch.STATE, watch.dump(st))
    for name, data in fonts(st["version"]).items():
        watch.write(root, "fonts/" + watch.FONTS[name], data)
    return root
