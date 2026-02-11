# Data files installation

# Desktop file
install_data(
  'org.whispertypist.WhisperTypist.desktop',
  install_dir: get_option('datadir') / 'applications',
)

# AppStream metadata
install_data(
  'org.whispertypist.WhisperTypist.metainfo.xml',
  install_dir: get_option('datadir') / 'metainfo',
)

# GSettings schema
install_data(
  'org.whispertypist.WhisperTypist.gschema.xml',
  install_dir: get_option('datadir') / 'glib-2.0' / 'schemas',
)

# D-Bus service file
dbus_service_conf = configuration_data()
dbus_service_conf.set('bindir', get_option('prefix') / get_option('bindir'))

configure_file(
  input: 'org.whispertypist.service.in',
  output: 'org.whispertypist.Service.service',
  configuration: dbus_service_conf,
  install_dir: get_option('datadir') / 'dbus-1' / 'services',
)

# systemd user service
systemd_service_conf = configuration_data()
systemd_service_conf.set('bindir', get_option('prefix') / get_option('bindir'))

configure_file(
  input: 'whispertypist.service.in',
  output: 'whispertypist.service',
  configuration: systemd_service_conf,
  install_dir: get_option('prefix') / 'lib' / 'systemd' / 'user',
)

# Icons
install_data(
  'icons/hicolor/scalable/apps/org.whispertypist.WhisperTypist.svg',
  install_dir: get_option('datadir') / 'icons' / 'hicolor' / 'scalable' / 'apps',
)

install_data(
  'icons/hicolor/symbolic/apps/org.whispertypist.WhisperTypist-symbolic.svg',
  install_dir: get_option('datadir') / 'icons' / 'hicolor' / 'symbolic' / 'apps',
)

# IBus component XML
install_data(
  'whispertypist.xml',
  install_dir: get_option('datadir') / 'ibus' / 'component',
)
