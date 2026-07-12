# Проект Blogicum

Блог, созданный на фреймворке Django. Проект позволяет публиковать посты, распределять их по категориям и просматривать информационные страницы.

Автор: Карина

---

## Технологии
* Python и Django
* Bootstrap
* Flake8
* Pytest

---

## Как запустить проект

1. Создать и включить виртуальное окружение:
   * На Windows:
     ```bash
     python -m venv venv
     source venv/Scripts/activate
     ```
   * На macOS/Linux:
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```

2. Установить необходимые зависимости:
   ```bash
   pip install -r requirements.txt

```

3. Выполнить миграции базы данных:
```bash
cd blogicum
python manage.py migrate

```


4. Запустить сервер разработки:
```bash
python manage.py runserver

```


После этого проект будет доступен по адресу: http://127.0.0.1:8000/

---

## Проверки и тесты

Все команды для проверок запускаются из корневой директории проекта.

* Запуск автоматических тестов:
```bash
pytest

```


* Проверка кода на соответствие стилю PEP8:
```bash
flake8 .

```



```

```
