FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --uid 10001 --create-home appuser
COPY . .
RUN mkdir /data && chown -R appuser:appuser /data /app
USER appuser
ENV APP_DATA=/data
EXPOSE 5057
CMD ["gunicorn","--bind","0.0.0.0:5057","--workers","1","--threads","4","app:app"]
