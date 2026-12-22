$ErrorActionPreference = "Stop"
py -m pip install -r requirements.txt
py manage.py makemigrations
py manage.py migrate
py manage.py seed_data
py manage.py runserver
