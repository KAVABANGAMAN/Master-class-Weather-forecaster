"""Скачивание реального исторического реанализа Open-Meteo для 52 городов."""
import argparse
import csv
import datetime as dt
import json
import math
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
START_DATE = '2022-01-01'
END_DATE = '2024-12-31'
API = 'https://archive-api.open-meteo.com/v1/archive'


def expected_dates():
    start = dt.date.fromisoformat(START_DATE)
    end = dt.date.fromisoformat(END_DATE)
    return [(start + dt.timedelta(days=i)).isoformat() for i in range((end-start).days+1)]


def validate(payload):
    daily = payload['daily']
    dates = daily['time']
    temperatures = daily['temperature_2m_max']
    if dates != expected_dates() or len(temperatures) != len(dates):
        raise ValueError('Неполный или нарушенный календарь данных')
    if payload['daily_units']['temperature_2m_max'] != '°C':
        raise ValueError('Единицы температуры не совпадают')
    if any(not isinstance(value, (int, float)) or not math.isfinite(value) for value in temperatures):
        raise ValueError('Пропуски или некорректные температуры')
    return dates, temperatures


def download(url):
    for attempt in range(3):
        try:
            with urlopen(url, timeout=60) as response:
                payload = json.load(response)
            validate(payload)
            return payload
        except Exception as error:
            if attempt == 2:
                raise RuntimeError(f'Не удалось получить {url}: {error}') from error
            time.sleep(3 * (attempt+1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=ROOT/'contents')
    args = parser.parse_args()
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    cache = ROOT/'.cache'/'weather'
    cache.mkdir(parents=True, exist_ok=True)
    with (ROOT/'contents'/'cities.csv').open(encoding='utf-8', newline='') as source:
        cities = list(csv.DictReader(source))
    assert len(cities) == len({row['city'] for row in cities}) == 52
    all_rows = []
    metadata = []
    for index, city in enumerate(cities, 1):
        query = urlencode({'latitude': city['latitude'], 'longitude': city['longitude'],
                           'start_date': START_DATE, 'end_date': END_DATE,
                           'daily': 'temperature_2m_max', 'timezone': 'auto',
                           'temperature_unit': 'celsius', 'models': 'era5_land'})
        url = API + '?' + query
        cache_file = cache/f'{index:02d}.json'
        payload = None
        if cache_file.exists():
            try:
                cached = json.loads(cache_file.read_text(encoding='utf-8'))
                if cached['url'] == url:
                    validate(cached['payload'])
                    payload = cached['payload']
                    retrieved_at = cached['retrieved_at']
            except (ValueError, KeyError, TypeError):
                pass
        if payload is None:
            payload = download(url)
            retrieved_at = dt.datetime.now(dt.timezone.utc).isoformat()
            cache_file.write_text(json.dumps({'url': url, 'retrieved_at': retrieved_at, 'payload': payload}, ensure_ascii=False), encoding='utf-8')
            time.sleep(0.25)
        dates, temperatures = validate(payload)
        all_rows.extend((city['city'], date, value) for date, value in zip(dates, temperatures))
        metadata.append({'city': city['city'], 'request_url': url, 'retrieved_at': retrieved_at,
                         'grid_latitude': payload['latitude'], 'grid_longitude': payload['longitude'],
                         'timezone': payload['timezone']})
        print(f'[{index}/52] {city["city"]}: {len(dates)} дней', flush=True)
    assert len(all_rows) == 52 * 1096
    temporary_file = output/'weather_history.csv.tmp'
    with temporary_file.open('w', encoding='utf-8', newline='') as target:
        writer = csv.writer(target)
        writer.writerow(['city', 'date', 'temperature_max'])
        writer.writerows(all_rows)
    temporary_file.replace(output/'weather_history.csv')
    (output/'weather_history_metadata.json').write_text(json.dumps({
        'source': 'https://open-meteo.com/en/docs/historical-weather-api',
        'license': 'CC BY 4.0', 'model': 'ERA5-Land', 'unit': '°C',
        'start_date': START_DATE, 'end_date': END_DATE, 'locations': metadata
    }, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Готово: {len(all_rows)} реальных записей в {output}')


if __name__ == '__main__':
    main()
