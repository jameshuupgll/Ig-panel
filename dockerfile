FROM mcr.microsoft.com/playwright/python:v1.48.0-jammy

WORKDIR /app
COPY . .

RUN pip install --no-cache-dir fastapi uvicorn jinja2 python-multipart playwright

EXPOSE 7860
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "7860"]
