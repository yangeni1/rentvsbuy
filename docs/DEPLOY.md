# Деплой RentVsBuy на PythonAnywhere

Инструкция рассчитана на бесплатный аккаунт PythonAnywhere и публичный репозиторий на GitHub. Все команды выполняются в Bash-консоли PythonAnywhere, кроме шагов с Git на локальной машине.

## 1. Подготовить репозиторий

Создать на GitHub публичный репозиторий `rentvsbuy` без README и без `.gitignore`. Затем в папке проекта выполнить:

```bash
git init
git branch -M main
git add .
git commit -m "Initial RentVsBuy project"
git remote add origin https://github.com/<username>/rentvsbuy.git
git push -u origin main
```

Проверить, что в репозиторий не попали `db.sqlite3`, `venv`, `.env`, `staticfiles` и `.ruff_cache`.

## 2. Установить проект на PythonAnywhere

1. Зарегистрироваться на pythonanywhere.com.
2. Открыть Dashboard → Consoles → Bash.
3. Выполнить:

```bash
git clone https://github.com/<username>/rentvsbuy.git
cd rentvsbuy
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Если `pip install` долго собирает pandas или plotly, проверить версию Python в веб-вкладке: нужна версия 3.10, 3.11 или 3.12. Для более новых версий может понадобиться обновить пины в `requirements.txt`.

## 3. Создать `.env` на сервере

Сгенерировать секретный ключ:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Создать файл `.env` в папке проекта:

```bash
cat > .env <<'EOF'
SECRET_KEY=вставить-сгенерированный-ключ
DEBUG=False
ALLOWED_HOSTS=username.pythonanywhere.com
CSRF_TRUSTED_ORIGINS=https://username.pythonanywhere.com
EOF
chmod 600 .env
```

Заменить `username` на свой логин PythonAnywhere. Файл `.env` не коммитится и читается через python-dotenv из `config/settings.py`.

## 4. Применить миграции и заполнить данные

```bash
source venv/bin/activate
python manage.py migrate
python manage.py seed_demo
python manage.py createsuperuser
python manage.py collectstatic --noinput
```

`collectstatic` скопирует статику Django Admin и стили проекта в `/home/username/rentvsbuy/staticfiles`.

## 5. Настроить веб-приложение

1. Открыть вкладку Web.
2. Нажать Add a new web app.
3. Выбрать Manual configuration.
4. Выбрать Python 3.10, 3.11 или 3.12.
5. В поле Source code указать `/home/username/rentvsbuy`.
6. В поле Working directory указать `/home/username/rentvsbuy`.
7. В Virtualenv указать `/home/username/rentvsbuy/venv`.
8. Открыть WSGI configuration file и заменить содержимое на:

```python
import os
import sys

path = '/home/username/rentvsbuy'
if path not in sys.path:
    sys.path.append(path)

os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'

from django.core.wsgi import get_wsgi_application

application = get_wsgi_application()
```

Заменить `username` на свой логин.

## 6. Настроить статику

В том же разделе Web открыть Static files и добавить строку:

| URL | Directory |
|---|---|
| `/static/` | `/home/username/rentvsbuy/staticfiles` |

Нажать Reload и открыть сайт `https://username.pythonanywhere.com`.

## 7. Проверить работу

- главная страница открывается и показывает три формы;
- кнопка «Рассчитать сценарий» создаёт расчёт и открывает страницу результата;
- графики Plotly загружаются, потому что библиотека берётся с CDN;
- страница `/history/` показывает 12 демо-расчётов, фильтры и сортировка работают;
- `/admin/` открывается под созданным администратором, поиск по моделям работает;
- несуществующий адрес возвращает страницу 404 без отладочной информации, значит `DEBUG=False`;
- CSS и стили админки отдаются из `/static/`.

Если сайт не открывается, открыть Error log в разделе Web. Частые причины: неверный путь в WSGI, не задан `ALLOWED_HOSTS`, не выполнен `collectstatic`, не активировано виртуальное окружение.

## 8. Обновление после изменений

```bash
cd /home/username/rentvsbuy
source venv/bin/activate
git pull
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
```

После этого нажать Reload во вкладке Web.

## 9. Что сделать после деплоя

1. Вставить ссылку на сайт в README.md вместо строки «добавить после деплоя».
2. Вставить ссылку на сайт в слайд «Ссылка на сайт» на ulearn.
3. Вставить ссылку на репозиторий в слайд «Репозиторий» на ulearn.
4. Отправить тему через форму https://forms.gle/5oLf5nzGLMy7CSDL7 до 31.12.2026 23:59.
5. Сделать скриншоты главной, результата и истории и положить в `docs/screenshots/`, если они изменились.
