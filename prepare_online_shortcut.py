"""Создание ярлыка Windows после публикации GitHub Pages."""
import argparse
from pathlib import Path
from urllib.parse import urlparse

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('site_url', help='Корневой HTTPS-адрес опубликованного сайта')
args = parser.parse_args()
parsed = urlparse(args.site_url)
if parsed.scheme != 'https' or not parsed.netloc or parsed.query or parsed.fragment:
    parser.error('Укажите корневой HTTPS-адрес сайта без параметров')
url = args.site_url.rstrip('/') + '/lab/index.html?path=synoptic.ipynb'
path = Path(__file__).resolve().parent / 'Запуск мастер-класса.url'
path.write_text('[InternetShortcut]\nURL=' + url + '\n', encoding='utf-8')
print(path)
