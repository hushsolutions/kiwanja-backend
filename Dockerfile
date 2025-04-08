# Use official Python image
FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Copy the requirements.txt to the container
COPY requirements.txt .

# Install dependencies from requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy the FastAPI app code
COPY . .

EXPOSE 8000

# Copy wait-for-it.sh and make it executable
COPY wait-for-it.sh /app/wait-for-it.sh
RUN chmod +x /app/wait-for-it.sh

# Run the application
# CMD ["./wait-for-it.sh", "postgres:5432", "-t", "60", "--", "uvicorn", "app.kiwanja:app", "--host", "0.0.0.0", "--port", "8000"]

# Run Alembic migrations and the application
# CMD ["./wait-for-it.sh", "postgres:5432", "-t", "60", "--", "/bin/sh", "-c", "alembic upgrade head && uvicorn app.kiwanja:app --host 0.0.0.0 --port 8000"]

CMD ["./wait-for-it.sh", "postgres:5432", "-t", "60", "--", "/bin/sh", "-c", "uvicorn app.kiwanja:app  --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips='*' "]



