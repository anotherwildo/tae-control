# TAE Control as CLAP and VST3 plugins (plus the same window as a standalone
# app). Built on Fedora Copr from a source RPM made by .copr/Makefile with
# spec=packaging/tae-control-plugin.spec. The build downloads the Rust crates
# pinned in plugin/Cargo.lock, so it runs with networking on
# (copr-cli --enable-net on): nih-plug pins two revisions of baseview, which
# `cargo vendor` can't bundle.
%global fallback_version 0.5.0
%global debug_package %{nil}

Name:           tae-control-plugin
Version:        %{?pkg_version}%{!?pkg_version:%{fallback_version}}
Release:        1%{?dist}
Summary:        CLAP/VST3 plugin to control the BOSS WAZA Tube Amp Expander

License:        GPL-3.0-or-later AND MIT
URL:            https://github.com/anotherwildo/tae-control
Source0:        %{name}-%{version}.tar.gz

ExclusiveArch:  x86_64
BuildRequires:  cargo
BuildRequires:  rust
BuildRequires:  gcc
BuildRequires:  pkgconfig(alsa)
BuildRequires:  pkgconfig(jack)
BuildRequires:  pkgconfig(x11)
BuildRequires:  pkgconfig(x11-xcb)
BuildRequires:  pkgconfig(xcb)
BuildRequires:  pkgconfig(gl)

%description
TAE Control as CLAP and VST3 plugins for Bitwig Studio, Reaper, Ardour,
Audacity, Carla and other Linux hosts. Switch rigs and set the BOSS WAZA Tube
Amp Expander's cabinet and mics, user IRs, compressor, delay, reverb, EQ and
levels from the DAW, automate them, and save them with the project. Audio
passes through unchanged: the unit makes the sound.

%prep
%autosetup -n %{name}-%{version}

%build
export CARGO_HOME=$PWD/.cargo-home
cd plugin
cargo build --release --locked -p tae-plugin

%install
cd plugin
install -Dpm 0755 target/release/libtae_plugin.so %{buildroot}%{_prefix}/lib/clap/TAE-Control.clap
mkdir -p %{buildroot}%{_prefix}/lib/vst3/TAE-Control.vst3/Contents/x86_64-linux
ln -s ../../../../clap/TAE-Control.clap \
    %{buildroot}%{_prefix}/lib/vst3/TAE-Control.vst3/Contents/x86_64-linux/TAE-Control.so
install -Dpm 0755 target/release/tae-control-plugin %{buildroot}%{_bindir}/tae-control-plugin

%check
export CARGO_HOME=$PWD/.cargo-home
cd plugin
cargo test --release --locked -p tae-core

%files
%license LICENSE plugin/LICENSE-GPL-3.0
%doc plugin/README.md
%{_bindir}/tae-control-plugin
%dir %{_prefix}/lib/clap
%{_prefix}/lib/clap/TAE-Control.clap
%dir %{_prefix}/lib/vst3
%{_prefix}/lib/vst3/TAE-Control.vst3

%changelog
* Sun Dec 27 2026 anotherwildo - 0.5.0-1
- Shown as Ouroboros TAE Control in your DAW

* Sun Dec 20 2026 anotherwildo - 0.4.0-1
- Version in step with TAE Control 0.4.0 (the tutor is in the app only)

* Fri Dec 18 2026 anotherwildo - 0.3.0-1
- First release of the CLAP/VST3 plugin
