# 

API для файлов.


Запуск проекта

Инструкция предназначена для windows и linux<br/>

1. Клонируйте репозиторий и откройте его в любом удобном для вас редакторе:

```
git clone https://github.com/Kiepon/fastapi_files.git
```

2. Установите виртуальное окружение:
```

Linux и Windows

python -m venv your_venv

``` 

3. Активируйте виртуальное окружение:
```
Linux:
source env/bin/activate 

Windows:
your_venv/Scripts/activate

```

4. Установите зависимости из файла requirements.txt:
```

Windows and linux:
pip install -r requirements.txt
```

5. Запустите проект:
```

Linux и Windows:
uvicorn app.main:app --reload

Если нужно указать конкретный порт, то команда будет следующая (пример порта: 8000):
uvicorn app.main:app --port <порт> --reload
```
