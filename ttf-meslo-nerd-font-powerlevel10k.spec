# Upstream commit of the fonts; kept in sync with state.json by scripts/watch.py
%global commit 145eb9fbc2f42ee408dacd9b22d8e6e0e553f83d
%global fontdir %{_datadir}/fonts/%{name}

Name:           ttf-meslo-nerd-font-powerlevel10k
Version:        2.3.3
Release:        1%{?dist}
Summary:        Meslo Nerd Font patched for Powerlevel10k

# Meslo LG S is Apache-2.0 and derives from Bitstream Vera; the Nerd Fonts glyph
# sets keep their own licences, see licenses/README.md for the breakdown.
License:        Apache-2.0 AND Bitstream-Vera AND CC-BY-4.0 AND MIT AND OFL-1.1 AND Unlicense
URL:            https://github.com/romkatv/powerlevel10k-media
Source0:        %{url}/raw/%{commit}/MesloLGS%%20NF%%20Regular.ttf#/MesloLGS-NF-Regular.ttf
Source1:        %{url}/raw/%{commit}/MesloLGS%%20NF%%20Bold.ttf#/MesloLGS-NF-Bold.ttf
Source2:        %{url}/raw/%{commit}/MesloLGS%%20NF%%20Italic.ttf#/MesloLGS-NF-Italic.ttf
Source3:        %{url}/raw/%{commit}/MesloLGS%%20NF%%20Bold%%20Italic.ttf#/MesloLGS-NF-Bold-Italic.ttf
Source4:        %{url}/raw/%{commit}/MesloLGS%%20NF%%20License.txt#/MesloLGS-NF-License.txt
Source5:        LICENSE
# Licences of the glyph sets patched in by Nerd Fonts
Source10:       README.md
Source11:       NerdFonts-LICENSE.txt
Source12:       SetiUI-LICENSE.txt
Source13:       Devicons-LICENSE.txt
Source14:       FontAwesome-LICENSE.txt
Source15:       FontAwesomeExtension-LICENSE.txt
Source16:       MaterialDesignIcons-LICENSE.txt
Source17:       WeatherIcons-OFL.txt
Source18:       Octicons-LICENSE.txt
Source19:       FontLogos-LICENSE.txt
Source20:       Pomicons-LICENSE.txt
Source21:       PowerlineSymbols-LICENSE.txt
Source22:       PowerlineExtraSymbols-LICENSE.txt
Source23:       IECPowerSymbols-LICENSE.txt
Source24:       Codicons-LICENSE.txt
Source25:       BitstreamVera-LICENSE.txt

BuildArch:      noarch
Requires:       fonts-filesystem
Provides:       nerd-fonts-meslo-p10k = %{version}-%{release}

%description
MesloLGS NF in Regular, Bold, Italic and Bold Italic: the Meslo LG S font
patched with Nerd Font glyphs, as recommended by the Powerlevel10k shell theme.
Same fonts and package name as the Arch User Repository package.

%prep
%setup -q -c -T
cp -p %{SOURCE4} %{SOURCE5} .
mkdir licenses
cp -p %{SOURCE10} %{SOURCE11} %{SOURCE12} %{SOURCE13} %{SOURCE14} %{SOURCE15} %{SOURCE16} %{SOURCE17} %{SOURCE18} %{SOURCE19} %{SOURCE20} %{SOURCE21} %{SOURCE22} %{SOURCE23} %{SOURCE24} %{SOURCE25} licenses/

%build

%install
install -d -m 0755 %{buildroot}%{fontdir}
install -p -m 0644 %{SOURCE0} %{SOURCE1} %{SOURCE2} %{SOURCE3} %{buildroot}%{fontdir}/

%files
%license LICENSE MesloLGS-NF-License.txt licenses
%dir %{fontdir}
%{fontdir}/MesloLGS-NF-*.ttf

%changelog
* Wed Dec 02 2026 Matthias Schabhüttl <63157170+mschabhuettl@users.noreply.github.com> - 2.3.3-1
- Initial package: MesloLGS NF 2.3.3 from upstream commit 145eb9fbc2f4
