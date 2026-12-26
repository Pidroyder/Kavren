from datetime import datetime
import locale

try:
    from jnius import autoclass
except ImportError:
    autoclass = None

TRANSLATIONS = {
    'app_title': {'ru': 'Kavren', 'en': 'Kavren'},
    'nav_calculator': {'ru': 'Расчёт', 'en': 'Calculate'},
    'nav_statistics': {'ru': 'Статистика', 'en': 'Statistics'},
    'nav_settings': {'ru': 'Настройки', 'en': 'Settings'},
    'calc_screen_title': {
        'ru': 'Параметры и расчёт',
        'en': 'Parameters and calculation',
    },
    'form_hint': {
        'ru': (
            'Заполните известные параметры; поля «необязательно» '
            'можно пропустить'
        ),
        'en': 'Fill in known fields; optional fields can be skipped',
    },
    'calc_button': {'ru': 'Рассчитать всё', 'en': 'Calculate all'},
    'results_title': {'ru': 'Результаты', 'en': 'Results'},
    'results_empty': {
        'ru': 'Заполните параметры и нажмите «Рассчитать всё»',
        'en': 'Fill in the fields and tap Calculate all',
    },
    'results_saved': {
        'ru': 'Результаты сохранены в статистику',
        'en': 'Results saved to statistics',
    },
    'skipped_title': {
        'ru': 'Пропущено (не хватает параметров)',
        'en': 'Skipped (missing parameters)',
    },
    'errors_title': {'ru': 'Ошибки', 'en': 'Errors'},
    'save_error': {
        'ru': 'Не удалось сохранить результаты',
        'en': 'Could not save results',
    },
    'missing_params': {
        'ru': 'Не хватает: {params}',
        'en': 'Missing: {params}',
    },
    'api_error': {'ru': 'Ошибка API: {detail}', 'en': 'API error: {detail}'},
    'network_error': {
        'ru': 'Нет связи с API',
        'en': 'Cannot reach the API',
    },
    'rate_limit_error': {
        'ru': 'Слишком много запросов, повторите позже',
        'en': 'Too many requests, try again later',
    },
    'no_calculations': {
        'ru': 'Нет данных для расчёта',
        'en': 'No calculator could run',
    },
    'field_sex': {'ru': 'Пол', 'en': 'Gender'},
    'field_age': {'ru': 'Возраст (лет)', 'en': 'Age (years)'},
    'field_weight_kg': {'ru': 'Вес (кг)', 'en': 'Weight (kg)'},
    'field_height_cm': {'ru': 'Рост (см)', 'en': 'Height (cm)'},
    'field_neck_cm': {'ru': 'Шея (см)', 'en': 'Neck (cm)'},
    'field_waist_cm': {'ru': 'Талия (см)', 'en': 'Waist (cm)'},
    'field_hip_cm': {'ru': 'Бёдра (см)', 'en': 'Hips (cm)'},
    'field_activity': {
        'ru': 'Активность (общая)',
        'en': 'Activity (general)',
    },
    'field_activity_water': {
        'ru': 'Активность (для воды)',
        'en': 'Activity (water)',
    },
    'field_goal': {
        'ru': 'Цель по калориям',
        'en': 'Calorie goal',
    },
    'field_goal_protein': {
        'ru': 'Цель по белку',
        'en': 'Protein goal',
    },
    'field_formula': {'ru': 'Формула BMR', 'en': 'BMR formula'},
    'field_body_fat_pct': {
        'ru': 'Процент жира (%)',
        'en': 'Body fat (%)',
    },
    'field_calories': {
        'ru': 'Калории (ккал)',
        'en': 'Calories (kcal)',
    },
    'field_split': {
        'ru': 'Соотношение БЖУ',
        'en': 'Macro split',
    },
    'hint_hip_cm': {
        'ru': 'Необязательно (нужно для женщин)',
        'en': 'Optional (required for females)',
    },
    'hint_formula': {
        'ru': (
            'Необязательно. BMR — базовый обмен: расход энергии '
            'организма в покое'
        ),
        'en': (
            'Optional. BMR is basal metabolic rate: energy spent at rest'
        ),
    },
    'hint_body_fat_pct': {
        'ru': (
            'Необязательно; заполняется автоматически из расчёта '
            'процента жира'
        ),
        'en': 'Optional; filled automatically from body fat calculation',
    },
    'hint_calories': {
        'ru': (
            'Для расчёта БЖУ; заполняется автоматически из цели по '
            'калориям или введите своё значение'
        ),
        'en': (
            'For macros; filled automatically from calorie target or '
            'enter your own value'
        ),
    },
    'hint_split': {
        'ru': 'Необязательно; соотношение белков, жиров и углеводов',
        'en': 'Optional; ratio of protein, fat and carbs',
    },
    'option_none': {'ru': 'Не выбрано', 'en': 'Not selected'},
    'option_female': {'ru': 'Женский', 'en': 'Female'},
    'option_male': {'ru': 'Мужской', 'en': 'Male'},
    'option_sedentary': {'ru': 'Сидячий', 'en': 'Sedentary'},
    'option_light': {'ru': 'Лёгкая', 'en': 'Light'},
    'option_moderate': {'ru': 'Умеренная', 'en': 'Moderate'},
    'option_active': {'ru': 'Активная', 'en': 'Active'},
    'option_very_active': {
        'ru': 'Очень активная',
        'en': 'Very active',
    },
    'option_athlete': {'ru': 'Спортсмен', 'en': 'Athlete'},
    'option_lose': {'ru': 'Похудение', 'en': 'Lose'},
    'option_mild_lose': {
        'ru': 'Лёгкое похудение',
        'en': 'Mild lose',
    },
    'option_maintain': {'ru': 'Поддержание', 'en': 'Maintain'},
    'option_mild_gain': {'ru': 'Лёгкий набор', 'en': 'Mild gain'},
    'option_gain': {'ru': 'Набор веса', 'en': 'Gain'},
    'option_build_muscle': {
        'ru': 'Набор мышц',
        'en': 'Build muscle',
    },
    'option_mifflin_st_jeor': {
        'ru': 'Миффлин — Сент-Джор',
        'en': 'Mifflin-St Jeor',
    },
    'option_harris_benedict': {
        'ru': 'Харрис — Бенедикт',
        'en': 'Harris-Benedict',
    },
    'option_katch_mcardle': {
        'ru': 'Поправка на жир',
        'en': 'Katch-McArdle',
    },
    'option_balanced': {
        'ru': 'Сбалансированное',
        'en': 'Balanced',
    },
    'option_low_carb': {
        'ru': 'Низкоуглеводное',
        'en': 'Low carb',
    },
    'option_high_protein': {
        'ru': 'Высокобелковое',
        'en': 'High protein',
    },
    'option_high_carb': {
        'ru': 'Высокоуглеводное',
        'en': 'High carb',
    },
    'option_underweight': {
        'ru': 'Недостаточный вес',
        'en': 'Underweight',
    },
    'option_normal': {'ru': 'Норма', 'en': 'Normal'},
    'option_overweight': {
        'ru': 'Избыточный вес',
        'en': 'Overweight',
    },
    'option_obese': {'ru': 'Ожирение', 'en': 'Obese'},
    'label_category': {'ru': 'Категория', 'en': 'Category'},
    'label_formula': {'ru': 'Формула', 'en': 'Formula'},
    'label_split': {'ru': 'Распределение', 'en': 'Split'},
    'calc_bmi': {
        'ru': 'Индекс массы тела (BMI)',
        'en': 'Body Mass Index (BMI)',
    },
    'calc_ideal_weight': {
        'ru': 'Идеальный вес',
        'en': 'Ideal weight',
    },
    'calc_body_fat': {
        'ru': 'Процент жира (ВМС)',
        'en': 'Body-fat percentage (Navy)',
    },
    'calc_bmr': {
        'ru': 'Базовый обмен (BMR)',
        'en': 'Basal metabolic rate (BMR)',
    },
    'calc_tdee': {
        'ru': 'Суточные затраты (TDEE)',
        'en': 'Total daily energy expenditure (TDEE)',
    },
    'calc_calorie_target': {
        'ru': 'Цель по калориям',
        'en': 'Daily calorie target',
    },
    'calc_macros': {
        'ru': 'БЖУ в граммах',
        'en': 'Macronutrient grams',
    },
    'calc_protein': {
        'ru': 'Цель по белку',
        'en': 'Daily protein target',
    },
    'calc_water': {
        'ru': 'Вода в день',
        'en': 'Daily water intake',
    },
    'metric_bmi': {'ru': 'BMI', 'en': 'BMI'},
    'metric_body_fat_pct': {
        'ru': 'Процент жира (%)',
        'en': 'Body fat (%)',
    },
    'metric_ideal_weight_kg': {
        'ru': 'Идеальный вес (кг)',
        'en': 'Ideal weight (kg)',
    },
    'metric_adjusted_weight_kg': {
        'ru': 'Скорректированный вес (кг)',
        'en': 'Adjusted weight (kg)',
    },
    'metric_bmr_kcal': {
        'ru': 'BMR — базовый обмен (ккал)',
        'en': 'BMR — basal metabolic rate (kcal)',
    },
    'metric_tdee_kcal': {'ru': 'TDEE (ккал)', 'en': 'TDEE (kcal)'},
    'metric_activity_multiplier': {
        'ru': 'Коэффициент активности',
        'en': 'Activity multiplier',
    },
    'metric_adjustment_kcal': {
        'ru': 'Коррекция калорий (ккал)',
        'en': 'Calorie adjustment (kcal)',
    },
    'metric_target_kcal': {
        'ru': 'Цель по калориям (ккал)',
        'en': 'Calorie target (kcal)',
    },
    'metric_protein_g': {'ru': 'Белки (г)', 'en': 'Protein (g)'},
    'metric_carbs_g': {'ru': 'Углеводы (г)', 'en': 'Carbs (g)'},
    'metric_fat_g': {'ru': 'Жиры (г)', 'en': 'Fat (g)'},
    'metric_g_per_kg': {
        'ru': 'Белок на кг (г/кг)',
        'en': 'Protein per kg (g/kg)',
    },
    'metric_water_ml': {'ru': 'Вода (мл)', 'en': 'Water (ml)'},
    'metric_ml_per_kg': {
        'ru': 'Вода на кг (мл/кг)',
        'en': 'Water per kg (ml/kg)',
    },
    'stats_screen_title': {
        'ru': 'Статистика параметров',
        'en': 'Parameter statistics',
    },
    'stats_metric_selector': {
        'ru': 'Показатель: {name}',
        'en': 'Metric: {name}',
    },
    'stats_all_metrics': {
        'ru': 'Все показатели',
        'en': 'All metrics',
    },
    'stats_clear_history': {
        'ru': 'Очистить историю',
        'en': 'Clear history',
    },
    'stats_history_cleared': {
        'ru': 'История очищена',
        'en': 'History cleared',
    },
    'stats_empty': {
        'ru': 'Пока нет сохранённых результатов',
        'en': 'No saved results yet',
    },
    'stats_last': {
        'ru': 'Последнее: {value}',
        'en': 'Latest: {value}',
    },
    'stats_min': {'ru': 'Мин: {value}', 'en': 'Min: {value}'},
    'stats_max': {'ru': 'Макс: {value}', 'en': 'Max: {value}'},
    'stats_avg': {'ru': 'Среднее: {value}', 'en': 'Average: {value}'},
    'stats_count': {'ru': 'Замеров: {count}', 'en': 'Entries: {count}'},
    'stats_sources': {
        'ru': 'Источники: {sources}',
        'en': 'Sources: {sources}',
    },
    'settings_screen_title': {
        'ru': 'Настройки',
        'en': 'Settings',
    },
    'settings_language': {'ru': 'Язык', 'en': 'Language'},
    'settings_dark': {'ru': 'Тёмная', 'en': 'Dark'},
    'settings_light': {'ru': 'Светлая', 'en': 'Light'},
    'settings_theme': {'ru': 'Тема', 'en': 'Theme'},
    'settings_github': {'ru': 'Открыть GitHub', 'en': 'Open GitHub'},
    'lang_ru': {'ru': 'Русский', 'en': 'Russian'},
    'lang_en': {'ru': 'Английский', 'en': 'English'},
    'validation_number': {
        'ru': '{label}: введите число',
        'en': '{label}: enter a number',
    },
    'validation_range': {
        'ru': '{label}: от {minimum} до {maximum}',
        'en': '{label}: from {minimum} to {maximum}',
    },
    'validation_option': {
        'ru': '{label}: неверное значение',
        'en': '{label}: invalid value',
    },
}


def detect_system_language():
    if autoclass is not None:
        try:
            java_locale = (
                autoclass('java.util.Locale').getDefault().getLanguage()
            )
            if java_locale:
                return 'ru' if str(java_locale).startswith('ru') else 'en'
        except Exception:
            pass
    system_locale = locale.getdefaultlocale()[0] or ''
    return 'ru' if system_locale.lower().startswith('ru') else 'en'


def resolve_language(language):
    if language == 'system':
        return detect_system_language()
    return language if language in ('ru', 'en') else 'en'


def translate(key, language='en', **values):
    entry = TRANSLATIONS.get(key, {})
    template = entry.get(language, entry.get('en', key))
    return template.format(**values) if values else template


def format_number(value):
    if value is None:
        return ''
    number = float(value)
    if abs(number - round(number)) < 1e-9:
        return str(int(round(number)))
    return f'{number:.2f}'.rstrip('0').rstrip('.')


def format_datetime(timestamp):
    try:
        return datetime.fromisoformat(timestamp).strftime('%d.%m.%y %H:%M')
    except ValueError:
        return timestamp
