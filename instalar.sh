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
    ref=f42cc05ca655be9439d739684862e9f0d5d330bb
    suma=01cc0d812007c4bb5e2f1ed49bc283743e2b46f1c19404dec08e6686d1962470
    echo '========================================'
    echo '          WGConnect V1.0 RC3'
    echo ' Creado y desarrollado por'
    echo ' Ing. Gadiel A. Ortiz Gutiérrez'
    echo '========================================'
    curl -fsSL --proto '=https' --retry 2 -o "$archivo" "https://raw.githubusercontent.com/gadiel379/WGConnect/$ref/$archivo"
    echo "$suma  $archivo" | sha256sum --quiet -c -
    echo "✓ Integridad verificada"
    if [[ $modo == ubuntu ]]; then python3 -I "$archivo" plan --lanzador; fi
    sudo python3 -I "$archivo" "$modo" --lanzador
    echo "Instalación completada correctamente."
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
            echo 'En el escritorio, cierra sesión y vuelve a entrar. Si falta WG, habilita las extensiones y ejecuta gnome-extensions enable wgconnect@local'
        fi
    fi
)
wgconnect_instalar "$@"
