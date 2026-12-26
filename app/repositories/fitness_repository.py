from datetime import datetime
import json

from data_base.init_db import create_connection, init_schema
from models.fitness import (
    AppSettings,
    CALCULATORS,
    CalculationResult,
    MetricPoint,
)


class FitnessRepository:
    '''Хранит расчёты, историю показателей и настройки.'''
    def __init__(self, database_path=None):
        self.connection = create_connection(database_path)
        init_schema(self.connection)

    def save_result(self, result, created_at=None):
        timestamp = created_at or datetime.now().isoformat(timespec='seconds')
        calculator = CALCULATORS.get(result.calculator)
        metric_keys = calculator.metric_keys if calculator else ()
        cursor = self.connection.cursor()
        cursor.execute(
            'INSERT INTO calculations (created_at, calculator, inputs) '
            'VALUES (?, ?, ?)',
            (
                timestamp,
                result.calculator,
                json.dumps(result.inputs, sort_keys=True),
            ),
        )
        calculation_id = cursor.lastrowid
        for metric_key in metric_keys:
            value = result.values.get(metric_key)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                cursor.execute(
                    'INSERT INTO metrics '
                    '(calculation_id, metric_key, value, calculator, '
                    'created_at) VALUES (?, ?, ?, ?, ?)',
                    (
                        calculation_id,
                        metric_key,
                        float(value),
                        result.calculator,
                        timestamp,
                    ),
                )
        self.connection.commit()
        return calculation_id

    def save_results(self, results):
        timestamp = datetime.now().isoformat(timespec='seconds')
        for result in results:
            self.save_result(result, timestamp)

    def get_metric_history(self, metric_key):
        rows = self.connection.execute(
            'SELECT metric_key, value, created_at, calculator FROM metrics '
            'WHERE metric_key = ? ORDER BY created_at, id',
            (metric_key,),
        ).fetchall()
        return [
            MetricPoint(
                metric_key=row['metric_key'],
                value=row['value'],
                created_at=row['created_at'],
                calculator=row['calculator'],
            )
            for row in rows
        ]

    def get_available_metrics(self):
        rows = self.connection.execute(
            'SELECT DISTINCT metric_key FROM metrics ORDER BY metric_key'
        ).fetchall()
        return [row['metric_key'] for row in rows]

    def get_calculations(self, limit=100):
        rows = self.connection.execute(
            'SELECT id, created_at, calculator, inputs FROM calculations '
            'ORDER BY created_at DESC, id DESC LIMIT ?',
            (limit,),
        ).fetchall()
        calculations = {}
        for row in rows:
            calculations[row['id']] = {
                'created_at': row['created_at'],
                'calculator': row['calculator'],
                'inputs': json.loads(row['inputs']),
                'values': {},
            }
        if not calculations:
            return []
        placeholders = ','.join('?' for _ in calculations)
        metric_rows = self.connection.execute(
            'SELECT calculation_id, metric_key, value FROM metrics '
            f'WHERE calculation_id IN ({placeholders}) ORDER BY id',
            tuple(calculations),
        ).fetchall()
        for row in metric_rows:
            calculation = calculations[row['calculation_id']]
            calculation['values'][row['metric_key']] = row['value']
        return list(calculations.values())

    def clear_history(self):
        self.connection.execute('DELETE FROM metrics')
        self.connection.execute('DELETE FROM calculations')
        self.connection.commit()

    def get_settings(self):
        rows = self.connection.execute(
            'SELECT key, value FROM settings'
        ).fetchall()
        values = {row['key']: row['value'] for row in rows}
        return AppSettings(
            language=values.get('language', 'system'),
            theme=values.get('theme', 'Dark'),
        )

    def save_settings(self, settings):
        self.connection.execute(
            'INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)',
            ('language', settings.language),
        )
        self.connection.execute(
            'INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)',
            ('theme', settings.theme),
        )
        self.connection.commit()

    def close(self):
        self.connection.close()
