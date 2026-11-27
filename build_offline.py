"""Сборка автономного комплекта. Интернет нужен только на этапе сборки."""
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.request import urlretrieve

ROOT = Path(__file__).resolve().parent
CACHE = ROOT/'.cache'
BUNDLE = ROOT/'offline_bundle'
PYODIDE_URL = 'https://github.com/pyodide/pyodide/releases/download/0.27.6/pyodide-0.27.6.tar.bz2'


def run(*command):
    subprocess.run(command, cwd=ROOT, check=True)


if __name__ == '__main__':
    CACHE.mkdir(exist_ok=True)
    BUNDLE.mkdir(exist_ok=True)
    # Загрузка и проверка полного набора реальных данных.
    run(sys.executable, str(ROOT/'download_weather_data.py'))
    # Загрузка полного дистрибутива Pyodide; не зависеть от CDN при занятии.
    archive = CACHE/'pyodide-0.27.6.tar.bz2'
    if not archive.exists():
        temporary = archive.with_suffix('.tmp')
        print('Загрузка полного Pyodide...', flush=True)
        urlretrieve(PYODIDE_URL, temporary)
        temporary.replace(archive)
    # Подготовка отдельной папки контента с офлайн-настройкой по умолчанию.
    content = CACHE/'offline_contents'
    content.mkdir(exist_ok=True)
    for file in ('synoptic.ipynb', 'cities.csv', 'weather_history.csv', 'weather_history_metadata.json'):
        shutil.copy2(ROOT/'contents'/file, content/file)
    # Сборка того же ноутбука и локальных библиотек средствами JupyterLite.
    site = BUNDLE/'site'
    if site.exists():
        shutil.rmtree(site)
    cli = Path(sys.executable).parent / ('jupyter-lite.exe' if sys.platform == 'win32' else 'jupyter-lite')
    run(str(cli), 'build', '--contents', str(content),
        '--output-dir', str(site), '--pyodide', str(archive))
    for file in ('start_offline.py', 'start_offline.cmd'):
        shutil.copy2(ROOT/file, BUNDLE/file)
    assert (site/'lab'/'index.html').is_file()
    assert (site/'files'/'weather_history.csv').is_file()
    print('Сборка готова:', BUNDLE)
    print('Проверка в браузере без интернета обязательна перед распространением.')
