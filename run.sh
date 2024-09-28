#!/bin/bash

alembic upgrade head
python db_setup.py

fastapi run app/main.py --port 8000