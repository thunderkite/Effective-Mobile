> [!Важно] Работа будет произведена в WSL (Ubuntu)

Перед началом необходимо подготовить среду к работе:

- Установите nginx командой `sudo apt update && sudo apt install nginx -y`
- Установите python: `sudo apt install python3 -y`
- Установите Docker: https://docs.docker.com/engine/install/ubuntu/

# 1. Создание backend

## Http-сервер на python (http.server) + Dockerfile

### Написание сервера

Условия:

- Сервер должен отвечать на / текстом: "Hello from Effective Mobile!"
- Слушает порт 8080
- Не публикует порт наружу (доступ только из Docker-сети)

Используем базовый модуль `http.server`

```python
from http.server import HTTPServer, BaseHTTPRequestHandler

class MyHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Hello from Effective Mobile!")

server = HTTPServer(("0.0.0.0", 8080), MyHandler)
server.serve_forever()
```

Для понимания прочитайте вот эту статью (перевод официальной): https://pythondoc.ru/docs/python/3.10/library/http.server/

Давайте сперва проверим работоспособность нашего приложения, без упаковки в docker. Введем команду `python3 app.py` в терминал. Если увидите пустой терминал - не паникуйте! Сервер, скорее всего, запустился и ждет запросов.

Откроем браузер и перейдём на `http://localhost:8080`:

![[Pasted image 20260226154422.png]]

Поздравляю! Мы запустили http-server.

### Написание Dockerfile

```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY app.py /app/app.py

EXPOSE 8080

USER 1000:1000

ENTRYPOINT [ "python", "app.py" ]
```
Как работает каждая команда можете узнать тут: https://docs.docker.com/reference/dockerfile/
# 2. Настройка Nginx

## Конфигурационный файл

По условию Nginx должен выступать как reverse proxy - принимать запросы от пользователя на порт 80 и перенаправлять их на бэкенд.

```nginx
events {}

http {
    server {
        listen 80;

        location / {
            proxy_pass http://web:8080;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        }
    }
}
```

> [!Важно] Здесь `web` это имя сервиса из docker-compose.yml, не нужно писать `localhost`. Внутри контейнера `localhost` означает сам nginx, а не бэкенд.

# 3. Docker-сompose

Файл `docker-compose.yml` поднимает оба сервиса и связывает их в одну сеть:

```yaml
services:
  nginx:
    image: nginx:stable
    container_name: mynginx
    ports:
      - 80:80
    restart: unless-stopped // по желанию
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
    networks:
      - webnet
    depends_on:
      web:
        condition: service_healthy

  web:
    container_name: web
    build: ./backend
    networks:
      - webnet
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8080')"]
      interval: 10s
      timeout: 5s
      retries: 3

networks:
  webnet:
    driver: bridge
```

>[!Warning] Важный момент
>В этом `docker-compose.yml` мы пишем, что nginx запуститься только после того, как healthcheck бэкенда пройдёт успешно и тот стартанет.
# 4. Структура проекта

```
k8s/
├── backend/
│   ├── app.py
│   └── Dockerfile
├── nginx/
│   └── nginx.conf
└── docker-compose.yml
```

# 5. Запуск и проверка

Собрать и запустить:

```bash
docker compose up --build
```

Проверить работоспособность:

```bash
curl http://localhost
```

Ожидаемый ответ: `Hello from Effective Mobile!`

Схема выглядит так:
`Пользователь → localhost:80 → nginx → web:8080 → Python-сервер`

Проверить статус контейнеров:

```bash
docker ps
```

Посмотреть логи:

```bash
docker logs mynginx
docker logs web
```

> [!Примечание] При изменении кода или Dockerfile всегда используйте `--build`, иначе Docker запустит старый образ без ваших изменений.
