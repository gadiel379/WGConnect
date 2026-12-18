# WGConnect · 1.0 RC3

**Creado y desarrollado por Ing. Gadiel A. Ortiz Gutiérrez**

Cliente para túneles WireGuard IPv4 con un solo par por perfil y rutas privadas. El servicio systemd funciona sin escritorio. El menú GNOME 46 y 50 muestra el estado del último intercambio, tráfico y controles por perfil. Arquitectura centralizada. No incluye servidor, Windows ni Mesh.

<p align="center">
  <img src="docs/wgconnect.png" width="620" alt="Menú de WGConnect en Ubuntu con un perfil activo y con varios perfiles, gráfica de tráfico y controles de reconexión e inicio automático">
  <br>
  <em>Vista previa en Ubuntu con uno y varios perfiles. Datos de ejemplo.</em>
</p>

## Instalación limpia

### Ubuntu con GNOME 46 o 50

Elige una sola opción. Ejecuta desde la terminal de tu escritorio como usuario normal. Necesitas Bash, curl, sudo, Python 3.10+, systemd, APT con índices vigentes y soporte WireGuard. El instalador se detiene si detecta una instalación previa.

**Opción 1 · Descargar e instalar en un comando**

```bash
bash -c "$(curl -fsSL https://raw.githubusercontent.com/gadiel379/WGConnect/main/instalar.sh)"
```

**Opción 2 · Guardar el lanzador y ejecutarlo cuando quieras**

Descarga en la carpeta actual con un nombre disponible.

```bash
curl -fsSL https://raw.githubusercontent.com/gadiel379/WGConnect/main/instalar.sh -o instalar-wgconnect.sh
```

Puedes revisar el archivo con `less instalar-wgconnect.sh`. Para instalar desde esa misma carpeta:

```bash
bash instalar-wgconnect.sh
```

Ambas opciones necesitan Internet. El [lanzador](instalar.sh) descarga el instalador RC3 de una revisión fija, verifica su SHA-256, ejecuta la comprobación previa y solicita sudo. Solo ejecuta código de confianza. La verificación cubre el instalador Python. El lanzador se obtiene de la rama main.

Guarda tu trabajo, cierra sesión y vuelve a entrar. Si aparece **Menú WG preparado**, busca **WG → Importar .conf**. Si la activación queda pendiente, comprueba que las extensiones estén habilitadas y ejecuta en el escritorio:

```bash
gnome-extensions enable wgconnect@local
gnome-extensions info wgconnect@local
```

### Debian y Raspberry Pi OS · Consola experimental

```bash
bash -c "$(curl -fsSL https://raw.githubusercontent.com/gadiel379/WGConnect/main/instalar.sh)" -- consola
```

Para mantenimiento, guarda el [instalador Python](WGConnect-1.0-RC3.py) y [SHA256SUMS](SHA256SUMS) en la misma carpeta. Verifica con `sha256sum -c SHA256SUMS`.

## Perfiles

En WG selecciona Importar .conf. Usa un perfil diferente por dispositivo. Revisa las rutas y define solo redes privadas necesarias. El DNS local se conserva. Con rutas predeterminadas se propone una /24 que debes ajustar según tu red. No admite scripts, salida completa por VPN ni IPv6. MTU de 1280 a 1500. Keepalive de 25 segundos. La importación gráfica del usuario autorizado en sesión local activa permite guardar sin contraseña, inicialmente desconectado y sin arranque. Las acciones manuales privilegiadas del menú solicitan autenticación. En Administrar perfiles selecciona un perfil para editar, renombrar o eliminar. Reconecta para aplicar cambios de red.

Ejemplo en consola, sustituye la ruta, el nombre y la red según el perfil. Usa el identificador que devuelve lista en lugar de ID.

```bash
sudo wgc2 import - Oficina '10.20.0.0/24' < Oficina.conf
sleep 4
wgc2 lista
sudo wgc2 on ID
wgc2 status
sudo wgc2 auto ID 1
sudo wgc2 boot ID 1
```

Usa 0 para desactivar cada preferencia. Para desconectar usa `sudo wgc2 off ID`. El estado reciente corresponde al último handshake en menos de 180 segundos. Comprueba la conectividad con una dirección autorizada dentro de la VPN. Los nombres, IP y estadísticas se muestran localmente en /run/wgconnect2/status.json. La base /etc/wgconnect2/profiles.json contiene claves privadas y debe permanecer restringida a root. Protege también el .conf original.

## Mantenimiento

Ejecuta desde una conexión independiente de WGConnect y con los perfiles desconectados. Evita cambios simultáneos. Usa el mismo usuario instalador y versión de GNOME. La actualización admite RC2 intacta y reinicia el servicio. No migra 0.2.5. El instalador compara los componentes antes de sustituirlos e intenta restaurarlos si falla la verificación.

```bash
sudo python3 -I WGConnect-1.0-RC3.py actualizar
python3 -I WGConnect-1.0-RC3.py verificar
```

Para desinstalar, deshabilita primero la extensión en GNOME con `gnome-extensions disable wgconnect@local`. Después ejecuta:

```bash
sudo python3 -I WGConnect-1.0-RC3.py desinstalar
```

Conserva las dependencias y /etc/wgconnect2. Esa carpeta impide una reinstalación limpia. Antes de reinstalar, guarda la carpeta en una ubicación exclusiva de root fuera de esa ruta. No hay restauración automática. No publiques la base ni las copias. La desinstalación no es transaccional.

## Desarrollo y validación

Edita src/ y wgconnect.py. Genera el instalador con `python3 build.py`. Ejecuta `python3 test.py` sin sudo. Las pruebas simulan los servicios, el sistema de archivos y la selección de GNOME. RC2 tuvo pruebas de campo en Ubuntu 24.04. RC3 requiere validación real en Linux, especialmente Raspberry Pi OS. Verifica el arranque, las rutas, la autenticación y la recuperación de red en un equipo de pruebas antes de producción.
