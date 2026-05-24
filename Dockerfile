FROM python:3.12-slim

WORKDIR /app

# Install Node.js so the sandbox can run JavaScript too
RUN apt-get update && apt-get install -y nodejs && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ .

EXPOSE 5000

CMD ["python", "app.py"]