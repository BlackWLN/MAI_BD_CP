FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --retries 5 --timeout 100 -r requirements.txt
COPY app.py .
ENV HOME=/tmp
USER 10001
CMD ["streamlit","run","app.py","--server.address=0.0.0.0","--server.headless=true","--browser.gatherUsageStats=false","--theme.primaryColor=#147564","--theme.backgroundColor=#f7f8f5","--theme.secondaryBackgroundColor=#e8efeb","--theme.textColor=#183932"]
