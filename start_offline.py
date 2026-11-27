"""Локальная раздача собранного JupyterLite на 127.0.0.1 без интернета."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Timer
import webbrowser

SITE = Path(__file__).resolve().parent / 'site'


class LocalHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        # Заголовки для доступа к файловой системе ядра через SharedArrayBuffer.
        self.send_header('Cross-Origin-Opener-Policy', 'same-origin')
        self.send_header('Cross-Origin-Embedder-Policy', 'require-corp')
        super().end_headers()


if __name__ == '__main__':
    if not (SITE/'lab'/'index.html').is_file():
        raise SystemExit('Сначала необходимо собрать offline_bundle.')
    # MIME-тип WebAssembly для браузера Windows.
    LocalHandler.extensions_map = {**LocalHandler.extensions_map, '.wasm': 'application/wasm'}
    handler = partial(LocalHandler, directory=str(SITE))
    with ThreadingHTTPServer(('127.0.0.1', 8765), handler) as server:
        url = 'http://127.0.0.1:8765/lab/index.html?path=synoptic.ipynb'
        print(f'Откройте {url}. Для остановки нажмите Ctrl+C.', flush=True)
        Timer(0.5, lambda: webbrowser.open(url)).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
