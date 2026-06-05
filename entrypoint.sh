#!/bin/sh

echo "Waiting for PostgreSQL database..."

python -c "
import socket
import time
import os

db_host = os.environ.get('DB_HOST', 'db')
db_port = int(os.environ.get('DB_PORT', 5432))

while True:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(1)
        s.connect((db_host, db_port))
        s.close()
        break
    except socket.error:
        print('DB connection failed, retrying in 1s...')
        time.sleep(1)
"

echo "PostgreSQL is ready!"

# Apply migrations (this automatically seeds the database)
python manage.py migrate --noinput

# Run server
exec python manage.py runserver 0.0.0.0:8000
