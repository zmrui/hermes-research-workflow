FROM python:3.13-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY app.py ./
COPY vendor ./vendor
COPY static ./static
USER 65534:65534
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/healthz', timeout=2)"]
CMD ["python", "app.py", "--root", "/data", "--db", "/state/annotations.sqlite3", "--manifest", "/summarizer-state/summary-manifest.jsonl", "--host", "0.0.0.0", "--port", "8080"]
