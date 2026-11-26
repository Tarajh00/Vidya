FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt 'gunicorn>=23,<28' 'whitenoise>=6,<7'
COPY manage.py .
COPY learning_log/ learning_log/
COPY learning_logs/ learning_logs/
COPY users/ users/
COPY study_files/ study_files/
RUN python manage.py collectstatic --noinput
ENV DJANGO_SETTINGS_MODULE=learning_log.production
CMD ["sh", "-ec", "python manage.py migrate --noinput && exec gunicorn learning_log.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers 2 --access-logfile -"]
