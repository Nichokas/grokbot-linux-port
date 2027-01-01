# grokbot-linux-port.spec — Fedora/COPR packaging (repack variant)
#
# Mirrors aur/grokbot-linux-port-bin: the payload is the prebuilt Linux
# tarball published on GitHub Releases by .github/workflows/auto-update.yml,
# itself repacked verbatim from xAI's official Linux .deb by
# scripts/repack-deb.sh. scripts/update-spec.sh keeps Version/Release and
# the sha256 in sync with each release (and bumps Release on rebuild
# resyncs), the same way scripts/update-aur.sh maintains the AUR PKGBUILD.
#
# COPR builds this via the "rpkg" source method: it clones the repo and runs
# `rpkg srpm`, which expects this spec at the repository root.

Name:           grokbot-linux-port
Version:        1.17.1
Release:        1%{?dist}
Summary:        Grok Bot desktop agent (repacked from the official Linux .deb)

# Upstream EULA lives inside resources/app.asar; see the installed LICENSE.
License:        Proprietary
URL:            https://github.com/Nichokas/grokbot-linux-port
Source0:        %{url}/releases/download/v%{version}/Grok_Bot_%{version}_linux_x64.tar.gz
Source1:        %{url}/releases/download/v%{version}/Grok_Bot_%{version}_linux_arm64.tar.gz

# The tarball is produced by CI for both linux-x64 and linux-arm64 (see the
# build matrix in auto-update.yml) and carries prebuilt ELF binaries for the
# matching arch. The SRPM carries BOTH tarballs in Source0/Source1; each
# chroot's %setup extracts only the matching one based on _target_arch. This
# way a single `rpkg srpm` produces an SRPM that COPR can fan out across its
# x86_64/aarch64 chroots without each needing to resolve the other arch's URL.
# No ExclusiveArch: the package is arch-dependent on purpose, but it must be
# buildable on whichever arch the chroot is.
%global debug_package %{nil}

# Payload dir, selected per build arch. Single source of truth for the tarball
# directory name so %prep and %install cannot disagree about the working dir.
%ifarch aarch64
%global payload_dir Grok_Bot_%{version}_linux_arm64
%else
%global payload_dir Grok_Bot_%{version}_linux_x64
%endif

BuildRequires:  coreutils
BuildRequires:  findutils
BuildRequires:  tar

# Runtime libraries for Electron 42 (names translated from the official
# .deb's Depends list).
Requires:       alsa-lib
Requires:       at-spi2-core
Requires:       cairo
Requires:       expat
Requires:       gtk3
Requires:       hicolor-icon-theme
Requires:       libdrm
Requires:       libsecret
Requires:       libXcomposite
Requires:       libXdamage
Requires:       libXfixes
Requires:       libXrandr
Requires:       libXScrnSaver
Requires:       libXtst
Requires:       libxkbcommon
Requires:       mesa-libEGL
Requires:       mesa-libGL
Requires:       mesa-libgbm
Requires:       nss
Requires:       pango

Provides:       grok-bot = %{version}-%{release}
Provides:       grokbot = %{version}-%{release}

%description
Grok Bot desktop agent for Linux, repacked verbatim from xAI's official
Linux .deb. The payload installs under /opt with its bundled Electron
runtime; this package adds the /usr integration (desktop entry, hicolor
icons, /usr/bin symlinks) that the .deb's own layout provides.

%prep
# Refuse arches that carry no tarball: packaging the x64 payload under an
# e.g. ppc64le RPM would dlopen-fail at runtime.
%ifnarch x86_64 aarch64
echo "error: grokbot-linux-port has no payload for %{_target_cpu}" >&2
exit 1
%endif
# Source0 is x64, Source1 is arm64; each build extracts only its matching
# tarball. %ifarch tests the chroot's real build arch; the setup macro's
# per-source unpack flags proved unreliable across rpm versions (rpm 6
# unpacks Source0 alongside -b 1), so the extraction is spelled out.
# The sha256 line re-verifies the bytes so a re-uploaded release asset
# fails the build instead of shipping changed bytes under the same NVR.
%ifarch aarch64
rm -rf %{payload_dir}
tar -xf %{SOURCE1}
echo "9d7539d9db485d2f2880b8295eafeb8222d379ab13846528de3e3d676d5e9c71  %{_sourcedir}/Grok_Bot_1.17.1_linux_arm64.tar.gz" | sha256sum -c -
cd %{payload_dir}
%else
rm -rf %{payload_dir}
tar -xf %{SOURCE0}
echo "7c543db14ea5e1efd4b522427ba03c2f2d72f92013d82d04f3c0db5b503af21c  %{_sourcedir}/Grok_Bot_1.17.1_linux_x64.tar.gz" | sha256sum -c -
cd %{payload_dir}
%endif

%install
# Each scriptlet starts fresh in the builddir, so %prep's cd does not carry
# over. Without re-entering the payload dir, `cp -a .` copies the builddir
# (which contains BUILDROOT) into itself. %files resolves -f and %license
# relative to the builddir, so keep those two artifacts there.
builddir="$(pwd)"
cd %{payload_dir}

install -dm755 %{buildroot}/opt/%{name} \
               %{buildroot}%{_bindir} \
               %{buildroot}%{_datadir}/applications \
               %{buildroot}%{_licensedir}/%{name}

cp -a payload/. %{buildroot}/opt/%{name}/
chmod +x %{buildroot}/opt/%{name}/grok-bot

ln -s /opt/%{name}/grok-bot %{buildroot}%{_bindir}/grok-bot
ln -s /opt/%{name}/grok-bot %{buildroot}%{_bindir}/grokbot

cat > %{buildroot}%{_datadir}/applications/grok-bot.desktop <<'DESKTOP'
[Desktop Entry]
Name=Grok Bot
GenericName=Grok Bot
Comment=Grok Bot desktop agent
Exec=/opt/grokbot-linux-port/grok-bot %U
Icon=grok-bot
Type=Application
Categories=Utility;Development;
StartupWMClass=grok-bot
MimeType=x-scheme-handler/grokbot;x-scheme-handler/sand;
Terminal=false
DESKTOP

# The desktop entry anchors the -f filelist (a filelist must carry at least
# one entry); the icon lines join it below.
echo "%{_datadir}/applications/grok-bot.desktop" > "${builddir}/extra.filelist"

# The tarball ships the full hicolor tree (16..512) repacked from the .deb's
# /usr/share/icons, so the icon hunt/asar-extraction this spec used to carry
# is gone: copy the tree wholesale and list every size it contains. The
# tarball's hicolor/ IS the icons/hicolor subtree, hence the icons/ prefix
# added on install.
for png in hicolor/*/apps/grok-bot.png; do
  install -Dm644 "${png}" "%{buildroot}%{_datadir}/icons/${png}"
  echo "%{_datadir}/icons/${png}" >> "${builddir}/extra.filelist"
done
test -s "${builddir}/extra.filelist" \
  || { echo "error: tarball carries no hicolor icons" >&2; exit 1; }

# Upstream EULA lives inside app.asar; ship a pointer file as the license.
cat > "${builddir}/LICENSE" <<'LICENSE'
Grok Bot is proprietary software. This package repacks the official
Linux .deb published by xAI (resolved via downloads.cursor.com) into the
tarball at https://github.com/Nichokas/grokbot-linux-port/releases.
See upstream terms at https://grok.com and inside resources/app.asar.
LICENSE

# Chromium's user namespace sandbox needs setuid when kernel.unprivileged_
# userns_clone is off; the wrapper falls back to --no-sandbox otherwise.
# repack-deb.sh already bakes 4755 into the tarball; this guards a payload
# that arrives without it.
if [ -f %{buildroot}/opt/%{name}/chrome-sandbox ]; then
  chmod 4755 %{buildroot}/opt/%{name}/chrome-sandbox
fi

%files -f extra.filelist
%license LICENSE
# chrome-sandbox is packaged with the 4755 mode set in %install (rpmbuild
# preserves buildroot file modes; no %defattr override in this spec).
/opt/%{name}/
%{_bindir}/grok-bot
%{_bindir}/grokbot

%changelog
* Fri Jan 01 2027 Nichokas <nichokas@users.noreply.github.com> - 1.17.1-1
- Sync with upstream release v1.17.1 (x64 sha256 7c543db14ea5e1efd4b522427ba03c2f2d72f92013d82d04f3c0db5b503af21c) (arm64 sha256 9d7539d9db485d2f2880b8295eafeb8222d379ab13846528de3e3d676d5e9c71).

* Wed Dec 30 2026 Nichokas <nichokas@users.noreply.github.com> - 1.17.0-1
- Sync with upstream release v1.17.0 (x64 sha256 9c3a21cb4720ac67a7ac26e54fdb46cebc060bf47601807bf11ba38589ddac0e) (arm64 sha256 1388c078ccfb7a875b85d3f665095d1717cfc771ba671bbf664a048176e8a8e6).

* Tue Dec 29 2026 Nichokas <nichokas@users.noreply.github.com> - 1.16.0-1
- Sync with upstream release v1.16.0 (x64 sha256 1acda65891c0fe3d122198f613b2a3a29e72929e4f82593461c96ab6bdc1c54d) (arm64 sha256 2ad4ef2768c0ca2d5fd082a54d13b15c73e472b6b8203624253bd1b817512e25).

* Sat Dec 26 2026 Nichokas <nichokas@users.noreply.github.com> - 1.15.1-1
- Sync with upstream release v1.15.1 (x64 sha256 15fb4434d0b75e73322797758c8434482c2bbe3e7d13b163d25353ab9f500703) (arm64 sha256 0bf34dd57e8f84cc5321da4fe499128ecb8d3754e606604a220a0381392fad28).

* Wed Dec 23 2026 Nichokas <nichokas@users.noreply.github.com> - 1.15.0-1
- Sync with upstream release v1.15.0 (x64 sha256 f87ce6d912dcbcd1f74b0e4605754398a17f85c0f01d122f078e754e224b1f4e) (arm64 sha256 d7c414fdce92838968a549f958a23cd065549d1bd1a48957e3041d72d9c333f0).

* Sun Dec 20 2026 Nichokas <nichokas@users.noreply.github.com> - 1.14.0-1
- Sync with upstream release v1.14.0 (x64 sha256 70f62ef259b34785f8a31502a5e4d26b761ff4e6f9d90517353a85203d99750a) (arm64 sha256 433aae1d6cec2eb5292d661f94f68ec714c0cef56da1c361156cd0c7cb7a28c5).

* Fri Dec 18 2026 Nichokas <nichokas@users.noreply.github.com> - 1.13.1-1
- Sync with upstream release v1.13.1 (x64 sha256 44f961a549d9b67862d122c6946af3ba8f12ae4bc1011cce26b257d83facd43b) (arm64 sha256 573946136e108b4ff53ae19deaf54461a9722c531b3e23ce63fe7937b91631bb).

* Thu Dec 17 2026 Nichokas <nichokas@users.noreply.github.com> - 1.12.1-1
- Sync with upstream release v1.12.1 (x64 sha256 b3b2f76285c9e7f2e6d5adc52fa3e40f5e09d546fa47996cda02e85f84e0540d) (arm64 sha256 29bdfe1587eaf3518cdaffb52a5223622f64629dd6e1b5dd5720478106958d58).

* Tue Dec 15 2026 Nichokas <nichokas@users.noreply.github.com> - 1.11.3-1
- Sync with upstream release v1.11.3 (x64 sha256 ff84ef5f61dac845a49e657c09042b6fb573e30327b923f0e5eb922fae9f1bbd) (arm64 sha256 da8a1c4d632c45f712978969ce77aac0b5d95441852cd67057f74e4d442a7a13).

* Fri Dec 11 2026 Nichokas <nichokas@users.noreply.github.com> - 1.11.1-1
- Sync with upstream release v1.11.1 (x64 sha256 7d2fd7a807fb68dd2a76b53f500a98dbbabfcd525c86483ac72310954e4ac760) (arm64 sha256 560133aba85f046f4aed1ac33c32a97af939bb9d7afa291cc4e6c0ee7a54f928).

* Thu Dec 10 2026 Nichokas <nichokas@users.noreply.github.com> - 1.10.2-1
- Sync with upstream release v1.10.2 (x64 sha256 33f0eba9b776056b150e6455e7e955296143172726cc105a403dff35b30495a9) (arm64 sha256 3273be90537ba7126419f63a1ddf7c6ae2c5a0cfd1c01869883901a11fccdc9d).

* Wed Dec 09 2026 Nichokas <nichokas@users.noreply.github.com> - 1.10.0-1
- Sync with upstream release v1.10.0 (x64 sha256 62e7c87539703e97dc59c166a770dc42dc3aebc5f2542aa001af2a6be69429c5) (arm64 sha256 ee28c2c83cfeb771b7fbe3c8a02319e1b19c5566946c83c600727ba2ab53de2e).

* Tue Dec 08 2026 Nichokas <nichokas@users.noreply.github.com> - 1.9.0-1
- Sync with upstream release v1.9.0 (x64 sha256 6fd30453aec94195b6e0813f9673faaa591b6ae65670060280e7c689c0db5b15) (arm64 sha256 7318b1675f04bfcef080ba7fbabd323f15527d197c58b8c472f76e05bb2fbadf).

* Fri Dec 04 2026 Nichokas <nichokas@users.noreply.github.com> - 1.7.0-1
- Sync with upstream release v1.7.0 (x64 sha256 a1611e7ee437959dc4b1bb69fb137d3a7f566dffb0e7e0db35565a3573c1c1b7) (arm64 sha256 7ee241e7067b375c7d6db9df667f2cf8d136e8b3946d7dfaabf78d80c6a558bb).

* Wed Dec 02 2026 Nichokas <nichokas@users.noreply.github.com> - 1.6.0-1
- Sync with upstream release v1.6.0 (x64 sha256 6125338830702ed62326652d3073c8e19e8da2931035836e10256287e5a5811e) (arm64 sha256 c252baa9b3ac8d229f96873c3cb9a630d300adb5c8dea35c17382fc4f4a4051d).

* Wed Nov 25 2026 Nichokas <nichokas@users.noreply.github.com> - 1.3.0-1
- Sync with upstream release v1.3.0 (x64 sha256 caabeebbec07c66106015ccad7dfe65db7d652e63b7b3014648270ce7321056c) (arm64 sha256 091a9d3faaeddd3a045d3bdffa320a94159c79f9fd984a68233b0e99073f8ed3).

* Wed Nov 18 2026 Nichokas <nichokas@users.noreply.github.com> - 1.2.3-1
- Sync with upstream release v1.2.3 (x64 sha256 3b4587c82766572c2b6e16963c4a9c5c6498ad391e51ad55196988586bb7a9ac) (arm64 sha256 d7bede3bd07c31932ccd1126998807127677b687f16d329ede07afe0c9875965).

* Tue Nov 17 2026 Nichokas <nichokas@users.noreply.github.com> - 1.2.0-1
- Sync with upstream release v1.2.0 (x64 sha256 338d0894d590b3649ea5b92ca2099cf171c3fd9255905c3070347a22e46806b4) (arm64 sha256 f897279e58e692b18fd5a1871a300b014429a8118bb6eb7a8ab6217c3b6ceff2).

* Sat Nov 14 2026 Nichokas <nichokas@users.noreply.github.com> - 1.1.0-1
- Sync with upstream release v1.1.0 (x64 sha256 9ace938bef10bf1e6446ecd868017e39ac86e7a5c2fa8fb425a5158fa42a8532) (arm64 sha256 d00d6381b886a967782f4f9cf7e98d3f9b1c267f94cc63f4e579f54a22c14fe7).

* Fri Nov 13 2026 Nichokas <nichokas@users.noreply.github.com> - 1.0.3-1
- Sync with upstream release v1.0.3 (x64 sha256 bd521b655e1b18b36a46b758331188f630258c018a5e2357785faf7624c55510) (arm64 sha256 558bd686c90303f5f4f2ca1b59153f83b618f3ba16dc2f105ba6f5b1b770619b).

* Thu Nov 12 2026 Nichokas <nichokas@users.noreply.github.com> - 1.0.1-1
- Sync with upstream release v1.0.1 (x64 sha256 ee13ec47763fa2065d7fc1008bbb9cbf2abc56b7d050cd8252157438a2a7b872) (arm64 sha256 23de30ae89d3044d71e348ba24662f8047b98b8129f9b0649b6fb09a287043b1).

* Wed Nov 11 2026 Nichokas <nichokas@users.noreply.github.com> - 0.79.4-1
- Sync with upstream release v0.79.4 (x64 sha256 eda2d6d90c814ddd29778e4b469b6893b5a6c2f461b29f88e0bfed0092c3d731) (arm64 sha256 866023cda648c4e38724c142d97a09bf6356853c5a4d8c8075a1c6817479904b).

* Sat Nov 07 2026 Nichokas <nichokas@users.noreply.github.com> - 0.79.3-1
- Sync with upstream release v0.79.3 (x64 sha256 1835f345165a6af913ccd3711a0bf84830861612cf75ac1f8a8027a8e3037e1d) (arm64 sha256 1d8dec2f0566187830356a99271fbe97561b9874e15acfa394cca1b22f4a7688).

* Fri Nov 06 2026 Nichokas <nichokas@users.noreply.github.com> - 0.79.2-1
- Sync with upstream release v0.79.2 (x64 sha256 5da74d9802c8bb766cf7d28403cb36b64fb92fe87e8db538723887a107d6b4b7) (arm64 sha256 bc1d759493377a2d363a14a4089da737b90d35f3232d3a75643c5329184ece35).

* Thu Nov 05 2026 Nichokas <nichokas@users.noreply.github.com> - 0.78.5-1
- Sync with upstream release v0.78.5 (x64 sha256 0d848361c1406006aa5064723635befaccb9dfa0aecef45722285275ae7cf88b) (arm64 sha256 ba6adae76191295efa38c8351142a4ca79c7317a81fd7eeab16fd1e795275a54).

* Wed Nov 04 2026 Nichokas <nichokas@users.noreply.github.com> - 0.78.4-1
- Sync with upstream release v0.78.4 (x64 sha256 af0f7b02417867986fc64e2ba05f3df01b9293de787a1e4f80498b6ad8be467f) (arm64 sha256 49079e2e3f52c8eabb9cd60a6e17a87e71ca8639baed88ac16c90312fcaf824d).

* Wed Oct 28 2026 Nichokas <nichokas@users.noreply.github.com> - 0.78.1-1
- Sync with upstream release v0.78.1 (x64 sha256 597907731db13bd3d898468a96df48da2f07663c04c790cc18f11a936297c5c3) (arm64 sha256 df5d7315228ed7d133cac8fe83fc60fae90c2778d6e12cda8348ce53f2d26de4).

* Tue Oct 27 2026 Nichokas <nichokas@users.noreply.github.com> - 0.77.0-1
- Sync with upstream release v0.77.0 (x64 sha256 96914e03c93ecfaa2822e4c873a4953ec32eced0296b302872fcd3fea61c1d05) (arm64 sha256 08e1a4fdebdd815b94e7fc437ebd984cefa9c24265cd8fb352b15663ca1a7d2b).

* Sun Oct 25 2026 Nichokas <nichokas@users.noreply.github.com> - 0.75.8-1
- Sync with upstream release v0.75.8 (x64 sha256 88d527ffccddfee5bd98672ae8568d4971ec181999b3b02b9b2a7093d01f380e) (arm64 sha256 2b17f7e8523ddb5867fcbd286889878556a1c3bba2cc7bd477ee71c678f6136d).

* Sat Oct 24 2026 Nichokas <nichokas@users.noreply.github.com> - 0.75.5-1
- Sync with upstream release v0.75.5 (x64 sha256 9c39bee0b3dba87e661be0c858fe4ca0ff7d13b82bf8ac87858ce63774a15f84) (arm64 sha256 75fd2976ea030a93e5dae1f22cccc8c3c29685ae325ad1ad6ee2f38caa8d068b).

* Fri Oct 23 2026 Nichokas <nichokas@users.noreply.github.com> - 0.75.3-1
- Sync with upstream release v0.75.3 (x64 sha256 98b8a84be84c7b1e800830720362e662d1c67e268a884345064230056ab1dbc5) (arm64 sha256 52ef7e51c3d95791adfd0d451d4ec74f3e1adc761cea6f077a0994b3dbf13725).

* Thu Oct 22 2026 Nichokas <nichokas@users.noreply.github.com> - 0.75.0-1
- Sync with upstream release v0.75.0 (x64 sha256 9ca183d4a5bf946612dcfa11e9c5549b3906ec69141c42063dbf7eb36d60dea2) (arm64 sha256 f70a426caf8c05fae062b75ef46a3e4f3fbcf404b711b18fe28878e454d7bc75).

* Wed Oct 21 2026 Nichokas <nichokas@users.noreply.github.com> - 0.72.1-1
- Sync with upstream release v0.72.1 (x64 sha256 9a7bb43832f3981a8aad06680665d11bc549b1d37d68ff32906054983c8e178b) (arm64 sha256 351d22093a7bd7d49099599895dc9af0e1602f90b425629e3822451820f104b7).

* Tue Oct 20 2026 Nichokas <nichokas@users.noreply.github.com> - 0.72.0-1
- Sync with upstream release v0.72.0 (x64 sha256 a0f4021afb134f3d2cfa6de5a607ad9cfed5015548f1f6b81a87c907c1ce6dfa) (arm64 sha256 26368424d5c537bbcd28ac5d2bd1e140a5b4d81f44ea3d052fa616fe03eed715).

* Thu Oct 15 2026 Nichokas <nichokas@users.noreply.github.com> - 0.71.2-1
- Sync with upstream release v0.71.2 (x64 sha256 3207475ee3a2d7c979897de979abc82e7030389d218f8bff123f44e7bc05818c) (arm64 sha256 52165e8537a28d5ac7151c30a550a40ff967fdcf20b20a691616f88281c98b52).

* Mon Oct 12 2026 Nichokas <nichokas@users.noreply.github.com> - 0.70.2-1
- Sync with upstream release v0.70.2 (x64 sha256 e14018e581edf327508b1b375e220a599a2180dc83581fdc9612d927cb5608e8) (arm64 sha256 7354cdd1bf1be6ad71fca8d6af537aba39f6082f5251d12e406684477eb6cee5).

* Wed Oct 07 2026 Nichokas <nichokas@users.noreply.github.com> - 0.68.1-1
- Sync with upstream release v0.68.1 (x64 sha256 1a2847945ee1f9f9762ba41a55629574393e634700244baab9c4fc44b185d938) (arm64 sha256 93b95227d81b9cf73bf6b60538d4620f2925506885b220e92d0777f9d3979f01).

* Wed Sep 23 2026 Nichokas <nichokas@users.noreply.github.com> - 0.58.0-1
- Sync with upstream release v0.58.0 (x64 sha256 767cf019716e40f35dfaf0275ad1d1dd63bb474eab6d3d60731e2ba0f5f8eefa) (arm64 sha256 3d373777eefb2d6239ad2d4196b0f7039a4ae645fb284e484387f7662f1a78f1).

* Sat Sep 19 2026 Nichokas <nichokas@users.noreply.github.com> - 0.57.1-1
- Sync with upstream release v0.57.1 (x64 sha256 f6700ea2ef8e59ad24eb0c2ce3a9e02f46cf2edf2d6d4734f4d1eb973f8a8103) (arm64 sha256 764f20ff677eff742c4bbe53d07ddcb11ed279b04684fe23e012f1cbe53a2142).

* Fri Sep 18 2026 Nichokas <nichokas@users.noreply.github.com> - 0.56.1-1
- Sync with upstream release v0.56.1 (x64 sha256 0d1667f56a5afbd8e1b9b1fdacf7da1981d2dabe9b5e5f27d256cc994849d91c) (arm64 sha256 b08b5a85546b875ed83dc0836f0f541f18a4a7a51064b3c24022bdd50631af78).

* Thu Sep 17 2026 Nichokas <nichokas@users.noreply.github.com> - 0.55.0-1
- Sync with upstream release v0.55.0 (x64 sha256 26dcd282f161f12c6de38360e3afa3252ee2973e8bc37d2951fbabe93063eab7) (arm64 sha256 3a1c6751c62670b3c3d516f97cdf8a01d283b1b33edef8161ff68d8201bcc6b0).

* Wed Sep 16 2026 Nichokas <nichokas@users.noreply.github.com> - 0.53.0-1
- Sync with upstream release v0.53.0 (x64 sha256 e0a8a94fa6170e0a50a912ac255d1f81b77602225bddb3d536749c10108fdc64) (arm64 sha256 7901f93db8be0a895d38f60ba320b4c65ab7ae395f197e901ec6ef09f667d919).

* Tue Sep 15 2026 Nichokas <nichokas@users.noreply.github.com> - 0.51.0-1
- Sync with upstream release v0.51.0 (x64 sha256 a2628513205ee98c428f8e5da18e942b5d4242e0065464882a3898223c2cf804) (arm64 sha256 cc72f17aa07e2e59867356bdbaad11b87a688bca24c058f1f9e02bce778df324).

* Thu Sep 10 2026 Nichokas <nichokas@users.noreply.github.com> - 0.47.0-1
- Sync with upstream release v0.47.0 (x64 sha256 7e3dbba93f044d1ef91cd9fe3590a1f298a92ec829b44eab205e2dfa40c2e994) (arm64 sha256 3d71ca11e78c59f407aab8052431ad145879844c99a5d94b2e7123f4998e7173).

* Mon Sep 07 2026 Nichokas <nichokas@users.noreply.github.com> - 0.44.0-1
- Sync with upstream release v0.44.0 (x64 sha256 df19d2338c26c251536526e2f4670f100b4663084f3e39a960bbe4cf764d799e) (arm64 sha256 ae92928c318ff66334b25894b192f353d6bf6eb150de0dcccd6870bbfecd0e0d).

* Sat Sep 05 2026 Nichokas <nichokas@users.noreply.github.com> - 0.43.0-1
- Sync with upstream release v0.43.0 (x64 sha256 b4b499ebd494cf5c4b98a12b7aee0ca6a8a1ced5ffabff4b612372f57a355870) (arm64 sha256 e78857471a1e3a09a370ee2378643e8b8de5c01e96cbb605348bc9186bae9e20).

* Fri Sep 04 2026 Nichokas <nichokas@users.noreply.github.com> - 0.39.0-1
- Sync with upstream release v0.39.0 (x64 sha256 1a93eee1d5d39338ea24a94ae9fbcc2eccb6fa1183aaecfc49a0356f1c45ba58) (arm64 sha256 0dfbe36d2d9410b5e8db9ffc743431a1558eb63d6e488a955a5664416b2eee83).

* Thu Sep 03 2026 Nichokas <nichokas@users.noreply.github.com> - 0.36.0-1
- Sync with upstream release v0.36.0 (x64 sha256 8085c220956606639dd6b52e89f134418dd0d94d65c40f2a1663460a401d78a0) (arm64 sha256 27dce806e818ec74c3f0c874dd1c26dbe8ba14677a8d11dffd6f00121695dbd8).

* Mon Aug 31 2026 Nichokas <nichokas@users.noreply.github.com> - 0.30.0-3
- Pivot to repacking xAI's official Linux .deb (Electron 42 with native
  modules now ship for Linux): payload installs verbatim, icons come from
  the tarball's hicolor tree, desktop entry registers the sand:// handler.
  Release counter continues from the 0.30.0-2 already shipped so installed
  clients see the repacked bytes as an upgrade.

* Sun Aug 30 2026 Nichokas <nichokas@users.noreply.github.com> - 0.30.0-2
- Rebuild: bump the shared Release counter so the PPA re-upload lands as
  0.30.0~ppa2 after the dh_dwz/dh_shlibdeps build fix.

* Sat Aug 29 2026 Nichokas <nichokas@users.noreply.github.com> - 0.30.0-1
- Sync with upstream release v0.30.0 (x64 sha256 3623162e9442c504c43fb6df144e7aeecf9b5eb831040c70827adc98b5b49597) (arm64 sha256 67cb0332c40f5e3140f9f709c4c26065df00b9df5c4e53f15ad14aef44fafc9d).

* Thu Aug 27 2026 Nichokas <nichokas@users.noreply.github.com> - 0.29.0-1
- Sync with upstream release v0.29.0 (tarball sha256 0ed63f0beae1d5a61ec7b1ebb0d1d1931522c1c28ced0532c451cf4f294b3912).

* Wed Aug 26 2026 Nichokas <nichokas@users.noreply.github.com> - 0.27.0-1
- Sync with upstream release v0.27.0 (tarball sha256 4302bd55c2350c33c551e5877bdb7863b6bcfaf127ea79334ec0be242dcdbbf7).

* Tue Aug 25 2026 Nichokas <nichokas@users.noreply.github.com> - 0.25.0-2
- Extract grok-bot desktop icon from packed app.asar when no loose PNG is present.

* Tue Aug 25 2026 Nichokas <nichokas@users.noreply.github.com> - 0.25.0-1
- Initial Fedora/COPR packaging of the Grok Bot Linux port.
