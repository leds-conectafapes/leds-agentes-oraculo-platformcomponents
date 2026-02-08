FROM python:3.11-slim

WORKDIR /app

COPY libs/python/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY libs/python/ .

CMD ["python", "-m", "pytest", "tests/"]
