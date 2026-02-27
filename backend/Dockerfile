FROM python:3.9-slim

WORKDIR /app

COPY app.py /app/app.py

EXPOSE 8080

USER 1000:1000

ENTRYPOINT [ "python", "app.py" ]