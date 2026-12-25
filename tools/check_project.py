import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
os.environ.setdefault('SECRET_KEY', 'check-project-only-local-key')
os.environ.setdefault('DEBUG', 'False')
os.environ.setdefault('ALLOWED_HOSTS', '127.0.0.1,localhost,testserver')
sys.path.insert(0, str(ROOT))

import django
django.setup()

from django.contrib import admin
from django.db import models
from django.forms import ModelForm
from django.urls import reverse

from core import forms
from core.management.commands.seed_demo import DEMO_SCENARIOS
from core.models import Calculation, Mortgage, Property, RentScenario

OK = 'OK'
FAIL = 'FAIL'
WARN = 'WARN'
results = []


def check(condition, message):
    results.append((OK if condition else FAIL, message))


def warn(condition, message):
    results.append((OK if condition else WARN, message))


def read(relative_path):
    return (ROOT / relative_path).read_text(encoding='utf-8')


def text_files(patterns):
    files = []
    for pattern in patterns:
        files.extend(ROOT.glob(pattern))
    return sorted(set(files))


required_files = [
    'manage.py',
    'README.md',
    'TZ.md',
    'requirements.txt',
    'requirements-dev.txt',
    '.gitignore',
    '.env.example',
    'pyproject.toml',
    '.github/workflows/ci.yml',
    'docs/DEPLOY.md',
    'config/settings.py',
    'core/models.py',
    'core/forms.py',
    'core/views.py',
    'core/admin.py',
    'core/urls.py',
    'core/services/calculator.py',
    'core/services/charts.py',
    'core/templatetags/formatting.py',
    'core/management/commands/seed_demo.py',
    'core/templates/core/base.html',
    'core/templates/core/index.html',
    'core/templates/core/result.html',
    'core/templates/core/history.html',
    'core/templates/core/about.html',
    'core/static/core/css/style.css',
]
for file_name in required_files:
    check((ROOT / file_name).exists(), f'required file exists: {file_name}')

expected_models = [Property, Mortgage, RentScenario, Calculation]
check(all(issubclass(model, models.Model) for model in expected_models), 'four custom models are defined')
check(len(expected_models) >= 3, 'at least three models')
check(Property._meta.related_objects, 'Property has related objects')
check(any(field.remote_field and field.remote_field.model is Property for field in Mortgage._meta.fields), 'Mortgage links to Property')
check(any(field.remote_field and field.remote_field.model is Property for field in RentScenario._meta.fields), 'RentScenario links to Property')
check(any(field.remote_field and field.remote_field.model is Mortgage for field in Calculation._meta.fields), 'Calculation links to Mortgage')
check(any(field.remote_field and field.remote_field.model is RentScenario for field in Calculation._meta.fields), 'Calculation links to RentScenario')
check((ROOT / 'core/migrations/0001_initial.py').exists(), 'initial migration exists')

for model in expected_models:
    check(admin.site.is_registered(model), f'{model.__name__} is registered in admin')
    model_admin = admin.site._registry[model]
    check(bool(model_admin.list_display), f'{model.__name__} admin has list_display')
    check(bool(model_admin.search_fields), f'{model.__name__} admin has search_fields')

expected_forms = [forms.PropertyForm, forms.MortgageForm, forms.RentScenarioForm]
check(all(issubclass(form, ModelForm) for form in expected_forms), 'three ModelForm classes are defined')
check('def clean' in read('core/forms.py'), 'forms contain custom server-side validation')
check('def clean_down_payment' in read('core/forms.py'), 'down payment validation is present')
check('def clean' in read('core/models.py'), 'models validate cross-field rules in clean')
check('CheckConstraint' in read('core/models.py'), 'models declare database constraints')

calculator_source = read('core/services/calculator.py')
check('django' not in calculator_source.lower(), 'calculator has no Django dependency')
check('pandas' in calculator_source, 'calculator uses pandas')
check('RentVsBuyCalculator' in calculator_source, 'calculator service class exists')
check('npv_difference' in calculator_source, 'calculator computes NPV')
check('sensitivity' in calculator_source, 'calculator computes sensitivity')

check(10 <= len(DEMO_SCENARIOS) <= 15, 'seed_demo contains 10 to 15 demo scenarios')
check(len(DEMO_SCENARIOS) == 12, 'seed_demo defines exactly 12 scenarios')

check('{% extends' in read('core/templates/core/index.html'), 'index template extends base')
check('{% extends' in read('core/templates/core/result.html'), 'result template extends base')
check('{% extends' in read('core/templates/core/history.html'), 'history template extends base')
check('{% extends' in read('core/templates/core/about.html'), 'about template extends base')
check('{% csrf_token %}' in read('core/templates/core/index.html'), 'form includes CSRF token')
check('plotly' in read('core/templates/core/result.html'), 'result page loads Plotly')

readme = read('README.md')
tz = read('TZ.md')
for section in ('Технологии', 'Скриншоты', 'Как запустить проект локально', 'Деплой'):
    check(section in readme, f'README contains section: {section}')
for library in ('Django', 'pandas', 'Plotly'):
    check(library in readme, f'README names library: {library}')
check('seed_demo --reset' in readme, 'README documents demo data reset')
check('createsuperuser' in readme, 'README documents admin creation')
for section in ('Техническое задание', 'Модели данных', 'Роли', 'MVP', 'Pandas', 'Plotly'):
    check(section in tz, f'TZ contains section or term: {section}')
check('erDiagram' in tz, 'TZ contains ER diagram')
check('Пользовательские сценарии' in tz, 'TZ contains user stories')
check('Алгоритм расчёта' in tz, 'TZ contains algorithm description')

gitignore = read('.gitignore')
for pattern in ('db.sqlite3', 'venv/', '.env', '__pycache__/', 'staticfiles/'):
    check(pattern in gitignore, f'.gitignore contains: {pattern}')

settings_source = read('config/settings.py')
check("os.environ['SECRET_KEY']" in settings_source, 'SECRET_KEY is read from environment without a hardcoded fallback')
check("os.environ.get('DEBUG', 'False')" in settings_source, 'DEBUG defaults to False')
check('ALLOWED_HOSTS' in settings_source and 'os.environ' in settings_source, 'ALLOWED_HOSTS is configured from environment')
check('STATIC_ROOT' in settings_source, 'STATIC_ROOT is configured')
check('SECURE_SSL_REDIRECT' in settings_source, 'HTTPS settings are enabled for production')
check('SESSION_COOKIE_SECURE' in settings_source, 'session cookie is secure in production')
check('load_dotenv' in settings_source, 'settings load local .env file')
check('@csrf_exempt' not in read('core/views.py'), 'views do not disable CSRF')

production_python = text_files(['core/*.py', 'core/services/*.py', 'core/management/commands/*.py', 'core/templatetags/*.py', 'config/*.py'])
print_calls = []
for path in production_python:
    if 'migrations' in path.parts or 'tests' in path.parts:
        continue
    for line_number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), start=1):
        if re.match(r'^\s*print\(', line):
            print_calls.append(f'{path.relative_to(ROOT)}:{line_number}')
check(not print_calls, 'no debug print calls in production Python files')

test_files = list((ROOT / 'core/tests').glob('test_*.py'))
test_methods = sum(
    len(re.findall(r'^\s+def test_', path.read_text(encoding='utf-8'), flags=re.MULTILINE))
    for path in test_files
)
check(len(test_files) >= 4, 'test modules are present')
check(test_methods >= 30, f'test suite has at least 30 tests (found {test_methods})')

for url_name, args in (
    ('core:index', []),
    ('core:result', [1]),
    ('core:history', []),
    ('core:about', []),
    ('admin:index', []),
):
    try:
        resolved = reverse(url_name, args=args)
        check(bool(resolved), f'URL resolves: {url_name}')
    except Exception as error:
        check(False, f'URL resolves: {url_name} ({error})')

try:
    tracked = subprocess.run(
        ['git', 'ls-files'],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
except (OSError, subprocess.CalledProcessError):
    tracked = None

if tracked is None:
    warn(False, 'git repository is not initialized yet, tracked files were not checked')
else:
    forbidden_parts = {'venv', '.venv', 'env', 'staticfiles', '__pycache__', '.ruff_cache', '.pytest_cache', 'media'}
    bad_tracked = []
    for tracked_file in tracked:
        path = Path(tracked_file)
        if path.name in {'db.sqlite3', '.env'} and path.name != '.env.example':
            bad_tracked.append(tracked_file)
        if forbidden_parts.intersection(path.parts):
            bad_tracked.append(tracked_file)
    check(not bad_tracked, f'no database, secrets, venv or caches are tracked in git ({len(bad_tracked)} found)')
    check(len(tracked) > 0, 'git repository has tracked files')

try:
    database_count = Calculation.objects.count()
    check(database_count == 0 or 10 <= database_count <= 15, f'local database has 0 or 10-15 calculations ({database_count})')
    if database_count:
        recommendations = set(Calculation.objects.values_list('recommendation', flat=True))
        check(len(recommendations) == 3, 'demo data contains all three recommendation types')
        warn(False if database_count != 12 else True, f'local database contains 12 demo calculations ({database_count})')
except Exception as error:
    warn(False, f'local database is not available for inspection ({error})')

failures = [item for item in results if item[0] == FAIL]
warnings = [item for item in results if item[0] == WARN]
for status, message in results:
    if status != OK:
        print(f'[{status}] {message}')
print(f'Passed: {len(results) - len(failures) - len(warnings)}, warnings: {len(warnings)}, failed: {len(failures)}')
sys.exit(1 if failures else 0)
