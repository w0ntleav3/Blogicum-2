FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock
COPY --chown=10001:10001 blogicum ./blogicum
RUN python blogicum/manage.py collectstatic --noinput
RUN useradd --uid 10001 --create-home app && chown -R app:app /app
USER app
WORKDIR /app/blogicum
EXPOSE 8000
CMD ["gunicorn", "blogicum.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--access-logfile", "-", "--error-logfile", "-"]
