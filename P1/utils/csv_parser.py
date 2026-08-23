# utils/csv_parser.py

import csv
from typing import List
from models.pair import GridLevel

def load_grid_levels(csv_path: str) -> List[GridLevel]:
    """
    Загружает уровни сетки из CSV файла.
    Ожидаемый формат: колонки 'Levels', 'Buy Price', 'Trade Amount', 'Sell Price'
    """
    levels = []

    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)

            for row in reader:
                try:
                    level = GridLevel(
                        level_id=int(row['Levels']),
                        buy_price=float(row['Buy Price']),
                        buy_amount_usdt=float(row['Trade Amount']),
                        sell_price=float(row['Sell Price'])
                    )
                    levels.append(level)
                except (ValueError, KeyError) as e:
                    print(f"Ошибка в строке {reader.line_num}: {e}")
                    continue

        return levels

    except FileNotFoundError:
        print(f"Файл не найден: {csv_path}")
        return []
    except Exception as e:
        print(f"Ошибка загрузки CSV: {e}")
        return []


def save_grid_levels(csv_path: str, levels: List[GridLevel]) -> bool:
    """
    Сохраняет уровни сетки в CSV файл.
    """
    try:
        with open(csv_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Levels', 'Buy Price', 'Trade Amount', 'Sell Price'])

            for level in levels:
                writer.writerow([
                    level.level_id,
                    level.buy_price,
                    level.buy_amount_usdt,
                    level.sell_price
                ])
        return True
    except Exception as e:
        print(f"Ошибка сохранения CSV: {e}")
        return False