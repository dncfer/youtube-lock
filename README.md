# YouTube Lock

Vídeo de YouTube a pantalla completa con la pantalla bloqueada para que los
niños no puedan interactuar. Se sale únicamente con una contraseña.

## Cómo funciona

- Incrusta el vídeo con WebKitGTK a pantalla completa (sin barra de navegador).
- YouTube se carga dentro de una página contenedora con un `Referer` válido y
  el dominio `youtube-nocookie.com` (el de `www` devuelve el error 152-4);
  sin Referer, YouTube devuelve los errores 152/153.
- El parámetro `autoplay` no arranca solo: la app lanza `video.play()` por JS
  desde el proceso principal nada más cargar y lo reanuda si YouTube pausa.
- El vídeo **no está en bucle**: se reproduce una sola vez. Al terminar, la
  app bloquea la sesión del sistema (`loginctl lock-session`) y a los 1,5 s
  se cierra sola (ver «Bloqueo automático» más abajo).
- Una capa transparente encima del vídeo se traga todos los clics, scroll y
  gestos táctiles.
- Con el panel de contraseña oculto, la app también se traga todo el teclado
  (incluidos Espacio, flechas, F5, F11, Ctrl+W, etc.).
- El panel de desbloqueo aparece con **Ctrl+Alt+Shift+P**.
- La contraseña se guarda como hash PBKDF2-HMAC-SHA256 (260.000 iteraciones,
  sal aleatoria) en `~/.config/youtube-lock/config.json` con permisos `600`.
- Las teclas de volumen, brillo, pausa y salto de tiempo siguen funcionando en
  pantalla completa (ver «Controles durante la reproducción»).

## Instalación / verificación (otra máquina)

Dependencias del sistema (Ubuntu/Debian): Python 3 + GTK/WebKit2 + GStreamer
con códecs H.264 (`gstreamer1.0-libav`, `gstreamer1.0-plugins-bad`) + systemd.
`cage` solo es necesario para el modo kiosco real.

```bash
cd ~/proyectos/youtube-lock
make setup      # instala dependencias del sistema (apt) y marca scripts ejecutables
make doctor     # verifica que todo esté listo
```

> Sin los códecs H.264 el audio puede oírse pero el vídeo de YouTube queda en
> negro. `make doctor` lo detecta.

Si no usas `make`, puedes ejecutar directamente:

```bash
chmod +x run.sh guarda.sh kiosk.sh youtube_lock.py doctor.sh
./doctor.sh
```

## Uso normal

```bash
cd ~/proyectos/youtube-lock
./run.sh "https://www.youtube.com/watch?v=aqz-KE-bpKQ"
```

También acepta el ID a secas:

```bash
./run.sh aqz-KE-bpKQ
```

`./run.sh` **sin argumentos guarda solo el portapapeles**: copia la URL del
vídeo en el navegador (`Ctrl+C`) y lanza `./run.sh` — ya no hace falta
ejecutar `./guarda.sh` a mano. Si el portapapeles no tiene una URL de
YouTube, usa el último vídeo guardado y, si no hay ninguno, la demostración.
Con argumento, manda el argumento y no toca el portapapeles.

### Bloqueo automático al terminar

Al acabar el vídeo (una sola reproducción, sin bucle) la app:

1. Bloquea la sesión con `loginctl lock-session` (aparece la pantalla de
   bloqueo de GNOME).
2. A los 1,5 segundos se cierra sola, para no dejar el escritorio a la vista.

Si el bloqueo falla (p. ej. sin systemd-logind), la app **no se cierra**: se
queda activa para no dejar el equipo expuesto.

No se bloquea en estos casos:

- `--windowed` (modo de pruebas): no tiene que encerrar al que prueba.
- Modo kiosco (`./kiosk.sh`): no hay pantalla de bloqueo de GNOME en la TTY y
  cerrar cage dejaría la terminal a la vista; la propia app sigue siendo el
  candado.

Para probarlo rápido: `./run.sh` con un vídeo corto.

### Flujo sin teclear la URL en la TTY

La TTY no comparte el portapapeles con GNOME, así que se divide en dos pasos:

1. Copia la URL del vídeo en el navegador (`Ctrl+C`).
2. En GNOME: `./guarda.sh` (lee el portapapeles, extrae el ID y lo guarda).
   `./run.sh` sin argumentos hace lo mismo automáticamente.
3. `Ctrl+Alt+F3` → en la TTY: `./kiosk.sh` **sin argumentos** → usa ese vídeo.

`./run.sh` sin argumentos guarda el portapapeles y usa el resultado; si no
hay nada válido, usa el último vídeo guardado y, si no hay ninguno, el de
demostración.

### Controles durante la reproducción

Con la pantalla bloqueada (panel de contraseña oculto) funcionan estas teclas,
con un aviso breve en pantalla:

| Tecla | Acción |
| --- | --- |
| `Volumen +` / `Volumen -` (o flecha arriba/abajo) | Sube/baja el volumen del sistema un 5 % |
| `Silenciar` (`Mute`) | Silencia o reactiva el audio del sistema |
| `Brillo +` / `Brillo -` | Sube/baja el brillo de la pantalla |
| `Espacio` / `Play-Pausa` | Pausa o reanuda el vídeo |
| `←` / `→` o `Retroceder` / `Avanzar` | Retrocede o avanza 10 s en el vídeo |

- El volumen usa `wpctl` (PipeWire), `pactl` (PulseAudio) o `amixer` (ALSA),
  según lo que haya instalado.
- El brillo usa `brightnessctl`, el servicio de energía de Cinnamon/GNOME
  (`csd-power` por D-Bus), `/sys/class/backlight` o, como último recurso en
  X11, `xrandr`.
- Si se pausa a mano, la app respeta la pausa (no la reanuda sola); sigue
  vigilando el final del vídeo para bloquear la sesión al terminar.
- Con el panel de contraseña abierto, las flechas y `Espacio` se usan
  normalmente en el campo de texto; el resto del teclado sigue bloqueado
  igual que antes.

La primera vez pide crear la contraseña. Después:

- **Desbloquear:** Ctrl+Alt+Shift+P → escribir contraseña → Enter.
- **Probar sin pantalla completa:** `python3 youtube_lock.py --windowed URL`.
- **Diagnóstico de WebKit:** `YT_LOCK_DEBUG=1 ./run.sh URL` (muestra eventos de
  carga en la terminal).
- **Olvidaste la contraseña:** `python3 youtube_lock.py --reset` (borra el hash)
  y vuelve a lanzar. Si la app está abierta, antes hay que matarla (ver abajo).

Sin URL usa un vídeo de demostración (Big Buck Bunny, Creative Commons).

El atajo de desbloqueo se cambia editando la constante `UNLOCK_COMBO` al
principio de `youtube_lock.py` (sintaxis de `Gtk.accelerator_parse`).

## Modo kiosco real (recomendado para bloqueo de verdad)

En GNOME Wayland, la tecla Super, Alt+Tab y Alt+F4 las gestiona el compositor:
la app no puede interceptarlas. Para un bloqueo real, ejecuta la app como único
programa de una sesión kiosco con `cage`.

1. Instala dependencias (una vez):

   ```bash
   make setup
   # o solo cage: sudo apt install cage
   ```

   Verifica el modo kiosco:

   ```bash
   ./doctor.sh --kiosk
   ```

2. Cambia a una TTY: **Ctrl+Alt+F3**, inicia sesión.
3. Lanza:

   ```bash
   cd ~/proyectos/youtube-lock
   ./kiosk.sh "https://www.youtube.com/watch?v=aqz-KE-bpKQ"
   ```

4. Para volver a GNOME: **Ctrl+Alt+F2** (el script usa `cage -s`, que permite
   cambiar de VT). Si quitas `-s`, el bloqueo es máximo pero no habrá escape
   por teclado: solo SSH o reiniciar.

## Salida de emergencia

- Si estás en GNOME: Ctrl+Alt+F3 (TTY) y luego:

  ```bash
  pkill -f youtube_lock.py
  ```

- Si estás en cage con `-s`: Ctrl+Alt+F2 y mata el proceso igual.
- Si todo falla: reinicia el equipo.

## Comprobación rápida (antes de llevarlo a otra máquina)

```bash
make check   # sintaxis Python/bash
make doctor  # dependencias y entorno
```

`doctor.sh` no puede probar hardware real (impresora, pantalla de bloqueo,
audio), pero detecta las dependencias y condiciones que hoy suelen romper el
arranque.

## Limitaciones

- No es un candado de seguridad del sistema: un niño con acceso a una terminal
  puede matar el proceso. Es una barrera de interfaz, no un control de acceso.
- Los vídeos con la inserción deshabilitada por el autor no se reproducen.
- El audio necesita PipeWire/PulseAudio activo en la sesión del usuario.
- En modo kiosco usa una contraseña solo ASCII (sin ñ ni acentos): el layout de
  la TTY puede no coincidir con el de GNOME.
- En modo GNOME (sin cage) la app atrapa el teclado en X11 con
  `Gdk.Seat.grab` y bloquea también Super/Alt+Tab mientras el panel está
  oculto. En Wayland el compositor sigue manejando sus propios atajos: para
  bloqueo real usa el modo kiosco con `cage`.

## Contribuir

Las mejoras y reportes de fallos son bienvenidos. Consulta
[`CONTRIBUTING.md`](CONTRIBUTING.md) y los issues con las etiquetas
[`good first issue`](https://github.com/dncfer/youtube-lock/labels/good%20first%20issue)
y [`help wanted`](https://github.com/dncfer/youtube-lock/labels/help%20wanted).

## Licencia

MIT. Consulta el archivo [`LICENSE`](LICENSE).
