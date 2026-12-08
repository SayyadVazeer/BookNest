FROM python:3.9-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY borrow_service.py .

RUN useradd --create-home appuser
USER appuser

EXPOSE 5003

CMD ["python", "borrow_service.py"]
