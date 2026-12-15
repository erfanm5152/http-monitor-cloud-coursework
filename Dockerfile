FROM python:3.10 as builder


WORKDIR /app

COPY requirements.txt .

RUN pip install --upgrade pip && pip install --no-cache-dir -r requirements.txt

COPY . .

FROM python:3.10-alpine

WORKDIR /app

RUN apk add postgresql-libs gcc libc-dev

COPY --from=builder /usr/local/lib/python3.10/site-packages/ /usr/local/lib/python3.10/site-packages/
COPY --from=builder /app .

EXPOSE 5000

CMD ["python", "main.py"]
