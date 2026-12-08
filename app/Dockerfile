FROM python:3.12-slim
WORKDIR /app
COPY app.py recipes.json translations.json ./
COPY static ./static
EXPOSE 8080
CMD ["python", "app.py"]
