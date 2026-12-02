import datetime
import json
import os
import shutil
import unittest

import world
from world import watch

TODAY = datetime.date(2026, 12, 2)
HERE = os.path.dirname(os.path.abspath(__file__))


def run(case):
    """Run one scenario in a scratch repository: (outcome, files, state before, state after)."""
    st, w = world.scenarios()[case]
    root = world.make_root(st)
    try:
        out = watch.run_check(w, root, TODAY)
        after = json.loads(watch.read(root, watch.STATE))
        spec = watch.read(root, watch.SPEC)
        changed = {n for n in watch.FONTS.values()
                   if watch.read(root, "fonts/" + n, "rb") != world.fonts(st["version"])[
                       {v: k for k, v in watch.FONTS.items()}[n]]}
        return out, st, after, spec, changed
    finally:
        shutil.rmtree(root)


class Scenarios(unittest.TestCase):
    def test_no_change(self):
        out, st, after, _, _ = run("no change")
        self.assertEqual((out.result, out.issue, after), ("unchanged", None, st))

    def test_new_commit_with_aur_behind_is_released(self):
        out, st, after, spec, changed = run("new upstream commit, AUR behind")
        self.assertEqual((out.result, out.tag, out.issue), ("release", "v2.4.0-1", None))
        self.assertEqual((after["version"], after["release"], after["upstream"]["commit"]), ("2.4.0", 1, world.NEW))
        self.assertEqual(after["aur"], {"status": "not yet cross-checked", "since": "2026-12-02"})
        self.assertEqual(changed, set(watch.FONTS.values()))
        self.assertIn("%global commit " + world.NEW, spec)
        self.assertIn("Version:        2.4.0", spec)
        self.assertRegex(spec, r"(?m)^Release:\s+1%\{\?dist\}")
        self.assertRegex(spec, r"%changelog\n\* Wed Dec 02 2026 Matthias Schabh\S+ <[^>]+> - 2\.4\.0-1\n")

    def test_new_commit_with_aur_match_is_cross_checked(self):
        out, _, after, _, _ = run("new upstream commit, AUR already there")
        self.assertEqual(out.result, "release")
        self.assertEqual(after["aur"], {"status": "cross-checked", "version": "2.4.0-1"})

    def test_same_version_bumps_release(self):
        out, _, after, spec, _ = run("new commit, same version")
        self.assertEqual((out.result, out.tag), ("release", "v2.3.3-2"))
        self.assertRegex(spec, r"(?m)^Release:\s+2%\{\?dist\}")

    def test_mismatch_blocks_and_changes_nothing(self):
        out, st, after, _, changed = run("mismatch: AUR same commit, other checksums")
        self.assertEqual(out.result, "blocked")
        self.assertIn("different checksums", out.issue[1])
        self.assertEqual((after, changed), (st, set()))

    def test_other_upstream_without_new_commit_is_issue_only(self):
        out, st, after, _, _ = run("AUR other upstream, no new commit")
        self.assertEqual(out.result, "unchanged")
        self.assertIn("other-upstream", out.issue[0])
        self.assertEqual(after, st)

    def test_other_upstream_with_new_commit_still_releases(self):
        out, _, after, _, _ = run("AUR other upstream, new commit")
        self.assertEqual(out.result, "release")
        self.assertIn("other-upstream", out.issue[0])
        self.assertEqual(after["aur"]["status"], "not yet cross-checked")

    def test_later_confirmation_is_state_only(self):
        out, _, after, _, changed = run("AUR now matches, was not yet cross-checked")
        self.assertEqual(out.result, "state-only")
        self.assertEqual(after["aur"], {"status": "cross-checked", "version": "2.3.3-1"})
        self.assertEqual(changed, set())

    def test_still_behind_after_30_days_opens_an_issue(self):
        out, _, _, _, _ = run("AUR still behind after 40 days")
        self.assertEqual(out.result, "unchanged")
        self.assertIn("still not cross-checked", out.issue[0])

    def test_unreachable_aur_does_not_stop_a_release(self):
        out, _, after, _, _ = run("AUR unreachable, new commit")
        self.assertEqual(out.result, "release")
        self.assertEqual(after["aur"]["status"], "not yet cross-checked")
        self.assertIsNone(out.issue)

    def test_new_commit_without_font_changes_only_records_the_commit(self):
        out, _, after, spec, changed = run("new commit without font changes")
        self.assertEqual((out.result, after["upstream"]["commit"], changed), ("state-only", world.NEW, set()))
        self.assertNotIn(world.NEW, spec)

    def test_older_version_is_blocked(self):
        out, st, after, _, _ = run("older version upstream")
        self.assertEqual(out.result, "blocked")
        self.assertIn("older", out.issue[1])
        self.assertEqual(after, st)

    def test_fonts_without_a_version_are_blocked(self):
        out, _, _, _, _ = run("no version in the fonts")
        self.assertEqual(out.result, "blocked")

    def test_dry_run_writes_nothing(self):
        st, w = world.scenarios()["new upstream commit, AUR behind"]
        root = world.make_root(st)
        try:
            out = watch.run_check(w, root, TODAY, dry_run=True)
            self.assertEqual(out.result, "release")
            self.assertEqual(json.loads(watch.read(root, watch.STATE)), st)
        finally:
            shutil.rmtree(root)


class Parsing(unittest.TestCase):
    def test_version_of_the_shipped_fonts(self):
        for name in watch.FONTS.values():
            self.assertEqual(watch.nerd_fonts_version(watch.read(world.REPO, "fonts/" + name, "rb")),
                             json.loads(watch.read(world.REPO, watch.STATE))["version"])

    def test_current_aur_pkgbuild(self):
        new = watch.map_pkgbuild(watch.read(HERE, "fixtures/PKGBUILD"))
        self.assertEqual((new["pkgver"], new["commit"]), ("2.3.3", "145eb9fbc2f42ee408dacd9b22d8e6e0e553f83d"))
        self.assertEqual(new["fonts"]["MesloLGS-NF-Bold-Italic.ttf"],
                         "56b4131adecec052c4b324efb818dd326d586dbc316fc68f98f1cae2eb8d1220")

    def assertUnmappable(self, text):
        with self.assertRaises(watch.Unmappable):
            watch.map_pkgbuild(text)

    def test_unmappable_pkgbuilds(self):
        good = watch.read(HERE, "fixtures/PKGBUILD")
        self.assertUnmappable(good.replace("powerlevel10k-media/raw", "other-repo/raw", 1))
        self.assertUnmappable(good.replace("MesloLGS%20NF%20Bold.ttf", "Other.ttf"))
        self.assertUnmappable(good.replace("_commit='145eb9fbc2f42ee408dacd9b22d8e6e0e553f83d'", "_commit='main'"))
        self.assertUnmappable(good.replace("pkgrel=1\n", "pkgrel=1\nsource=()\n"))
        self.assertUnmappable(good.replace("sha256sums=(", "sha256sums=('00'\n"))

    def test_pkgbuild_is_not_executed(self):
        good = watch.read(HERE, "fixtures/PKGBUILD")
        marker = os.path.join(HERE, "executed")
        with self.assertRaises(watch.Unmappable):
            watch.map_pkgbuild(good.replace("pkgver=2.3.3", "pkgver=$(touch %s)" % marker).replace("$pkgver.ttf", "x.ttf"))
        self.assertFalse(os.path.exists(marker))


class Verify(unittest.TestCase):
    def test_shipped_repository_agrees_with_itself(self):
        self.assertEqual(watch.verify(world.REPO), 0)

    def test_detects_a_tampered_font(self):
        st, _ = world.scenarios()["no change"]
        root = world.make_root(st)
        try:
            watch.write(root, "fonts/MesloLGS-NF-Bold.ttf", b"changed")
            self.assertEqual(watch.verify(root), 1)
        finally:
            shutil.rmtree(root)


if __name__ == "__main__":
    unittest.main()
