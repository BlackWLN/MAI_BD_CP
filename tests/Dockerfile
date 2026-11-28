FROM python:3.12-slim
WORKDIR /app
COPY api/requirements.txt .
RUN pip install --no-cache-dir --retries 5 --timeout 100 -r requirements.txt
COPY api /repo/api
COPY tests /repo/tests
COPY db /repo/db
WORKDIR /repo
