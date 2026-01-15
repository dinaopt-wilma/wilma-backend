# wilma-backend

## This project can be used in two distinct modes

The default way foresees all users working on a single database. For this mode, refer to [Usage](#Usage) for local
and [Docker](#Docker) for containerized deployment.<br/>
The second one - called "multiuser" - creates a new database per user. The multiuser mode
is meant to be used in a Docker environment only.

In multiuser mode, the container needs access to the system's Docker socket and be run in an own network.

First, create a network:

```bash
docker network create wilma-network
```

Build the image:

```bash
docker build . -t wilma/backend
```

Then run inside this network while exposing the host's docker socket:

```bash
docker run --net wilma-network -d -it --name wilma-backend -p 8000:8000 -v /var/run/docker.sock:/var/run/docker.sock wilma/backend
```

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

Environment:

- `DB_URL`: url of your database. The image has a preset to a postgres running as a container
  on the same host, port 5432, resolved by host.docker.internal

Note that host.docker.internal may not work on Linux machines. If that's the case, it needs to be
exposed via the --add-host flag.

Build:

```bash
docker build -t wilma/backend .
```

Run:

```bash
docker run -d -it --name wilma-backend -p 8000:8000 wilma/backend
```

## Some useful commands

To let alembic automatically detect model changes and create a migration, run:
> alembic revision --autogenerate -m "message"

*After* adding the path to `migrations/env.py`
