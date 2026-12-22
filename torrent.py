import libtorrent as lt
import time
from pathlib import Path

# Carpeta de descargas
destino = Path.home() / "Downloads" / "Torrents"
destino.mkdir(parents=True, exist_ok=True)

# Crear sesión
sesion = lt.session()

# Solicitar enlace o archivo
entrada = input("Ingrese el Magnet o archivo .torrent: ").strip().strip('"')

if entrada.startswith("magnet:"):
    parametros = lt.parse_magnet_uri(entrada)
else:
    parametros = lt.add_torrent_params()
    parametros.ti = lt.torrent_info(entrada)

parametros.save_path = str(destino)

torrent = sesion.add_torrent(parametros)

print("Iniciando descarga...")

while True:
    estado = torrent.status()

    if estado.errc.value():
        raise RuntimeError(estado.errc.message())

    progreso = estado.progress * 100
    velocidad = estado.download_rate / 1024 / 1024
    subida = estado.upload_rate / 1024 / 1024

    print(
        f"\rProgreso: {progreso:.2f}% | "
        f"Descarga: {velocidad:.2f} MB/s | "
        f"Subida: {subida:.2f} MB/s | "
        f"Peers: {estado.num_peers}",
        end="",
        flush=True
    )

    if estado.is_seeding:
        break

    time.sleep(1)

print("\n¡Descarga completada!")
print(f"Ubicación: {destino}")