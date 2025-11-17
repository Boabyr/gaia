FROM python:3

WORKDIR /app

COPY requirements.txt .

RUN apt update && apt upgrade -y
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python", "main.py"]
