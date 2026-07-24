FROM python:3.12-slim

ENV PYTHONPATH=/app


WORKDIR /app
COPY frontend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY logger_config.py .
COPY frontend ./frontend
RUN mkdir -p /app/services
COPY services/session_services.py /app/services/session_services.py
CMD ["streamlit","run","frontend/trystreamlit.py","--server.address=0.0.0.0","--server.port=8501"]