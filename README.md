# Wilma Backend
This is Wilma Backend, ready to serve!

If you want a hassle-free, default setup, please consider taking a look at the bootstrap repository.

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

Set up your environment as defined in the [template](.env.template).

If you don't have a database and need one for testing, run:
> make setup

This requires `make` installed on the system is **for development only**

After the setup is done, run:
> fastapi dev app/main.py

Also **for development only**

If you wish to deploy this app, please refer to the [docker](#Docker) section.

## Docker

Environment:

- `DB_URL`: url of your database. The image has a preset to a postgres running as a container
  on the same host, port 5432, resolved by the default Docker IP pointing to the host (172.17.0.1).
- `SMTP_SERVER`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` and `MAIL_TARGET_ADDRESS` are used for Wilma's contact form.
  They can be ignored if the contact form won't be used.
- `AUTH_CHECK` : 'true' or 'false', determines if the backend should check for and validate a Bearer Token in all
  requests. Default is 'true'.
- `MULTIUSER` : 'true' or 'false', determines whether Wilma will be used with one central database or will need a
  database per user. If this option is 'true', the container requires access to the host's Docker socket. Consult the
  first section on how to do that.
- `KEYCLOAK_BASE_URL`, `KEYCLOAK_REALM`, and `KEYCLOAK_CLIENT_ID` are required if `AUTH_CHECK` is true. They should
  point to the keycloak used for authentication in Wilma. If a different authentication method is desired, then the code
  in [main.py](/app/main.py) needs to be adjusted. `KEYCLOAK_REALM` defaults to "wilma" and `KEYCLOAK_CLIENT_ID`
  defaults to "wilma-frontend".

Build:

```bash
docker build -t wilma/backend .
```

Run:

```bash
docker run -d -it --name wilma-backend -p 8000:8000 wilma/backend
```

...and append your environment choices with the `-e` flag.

## Some useful commands for developers

To let alembic automatically detect model changes and create a migration, add the path to the new model to
`migrations/env.py`, then run:
> alembic revision --autogenerate -m "message"
