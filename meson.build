project(
  'whispertypist',
  version: '2.0.0',
  license: 'MIT',
  meson_version: '>= 0.62.0',
)

# Python module
python = import('python')
py = python.find_installation('python3', required: true)

# GNOME module for GSettings compilation, etc.
gnome = import('gnome')

prefix = get_option('prefix')
bindir = prefix / get_option('bindir')
libexecdir = prefix / get_option('libexecdir')
datadir = prefix / get_option('datadir')

# Install Python package
install_subdir(
  'src/whispertypist',
  install_dir: py.get_install_dir(),
)

# Launcher scripts
install_data(
  'bin/whispertypist-service',
  install_dir: bindir,
  install_mode: 'rwxr-xr-x',
)

install_data(
  'bin/whispertypist-preferences',
  install_dir: bindir,
  install_mode: 'rwxr-xr-x',
)

install_data(
  'bin/whispertypist-ibus-engine',
  install_dir: libexecdir,
  install_mode: 'rwxr-xr-x',
)

# GNOME Shell extension
install_subdir(
  'gnome-extension',
  install_dir: datadir / 'gnome-shell' / 'extensions' / 'whispertypist@whispertypist.org',
  strip_directory: true,
)

# Data files (desktop, icons, schemas, dbus, systemd, ibus)
subdir('data')

# Compile GSettings schemas
gnome.post_install(
  glib_compile_schemas: true,
  gtk_update_icon_cache: true,
  update_desktop_database: true,
)
