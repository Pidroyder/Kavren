from dataclasses import dataclass, field
from typing import Any


@dataclass
class ParameterSpec:
    label_key: str
    kind: str
    minimum: float | None = None
    maximum: float | None = None
    options: tuple[str, ...] = ()
    hint_key: str | None = None


@dataclass
class CalculatorSpec:
    endpoint: str
    label_key: str
    required_fields: tuple[str, ...]
    optional_fields: tuple[str, ...] = ()
    param_map: dict[str, str] = field(default_factory=dict)
    option_overrides: dict[str, tuple[str, ...]] = field(default_factory=dict)
    metric_keys: tuple[str, ...] = ()
    result_fields: tuple[str, ...] = ()


@dataclass
class CalculationResult:
    calculator: str
    values: dict[str, Any]
    inputs: dict[str, Any]


@dataclass
class CalculationReport:
    results: list[CalculationResult] = field(default_factory=list)
    field_errors: list[str] = field(default_factory=list)
    errors: dict[str, str] = field(default_factory=dict)
    skipped: dict[str, list[str]] = field(default_factory=dict)


@dataclass
class MetricPoint:
    metric_key: str
    value: float
    created_at: str
    calculator: str = ''


@dataclass
class AppSettings:
    language: str = 'system'
    theme: str = 'Dark'


SEX_OPTIONS = ('female', 'male')
ACTIVITY_OPTIONS = ('sedentary', 'light', 'moderate', 'active', 'very_active')
WATER_ACTIVITY_OPTIONS = ('sedentary', 'active', 'athlete')
GOAL_OPTIONS = ('lose', 'mild_lose', 'maintain', 'mild_gain', 'gain')
PROTEIN_GOAL_OPTIONS = ('sedentary', 'active', 'build_muscle', 'athlete')
FORMULA_OPTIONS = ('mifflin_st_jeor', 'harris_benedict', 'katch_mcardle')
CALORIE_FORMULA_OPTIONS = ('mifflin_st_jeor', 'harris_benedict')
SPLIT_OPTIONS = ('balanced', 'low_carb', 'high_protein', 'high_carb')
CATEGORICAL_FIELDS = ('category', 'formula', 'split')

FIELD_ORDER = (
    'sex',
    'age',
    'weight_kg',
    'height_cm',
    'neck_cm',
    'waist_cm',
    'hip_cm',
    'activity',
    'activity_water',
    'goal',
    'goal_protein',
    'formula',
    'body_fat_pct',
    'calories',
    'split',
)
FIELD_SPECS = {
    'sex': ParameterSpec('field_sex', 'enum', options=SEX_OPTIONS),
    'age': ParameterSpec('field_age', 'number', 18, 120),
    'weight_kg': ParameterSpec('field_weight_kg', 'number', 20, 500),
    'height_cm': ParameterSpec('field_height_cm', 'number', 100, 250),
    'neck_cm': ParameterSpec('field_neck_cm', 'number', 20, 100),
    'waist_cm': ParameterSpec('field_waist_cm', 'number', 40, 250),
    'hip_cm': ParameterSpec(
        'field_hip_cm', 'number', 40, 250, hint_key='hint_hip_cm'
    ),
    'activity': ParameterSpec(
        'field_activity', 'enum', options=ACTIVITY_OPTIONS
    ),
    'activity_water': ParameterSpec(
        'field_activity_water', 'enum', options=WATER_ACTIVITY_OPTIONS
    ),
    'goal': ParameterSpec('field_goal', 'enum', options=GOAL_OPTIONS),
    'goal_protein': ParameterSpec(
        'field_goal_protein', 'enum', options=PROTEIN_GOAL_OPTIONS
    ),
    'formula': ParameterSpec(
        'field_formula',
        'enum',
        options=FORMULA_OPTIONS,
        hint_key='hint_formula',
    ),
    'body_fat_pct': ParameterSpec(
        'field_body_fat_pct',
        'number',
        2,
        70,
        hint_key='hint_body_fat_pct',
    ),
    'calories': ParameterSpec(
        'field_calories',
        'number',
        500,
        10000,
        hint_key='hint_calories',
    ),
    'split': ParameterSpec(
        'field_split', 'enum', options=SPLIT_OPTIONS, hint_key='hint_split'
    ),
}

CALCULATORS = {
    'bmi': CalculatorSpec(
        '/bmi',
        'calc_bmi',
        ('weight_kg', 'height_cm'),
        metric_keys=('bmi',),
        result_fields=('bmi', 'category'),
    ),
    'ideal_weight': CalculatorSpec(
        '/ideal-weight',
        'calc_ideal_weight',
        ('sex', 'height_cm'),
        ('weight_kg',),
        metric_keys=('ideal_weight_kg', 'adjusted_weight_kg'),
        result_fields=('ideal_weight_kg', 'adjusted_weight_kg'),
    ),
    'body_fat': CalculatorSpec(
        '/body-fat',
        'calc_body_fat',
        ('sex', 'height_cm', 'neck_cm', 'waist_cm'),
        ('hip_cm',),
        metric_keys=('body_fat_pct',),
        result_fields=('body_fat_pct',),
    ),
    'bmr': CalculatorSpec(
        '/bmr',
        'calc_bmr',
        ('sex', 'age', 'weight_kg', 'height_cm'),
        ('formula', 'body_fat_pct'),
        metric_keys=('bmr_kcal',),
        result_fields=('bmr_kcal', 'formula'),
    ),
    'tdee': CalculatorSpec(
        '/tdee',
        'calc_tdee',
        ('sex', 'age', 'weight_kg', 'height_cm', 'activity'),
        ('formula', 'body_fat_pct'),
        metric_keys=('bmr_kcal', 'tdee_kcal', 'activity_multiplier'),
        result_fields=(
            'bmr_kcal',
            'tdee_kcal',
            'activity_multiplier',
            'formula',
        ),
    ),
    'calorie_target': CalculatorSpec(
        '/calorie-target',
        'calc_calorie_target',
        ('sex', 'age', 'weight_kg', 'height_cm', 'activity', 'goal'),
        ('formula',),
        option_overrides={'formula': CALORIE_FORMULA_OPTIONS},
        metric_keys=('tdee_kcal', 'adjustment_kcal', 'target_kcal'),
        result_fields=('tdee_kcal', 'adjustment_kcal', 'target_kcal'),
    ),
    'macros': CalculatorSpec(
        '/macros',
        'calc_macros',
        ('calories',),
        ('split',),
        metric_keys=('protein_g', 'carbs_g', 'fat_g'),
        result_fields=('protein_g', 'carbs_g', 'fat_g', 'split'),
    ),
    'protein': CalculatorSpec(
        '/protein',
        'calc_protein',
        ('weight_kg', 'goal'),
        param_map={'goal': 'goal_protein'},
        metric_keys=('protein_g', 'g_per_kg'),
        result_fields=('protein_g', 'g_per_kg'),
    ),
    'water': CalculatorSpec(
        '/water',
        'calc_water',
        ('weight_kg', 'activity'),
        param_map={'activity': 'activity_water'},
        metric_keys=('water_ml', 'ml_per_kg'),
        result_fields=('water_ml', 'ml_per_kg'),
    ),
}

METRIC_ORDER = (
    'bmi',
    'body_fat_pct',
    'ideal_weight_kg',
    'adjusted_weight_kg',
    'bmr_kcal',
    'tdee_kcal',
    'activity_multiplier',
    'adjustment_kcal',
    'target_kcal',
    'protein_g',
    'carbs_g',
    'fat_g',
    'g_per_kg',
    'water_ml',
    'ml_per_kg',
)

DEFAULT_SETTINGS = AppSettings()
