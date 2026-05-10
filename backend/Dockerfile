FROM python:3.11-slim
WORKDIR /app

# Ensure we use the right pip
RUN pip install --upgrade pip

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy all files into /app
COPY . .

# Set PYTHONPATH to include the current directory
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

# Expose the default Cloud Run port
EXPOSE 8080

# Run using python directly to ensure the __main__ block is hit
CMD ["python", "main.py"]
