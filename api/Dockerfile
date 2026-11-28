FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --retries 5 --timeout 100 -r requirements.txt
COPY . api/
USER 10001
CMD ["uvicorn","api.main:app","--host","0.0.0.0","--port","8000"]
