#!/usr/bin/env bash
# WGConnect · Creado y desarrollado por Ing. Gadiel A. Ortiz Gutiérrez
wgconnect_instalar() (
    set -eu
    umask 077
    case "${1:-ubuntu}" in
        ubuntu|consola) modo=${1:-ubuntu} ;;
        *) echo 'Uso: bash instalar.sh [ubuntu|consola]' >&2; exit 2 ;;
    esac
    if (( EUID == 0 )); then
        echo 'Ejecuta como usuario normal. El instalador solicitará sudo.' >&2
        exit 1
    fi
    for herramienta in curl sha256sum python3 sudo; do
        command -v "$herramienta" >/dev/null || { echo "Falta $herramienta" >&2; exit 1; }
    done
    dir=$(mktemp -d /tmp/wgconnect.XXXXXXXX)
    trap 'rm -f -- "$dir/WGConnect-1.0-RC3.py"; rmdir -- "$dir"' EXIT
    cd "$dir"
    archivo=WGConnect-1.0-RC3.py
    ref=a404a468affa7c1bd85a8c14521e1eddb40e5f02
    suma=97f8b90d79df4f64c111d9c5ebb649dc9d16b5a65c8c66721eb0314a3f300904
    curl -fsSL --proto '=https' --retry 2 -o "$archivo" "https://raw.githubusercontent.com/gadiel379/WGConnect/$ref/$archivo"
    echo "$suma  $archivo" | sha256sum -c -
    if [[ $modo == ubuntu ]]; then python3 -I "$archivo" plan; fi
    sudo python3 -I "$archivo" "$modo"
    if [[ $modo == ubuntu ]]; then
        if [[ -z ${SSH_CONNECTION:-} ]] && /usr/bin/python3 -I - <<'PY'
from gi.repository import Gio
prefs=Gio.Settings.new('org.gnome.shell')
ext='wgconnect@local'
key='enabled-extensions'
current=prefs.get_strv(key)
if prefs.get_boolean('disable-user-extensions') or ext in prefs.get_strv('disabled-extensions'):
    raise SystemExit(1)
if ext not in current and not prefs.set_strv(key,current+[ext]):
    raise SystemExit(1)
Gio.Settings.sync()
raise SystemExit(int(ext not in prefs.get_strv(key)))
PY
        then
            echo 'Menú WG preparado. Guarda tu trabajo, cierra sesión y vuelve a entrar.'
        else
            echo 'Instalación completada. En el escritorio, tras volver a iniciar sesión, habilita las extensiones y ejecuta: gnome-extensions enable wgconnect@local'
        fi
    fi
)
wgconnect_instalar "$@"
