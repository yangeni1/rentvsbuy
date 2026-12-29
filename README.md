# RentVsBuy

RentVsBuy сравнивает аренду и покупку жилья в ипотеку на одном горизонте. Сервис учитывает цену квартиры, первоначальный взнос, ставку, срок, аренду, доход, расходы, рост цен, инвестиции и инфляцию, а затем показывает платёж, точку безубыточности, чистое состояние и рекомендацию.

Ссылка на работающий сайт: добавить после деплоя, до 21.01.2027.

## Скриншоты

![Калькулятор RentVsBuy](docs/screenshots/index.png)

![Страница результата](docs/screenshots/result.png)

![История расчётов](docs/screenshots/history.png)

## Технологии

- Python 3.10+ (проверено на 3.12.3)
- Django 4.2.30
- pandas 2.2.3
- Plotly 5.24.1
- Bootstrap 5.3.3
- SQLite
- python-dotenv 1.0.1
- Ruff 0.17.8
- GitHub Actions

## Что умеет сервис

- принимает три формы с серверной валидацией: объект, ипотека, аренда и бюджет;
- строит график амортизации и считает аннуитетный платёж;
- проверяет доступность покупки по доле дохода и резервному фонду;
- рассчитывает два сценария по месяцам, чистое состояние, точку безубыточности, NPV и реальную разницу;
- показывает рекомендацию «Покупать», «Арендовать» или «Пока не по карману»;
- строит график чистого состояния, структуру платежа и тепловую карту чувствительности к ставке и горизонту;
- сохраняет расчёты и показывает историю с фильтрами, сортировкой, средними значениями и пагинацией;
- сравнивает два сохранённых расчёта по платежу, безубыточности, чистому состоянию и NPV;
- отдаёт JSON API со списком расчётов, фильтрами по городу и рекомендации, сортировкой, пагинацией и деталями расчёта;
- выгружает расчёт в CSV с параметрами, метриками, сеткой чувствительности и серией по месяцам;
- отдаёт все четыре модели в Django Admin с поиском и фильтрами.

## Как запустить проект локально

```bash
git clone https://github.com/yangeni1/rentvsbuy.git
cd rentvsbuy
python -m venv venv
```

Активировать окружение:

```powershell
venv\Scripts\activate
```

```bash
source venv/bin/activate
```

Установить зависимости и создать настройки:

```bash
pip install -r requirements.txt
copy .env.example .env
```

На Linux или macOS вместо `copy` выполнить `cp .env.example .env`. В `.env` заменить `SECRET_KEY` на длинную случайную строку и оставить `DEBUG=True` для локального запуска.

Применить миграции, заполнить демо-данные и создать администратора:

```bash
python manage.py migrate
python manage.py seed_demo
python manage.py createsuperuser
python manage.py runserver
```

Сайт откроется по адресу http://127.0.0.1:8000/. Админка доступна по адресу http://127.0.0.1:8000/admin/.

Команда `python manage.py seed_demo --reset` удаляет старые демо-записи и создаёт 12 сценариев заново. В демо-данных 8 расчётов с рекомендацией «Покупать», 3 с рекомендацией «Арендовать» и 1 с рекомендацией «Пока не по карману». Логин и пароль администратора в репозиторий не входят: администратор создаётся командой `createsuperuser`.

## Проверка

```bash
python manage.py test
python -m ruff check .
python tools/check_project.py
```

Тесты покрывают калькулятор, NPV, чувствительность, валидацию моделей и форм, представления, фильтры истории, админку, CSV-экспорт и команду заполнения. Скрипт `tools/check_project.py` проверяет структуру репозитория и обязательные настройки по критериям курса.

## JSON API

Список расчётов доступен без авторизации по адресу `/api/calculations/`. Поддерживаются параметры `city`, `recommendation`, `sort`, `page` и `page_size` (от 1 до 50). Для `sort` доступны `created_at`, `-created_at`, `difference`, `-difference`, `monthly_payment` и `-monthly_payment`.

```text
/api/calculations/?city=Казань&recommendation=Покупать&sort=-difference&page=1&page_size=10
/api/calculations/42/
```

Ответ списка содержит `count`, `page`, `page_size`, `pages` и массив `results`. Детальный ответ дополнительно содержит параметры ипотеки, сценария аренды и полный сохранённый результат расчёта.

## Экспорт расчёта в CSV

На странице результата кнопка «Экспорт CSV» скачивает файл `calculation-<id>.csv`. Файл в кодировке UTF-8 с BOM и разделителем `;` открывается в Excel без настройки импорта. Внутри параметры расчёта, основные метрики, сетка чувствительности к ставке и горизонту и серия по месяцам.

```text
/result/42/export.csv
```

Экспорт доступен без авторизации и не меняет сохранённый расчёт.

## Деплой

Пошаговая инструкция для PythonAnywhere лежит в [docs/DEPLOY.md](docs/DEPLOY.md). Перед публикацией нужно задать `SECRET_KEY`, `DEBUG=False`, `ALLOWED_HOSTS` со своим доменом, выполнить миграции, `seed_demo`, `collectstatic` и прописать WSGI-файл.

## Структура проекта

```text
rentvsbuy/
├── config/                  настройки, URL и WSGI
├── core/
│   ├── management/commands/seed_demo.py
│   ├── migrations/
│   ├── services/
│   │   ├── calculator.py    расчёт без зависимостей от Django
│   │   ├── comparison.py    разница показателей двух расчётов
│   │   ├── api.py           сериализация для JSON API
│   │   ├── export.py        выгрузка расчёта в CSV
│   │   └── charts.py        графики Plotly
│   ├── static/core/css/style.css
│   ├── templates/core/      base, index, result, history, compare, about
│   ├── tests/               86 тестов
│   ├── admin.py
│   ├── forms.py
│   ├── models.py
│   ├── urls.py
│   └── views.py
├── docs/
│   ├── DEPLOY.md
│   └── screenshots/
├── tools/check_project.py
├── .env.example
├── .gitignore
├── README.md
├── TZ.md
├── requirements.txt
├── requirements-dev.txt
└── pyproject.toml
```

## Автор

Учебный проект по курсу Python, ИРИТ-РТФ, 2026.
