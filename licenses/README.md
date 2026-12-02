# Licences of the MesloLGS NF fonts

MesloLGS NF is Meslo LG S patched with the glyph sets of Nerd Fonts 2.3.3. The fonts contain glyphs
from every set below (checked against the font's character map). Each set keeps the licence of its
source; the texts are in this directory and are installed with the package.

| Part                                   | Licence (SPDX) | Text                                  | Source                                                      |
| -------------------------------------- | -------------- | ------------------------------------- | ----------------------------------------------------------- |
| Meslo LG S (base font)                 | Apache-2.0     | `../fonts/MesloLGS-NF-License.txt`    | https://github.com/andreberg/Meslo-Font                     |
| Bitstream Vera and Arev (Meslo derives from them via Apple's Menlo) | Bitstream-Vera | `BitstreamVera-LICENSE.txt` | https://www.gnome.org/fonts/                |
| Nerd Fonts (patcher, original glyphs)  | MIT            | `NerdFonts-LICENSE.txt`               | https://github.com/ryanoasis/nerd-fonts (v2.3.3)            |
| Seti-UI and custom glyphs              | MIT            | `SetiUI-LICENSE.txt`                  | https://github.com/jesseweed/seti-ui                        |
| Devicons                               | MIT            | `Devicons-LICENSE.txt`                | https://github.com/vorillaz/devicons                        |
| Font Awesome 4 (font)                  | OFL-1.1        | `FontAwesome-LICENSE.txt`             | https://github.com/FortAwesome/Font-Awesome                 |
| Font Awesome Extension                 | MIT            | `FontAwesomeExtension-LICENSE.txt`    | https://github.com/AndreLZGava/font-awesome-extension       |
| Material Design Icons (font)           | Apache-2.0     | `MaterialDesignIcons-LICENSE.txt`     | https://github.com/Templarian/MaterialDesign                |
| Weather Icons (font)                   | OFL-1.1        | `WeatherIcons-OFL.txt`                | https://github.com/erikflowers/weather-icons                |
| Octicons                               | MIT            | `Octicons-LICENSE.txt`                | https://github.com/primer/octicons                          |
| Font Logos                             | Unlicense      | `FontLogos-LICENSE.txt`               | https://github.com/lukas-w/font-logos                       |
| Pomicons                               | OFL-1.1        | `Pomicons-LICENSE.txt`                | https://github.com/gabrielelana/pomicons                    |
| Powerline Symbols                      | MIT            | `PowerlineSymbols-LICENSE.txt`        | https://github.com/powerline/powerline                      |
| Powerline Extra Symbols                | MIT            | `PowerlineExtraSymbols-LICENSE.txt`   | https://github.com/ryanoasis/powerline-extra-symbols        |
| IEC Power Symbols                      | MIT            | `IECPowerSymbols-LICENSE.txt`         | https://github.com/jloughry/Unicode                         |
| Codicons                               | CC-BY-4.0      | `Codicons-LICENSE.txt`                | https://github.com/microsoft/vscode-codicons                |

Combined: `Apache-2.0 AND Bitstream-Vera AND CC-BY-4.0 AND MIT AND OFL-1.1 AND Unlicense`.

The Nerd Fonts licence files for Codicons, Font Awesome, Material Design Icons, Powerline Symbols
and Weather Icons are taken from the Nerd Fonts v2.3.3 tree, the others from the upstream projects
(Octicons: tag v4.4.0, the era of the 172 icon set Nerd Fonts 2.3.3 patches in).

## What the files say, and what was checked

- The fonts' name table (ID 0) names Apple Inc., Tavmjong Bah and Bitstream, Inc. as copyright holders:
  Meslo LG is derived from Apple's Menlo, which derives from Bitstream Vera and Arev. That is why
  `Bitstream-Vera` is part of the expression, and `BitstreamVera-LICENSE.txt` (the Bitstream Vera and
  Arev notices, from the Nerd Fonts v2.3.3 DejaVu licence file) is shipped.
- Nerd Fonts v2.3.3 `license-audit.md` is the list of the glyph set licences above. It lists Pomicons as
  CC BY-NC-ND 3.0 (with the author's consent given to Nerd Fonts). The Pomicons repository itself has
  been SIL OFL 1.1 since the author's commit `fedf571` of 2022-01-22, and the OFL text is what is shipped
  and declared. This is the one entry that rests on a later relicensing instead of the Nerd Fonts audit.
- Powerline Symbols is called "Free License" by the audit; the shipped text is the MIT licence text of
  the Nerd Fonts tree, so it is declared as MIT. Font Logos is declared as `Unlicense` (its text).
- `WeatherIcons-OFL.txt` is the file Nerd Fonts ships; it still has the unfilled template header of the OFL.
- `../LICENSE` holds the full Apache License 2.0 text.
