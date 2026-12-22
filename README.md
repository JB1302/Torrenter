# Torrenter

Cliente BitTorrent en Python para descargar archivos desde enlaces Magnet o archivos `.torrent`. Podés gestionar varias transferencias desde el escritorio o iniciar una descarga puntual desde la terminal. Ambos programas usan [libtorrent](https://www.libtorrent.org/) como motor.

| Modo | Cuándo usarlo | Dependencias |
| --- | --- | --- |
| [Escritorio](./torrenter_ui.py) | Para organizar una cola, elegir carpetas y consultar el historial | libtorrent y PyQt5 |
| [Terminal](./torrent.py) | Para seguir una descarga desde PowerShell o VS Code | libtorrent |

## Inicio rápido en Windows

Usá **Python 3.13 de 64 bits** y Git. Si ya tenés otra versión de Python, podés conservarla y crear un entorno exclusivo para Torrenter.

Abrí PowerShell en la carpeta donde querés clonar el proyecto y ejecutá estos comandos.

```powershell
git clone https://github.com/JB1302/Torrenter.git
cd Torrenter
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install libtorrent==2.1.3 PyQt5==5.15.11
.\.venv\Scripts\python.exe .\torrenter_ui.py
```

Para volver a abrir la aplicación, ejecutá solo el último comando desde la carpeta del proyecto. Al usar el intérprete de `.venv` directamente, podés omitir la activación del entorno.

## Primera descarga

1. Seleccioná **Nueva descarga** o presioná **Ctrl + N**.
2. Pegá un enlace que empiece con `magnet:?` o seleccioná un archivo `.torrent` con **Examinar**. También podés arrastrar el archivo a la ventana.
3. Revisá la carpeta en **Guardar en** y seleccioná **Iniciar descarga**.

La vista **Transferencias** muestra el progreso, los pares conectados, la velocidad y el tiempo restante estimado. Los gráficos superiores resumen la descarga y la subida de los últimos 60 segundos.

| Acción | Control |
| --- | --- |
| Buscar por nombre | **Ctrl + F** |
| Ver descargas en curso, pausadas, completadas o con errores | Filtros de la barra lateral |
| Pausar, reanudar o reintentar | Botón junto al estado de la transferencia |
| Abrir la carpeta de una descarga | Ícono de carpeta en su fila |
| Quitar una transferencia sin borrar sus archivos | **×** y confirmar |

> [!NOTE]
> Durante la descarga, BitTorrent puede subir fragmentos a otros participantes y exponerles tu dirección IP. Cuando Torrenter detecta que la descarga terminó, detiene la subida de esa transferencia.

## Uso desde la terminal

Si solo vas a usar este modo, podés omitir PyQt5 al instalar las dependencias. Desde la carpeta del proyecto, ejecutá el script y pegá el enlace Magnet o la ruta del archivo cuando aparezca la solicitud.

```powershell
.\.venv\Scripts\python.exe .\torrent.py
```

El script muestra el progreso y las velocidades de transferencia cada segundo. Termina al completar la descarga. Las transferencias iniciadas desde la terminal quedan fuera del historial de la interfaz gráfica.

## Archivos y persistencia

Los dos programas usan `%USERPROFILE%\Downloads\Torrents` como destino inicial en Windows. La interfaz gráfica recuerda la última carpeta elegida y guarda la cola en una base de datos SQLite llamada `queue.sqlite3`, normalmente en `%LOCALAPPDATA%\Torrenter`.

Al cerrar la ventana se detienen las transferencias. Al volver a abrirla, Torrenter recupera la cola y mantiene en pausa las descargas que pausaste. La aplicación puede volver a verificar los archivos parciales antes de continuar.

## Solución de problemas

### pip muestra `No matching distribution found for libtorrent`

Comprobá qué versiones de Python tenés instaladas y cuál usa el entorno del proyecto.

```powershell
py -0p
.\.venv\Scripts\python.exe -c "import sys, struct; print(sys.version, struct.calcsize('P') * 8, 'bits')"
```

Si el entorno usa Python 3.14, creá otro con Python 3.13 de 64 bits mediante `py -3.13 -m venv .venv313`. Repetí los comandos de instalación y ejecución sustituyendo `.venv` por `.venv313`.

### VS Code muestra `ModuleNotFoundError`

Presioná **Ctrl + Shift + P**, buscá **Python: Select Interpreter** y elegí el ejecutable de Python del entorno donde instalaste las dependencias.

### La descarga sigue en «Buscando metadatos»

Con un enlace Magnet, el cliente necesita obtener la información del torrent de otros pares. Revisá si hay pares conectados. Si tenés el archivo `.torrent` correspondiente, podés usarlo para cargar los metadatos directamente. La descarga del contenido sigue dependiendo de que haya fuentes disponibles.
