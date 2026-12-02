# ttf-meslo-nerd-font-powerlevel10k for Fedora

MesloLGS NF for Powerlevel10k as a Fedora RPM, with the same name as the AUR package
[`ttf-meslo-nerd-font-powerlevel10k`](https://aur.archlinux.org/packages/ttf-meslo-nerd-font-powerlevel10k), built in [COPR](https://copr.fedorainfracloud.org/coprs/mschabhuettl/ttf-meslo-nerd-font-powerlevel10k/).

It installs the four MesloLGS NF fonts (Regular, Bold, Italic, Bold Italic): Meslo LG S patched with
Nerd Font glyphs, the font recommended by [Powerlevel10k](https://github.com/romkatv/powerlevel10k).
The fonts come unchanged from [romkatv/powerlevel10k-media](https://github.com/romkatv/powerlevel10k-media)
and are cross-checked against the AUR package.

The package is `noarch` and is built for all current Fedora releases and rawhide on x86_64 and
aarch64, including Fedora Asahi Remix on Apple silicon Macs.

## Install

```sh
sudo dnf copr enable mschabhuettl/ttf-meslo-nerd-font-powerlevel10k
sudo dnf install ttf-meslo-nerd-font-powerlevel10k
```

The fonts land in `/usr/share/fonts/ttf-meslo-nerd-font-powerlevel10k/`. Check with:

```sh
fc-list | grep 'MesloLGS NF'
```

The package also provides `nerd-fonts-meslo-p10k`, like the AUR package.

## Update

New versions arrive with the normal system update:

```sh
sudo dnf upgrade
```

## Remove

```sh
sudo dnf remove ttf-meslo-nerd-font-powerlevel10k
sudo dnf copr disable mschabhuettl/ttf-meslo-nerd-font-powerlevel10k
```

## Use the font for Powerlevel10k

Set the font of your terminal to **MesloLGS NF**, then restart the terminal and run `p10k configure`
if the wizard does not start on its own. For example:

- GNOME Terminal: Preferences, your profile, Custom font, `MesloLGS NF Regular`.
- Ptyxis (Fedora Workstation default): Preferences, Appearance, Font.
- Konsole: Settings, Edit Current Profile, Appearance, Font.
- Visual Studio Code: `"terminal.integrated.fontFamily": "MesloLGS NF"`.
- Alacritty, kitty, foot and other terminals with a config file: font family `MesloLGS NF`.

See the [Powerlevel10k font documentation](https://github.com/romkatv/powerlevel10k#fonts) for more
terminals.

## How the upstream watch works

Source of truth is [romkatv/powerlevel10k-media](https://github.com/romkatv/powerlevel10k-media). The
AUR package is only a cross-check. [`state.json`](state.json) records the upstream commit, the font
checksums (computed here), the version, the release and the cross-check status.

The [watch](.github/workflows/watch.yml) workflow runs daily and on demand. It looks for the newest
upstream commit that changes one of the four `MesloLGS NF *.ttf` files. If there is one, it downloads
the fonts from that commit, computes SHA-256, derives the version, updates the spec and `state.json`,
builds, lints and installs the package, commits, tags `v<version>-<release>` and submits the COPR build.

- **Version**: the Nerd Fonts patcher version in the fonts' own version string (name ID 5, for example
  `Version 1.210;Nerd Fonts 2.3.3` gives `2.3.3`), which is the version the AUR uses as `pkgver`. The
  four fonts must agree, and a lower version than the released one is never released. With an equal
  version and a new commit, `Release` is raised by one.
- **AUR cross-check** (RPC v5 and the PKGBUILD from cgit, parsed as text, never executed):
  same checksums: recorded as `cross-checked`. AUR still on an older upstream commit: released anyway
  and recorded as `not yet cross-checked`; a later run confirms it, or opens an issue after 30 days.
  Same files with different checksums or version: no release, an issue. AUR taking its sources from
  somewhere else: an issue only. AUR unreachable: treated like "behind".
- **Failures** (blocked release, failed test, push or COPR build): an issue is opened, once per title.

GitHub disables scheduled workflows in public repositories after 60 days without repository
activity. To keep the daily run alive without placeholder commits, every run re-enables its own
workflow through the REST API (`PUT /repos/{owner}/{repo}/actions/workflows/watch.yml/enable`),
which needs the `actions: write` permission. If the schedule was disabled anyway, enable it again
with `gh workflow enable watch.yml`.

## Build locally

You need `podman` (or `docker` with `CONTAINER=docker`) and `make`. Everything else runs in a
`fedora:latest` container.

```sh
make srpm        # source RPM in dist/
make rpm         # source and binary RPM in dist/
make lint        # build and run rpmlint
make test        # install in a clean container and check fc-list
make check       # lint and test
make copr-test   # install from COPR in a clean container and check fc-list
```

Other checks:

```sh
python3 -m unittest discover -s tests   # watch script tests
python3 scripts/watch.py verify         # fonts, spec and state.json agree
python3 scripts/watch.py check --dry-run  # what the watch would do now, writes nothing
python3 tests/run-scenarios.py          # the watch against fake upstream and AUR scenarios
```

COPR builds use the SCM source with the `make_srpm` method ([`.copr/Makefile`](.copr/Makefile)), so
this repository is the single source of the package. The [COPR build](.github/workflows/copr.yml)
workflow runs on `v*` tags, on demand and after the watch adopted a new version. It creates the
COPR project if needed, keeps its chroots at all current Fedora releases plus rawhide (x86_64 and
aarch64) and then installs the package from COPR on both architectures. It needs the repository
secret `COPR_CONFIG` with the contents of a `~/.config/copr` file from
<https://copr.fedorainfracloud.org/api/>.

## Licence

The package is licensed `Apache-2.0 AND Bitstream-Vera AND CC-BY-4.0 AND MIT AND OFL-1.1 AND Unlicense`. The base font
Meslo LG S is Copyright 2009, 2010, 2013 André Berg and licensed under the Apache License, Version 2.0
(see [`fonts/MesloLGS-NF-License.txt`](fonts/MesloLGS-NF-License.txt)). The Nerd Fonts glyph sets
patched into it keep their own licences; [`licenses/`](licenses/README.md) lists each set with its
licence text. The packaging in this repository is licensed under the Apache License, Version 2.0
([`LICENSE`](LICENSE)). All of these files are installed with the package.
