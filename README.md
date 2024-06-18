# wilma-backend

## Usage

This project was built with and thus requires Python 3.10.

To install all dependencies, run:
> pip install -r requirements.txt

The database migrations are done with alembic. To update your database, 
change the `sqlalchemy.url` in `alembic.ini` and run:
> alembic upgrade head

Set up your environment with the following variables:
- `DB_URL` the url of your database

If you don't have a database and need one for testing, run:
> sh files/db_setup.sh

This is **for development only**

To fill the database, run:
> python db_setup.py

After the setup is done, run:
> fastapi dev app/main.py

Also **for development only**

If you wish to deploy this app, please refer to the [docker](#Docker) section.

## Docker
Coming at some point.

## Some useful commands

To let alembic automatically detect model changes and create a migration, run:
> alembic revision --autogenerate -m "message"

*After* adding the path to `migrations/env.py`
