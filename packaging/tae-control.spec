# Built on Fedora Copr. The version comes from pyproject.toml (see .copr/Makefile);
# the fallback below is only used for a manual rpmbuild.
%global fallback_version 0.5.0

Name:           tae-control
Version:        %{?pkg_version}%{!?pkg_version:%{fallback_version}}
Release:        1%{?dist}
Summary:        Editor and controller for the BOSS WAZA Tube Amp Expander

License:        MIT
URL:            https://github.com/anotherwildo/tae-control
Source0:        %{name}-%{version}.tar.gz

BuildArch:      noarch
BuildRequires:  python3-devel
BuildRequires:  desktop-file-utils
BuildRequires:  python3dist(pytest)

%description
TAE Control is a Linux editor and controller for the BOSS WAZA Tube Amp
Expander: full rig and unit editing, presets, and an IR library with free IR
downloads.

%prep
%autosetup -n %{name}-%{version}

%generate_buildrequires
%pyproject_buildrequires

%build
%pyproject_wheel

%install
%pyproject_install
%pyproject_save_files -L taecontrol
desktop-file-install --dir=%{buildroot}%{_datadir}/applications \
    data/tae-control.desktop
install -Dpm 0644 taecontrol/icons/tae-control.svg \
    %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/tae-control.svg

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/tae-control.desktop
%pyproject_check_import -e 'taecontrol.gui'
export QT_QPA_PLATFORM=offscreen
%pytest -v tests

%files -f %{pyproject_files}
%license LICENSE
%doc README.md
%{_bindir}/tae-control
%{_bindir}/tae-decode-capture
%{_datadir}/applications/tae-control.desktop
%{_datadir}/icons/hicolor/scalable/apps/tae-control.svg

%changelog
* Sun Dec 27 2026 anotherwildo - 0.5.0-1
- Now called Ouroboros TAE Control
- macOS and Windows versions

* Sun Dec 20 2026 anotherwildo - 0.4.0-1
- Help › Ask the Tutor: learn TAE Control with a local AI tutor through Ollama, answering
  from this app's manual (optional: it appears only while Ollama is running)

* Fri Dec 18 2026 anotherwildo - 0.3.0-1
- CLAP/VST3 plugin (packaged separately as tae-control-plugin) and Claude plugin

* Wed Dec 09 2026 anotherwildo - 0.2.0-1
- First RPM package, built on Fedora Copr
