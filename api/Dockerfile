FROM python:3.12-slim
WORKDIR /app
COPY api/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY api ./api
COPY services ./services
COPY langchain_config ./langchain_config
COPY models ./models
COPY logger_config.py .
CMD ["uvicorn","api.main:api","--host","0.0.0.0","--port","8000"]