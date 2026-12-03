FROM python:3.13-slim

WORKDIR /app

ARG DEV=false
COPY requirements*.txt .
RUN pip install --no-cache-dir -r requirements.txt \
 && if [ "$DEV" = "true" ]; then pip install --no-cache-dir -r requirements-dev.txt; fi

COPY . .

RUN useradd --create-home app
USER app

EXPOSE 8000
CMD ["fastapi", "run", "main.py", "--port", "8000"]
