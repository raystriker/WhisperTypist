%global appid org.whispertypist.WhisperTypist

Name:           whispertypist
Version:        2.0.0
Release:        1%{?dist}
Summary:        Speech-to-text for GNOME via OpenAI Whisper

License:        MIT
URL:            https://github.com/raystriker/WhisperTypist
Source0:        %{name}-%{version}.tar.gz

BuildArch:      noarch
BuildRequires:  meson >= 0.62.0
BuildRequires:  python3-devel
BuildRequires:  desktop-file-utils
BuildRequires:  libappstream-glib

Requires:       python3-gobject >= 3.42
Requires:       python3-torch >= 2.4.0
Requires:       python3-transformers >= 4.46.0
Requires:       ibus >= 1.5
Requires:       gtk4 >= 4.12
Requires:       libadwaita >= 1.4
Requires:       gstreamer1 >= 1.22
Requires:       gstreamer1-plugins-base
Requires:       gstreamer1-plugins-good
Requires:       pipewire-gstreamer

Recommends:     gnome-shell-extension-whispertypist = %{version}-%{release}

%description
WhisperTypist transcribes your speech and types it directly into any
application on GNOME. It integrates through IBus (the standard input method
framework), so transcribed text appears at your cursor — works natively on
Wayland without ydotool or sudo.

Features:
- Local speech recognition using OpenAI Whisper
- IBus integration — works in every GTK/Qt application
- GNOME Shell panel indicator
- PipeWire audio capture via GStreamer
- Multiple Whisper model sizes
- GPU acceleration (CUDA) when available

%package -n gnome-shell-extension-whispertypist
Summary:        GNOME Shell extension for WhisperTypist
Requires:       gnome-shell >= 45
Requires:       %{name} = %{version}-%{release}

%description -n gnome-shell-extension-whispertypist
GNOME Shell panel indicator for WhisperTypist. Shows recording state
and provides quick controls for speech-to-text dictation.

%prep
%autosetup -n %{name}-%{version}

%build
%meson
%meson_build

%install
%meson_install

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/%{appid}.desktop
appstream-util validate-relax --nonet %{buildroot}%{_datadir}/metainfo/%{appid}.metainfo.xml

%post
%systemd_user_post whispertypist.service

%preun
%systemd_user_preun whispertypist.service

%files
%license LICENSE
%doc README.md
%{_bindir}/whispertypist-service
%{_bindir}/whispertypist-preferences
%{_libexecdir}/whispertypist-ibus-engine
%{python3_sitelib}/whispertypist/
%{_datadir}/applications/%{appid}.desktop
%{_datadir}/metainfo/%{appid}.metainfo.xml
%{_datadir}/glib-2.0/schemas/%{appid}.gschema.xml
%{_datadir}/dbus-1/services/org.whispertypist.Service.service
%{_datadir}/ibus/component/whispertypist.xml
%{_datadir}/icons/hicolor/scalable/apps/%{appid}.svg
%{_datadir}/icons/hicolor/symbolic/apps/%{appid}-symbolic.svg
%{_userunitdir}/whispertypist.service

%files -n gnome-shell-extension-whispertypist
%{_datadir}/gnome-shell/extensions/whispertypist@whispertypist.org/

%changelog
* Tue Feb 11 2026 WhisperTypist Contributors <contributors@whispertypist.org> - 2.0.0-1
- Major rewrite for GNOME integration
- IBus input method engine replaces ydotool
- GStreamer/PipeWire audio replaces PyAudio
- GTK4/libadwaita preferences UI replaces Kivy
- D-Bus service for background operation
- GNOME Shell extension for panel indicator
- systemd user service
