FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# On ne met pas de CMD ici, on le gérera dans docker-compose.yml
