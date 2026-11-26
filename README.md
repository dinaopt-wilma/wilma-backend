# Wilma Backend

```
__        ___ _
\ \      / (_) |_ __ ___   __ _
 \ \ /\ / /| | | '_ ` _ \ / _` |
  \ V  V / | | | | | | | | (_| |
   \_/\_/  |_|_|_| |_| |_|\__,_|
 ____             _                  _
| __ )  __ _  ___| | _____ _ __   __| |
|  _ \ / _` |/ __| |/ / _ \ '_ \ / _` |
| |_) | (_| | (__|   <  __/ | | | (_| |
|____/ \__,_|\___|_|\_\___|_| |_|\__,_|
```

This is Wilma Backend, ready to serve!

> **Maintenance status:** This repository is no longer actively maintained. Last updated in November 2026.

Funded by the European Union and the State of North Rhine-Westphalia
(EFRE/JTF NRW 2021–2027). See [Funding notice](#funding-notice) for details.

Part of **Wilma**, a tool for conducting double materiality assessment and acting on
the results. Wilma helps organisations identify the sustainability topics that
matter most to them, in a participatory way, for ESRS reporting and voluntary
reports according to the voluntary standard (VS) alike.

This repo holds the API and data layer of Wilma, built with FastAPI.

If you just want to run Wilma, the [`wilma-bootstrap`](https://github.com/dinaopt-wilma/wilma-bootstrap) repo sets up the whole stack.

## The Wilma stack

| Repo | Purpose |
|------|---------|
| [`wilma-bootstrap`](https://github.com/dinaopt-wilma/wilma-bootstrap) | Automated setup of the whole stack — start here |
| [`wilma-frontend`](https://github.com/dinaopt-wilma/wilma-frontend) | Web interface |
| [`wilma-backend`](https://github.com/dinaopt-wilma/wilma-backend) | API and data layer (this repo) |
| [`wilma-ai-service`](https://github.com/dinaopt-wilma/wilma-ai-service) | Optional AI assistance |
| [`wilma-lexservice`](https://github.com/dinaopt-wilma/wilma-lexservice) | Lexicon and definition lookup |

## This project can be used in two distinct modes

The default way foresees all users working on a single database. For this mode, refer to [Usage](#usage) for local
and [Docker](#docker) for containerized deployment.<br/>
The second one - called "multiuser" - creates a new database per user. The multiuser mode
is meant to be used in a Docker environment only.

The [`wilma-bootstrap`](https://github.com/dinaopt-wilma/wilma-bootstrap) repository sets up the default single-database mode.

In single-database mode, all users share the same data. Updates are not checked
for conflicts: if two users save the same entry, the version saved last is kept.
The frontend does not refresh automatically, so changes by other users become
visible only after reloading the page. In multiuser mode, each user works on a
separate database and cannot see the data of other users.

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

This project was built with Python 3.10; the Docker image uses Python 3.13.

To install all dependencies, run:
> pip install -r requirements.txt

The database migrations are done with alembic. To update your database,
change the `sqlalchemy.url` in `alembic.ini` and run:
> alembic upgrade head

Set up your environment as defined in the [template](.env.template).

If you don't have a database and need one for testing, run:
> make setup

This requires `make` installed on the system and is **for development only**.

After the setup is done, run:
> fastapi dev app/main.py

Also **for development only**.

If you wish to deploy this app, please refer to the [Docker](#docker) section.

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
  in [main.py](app/main.py) needs to be adjusted. `KEYCLOAK_REALM` defaults to "wilma" and `KEYCLOAK_CLIENT_ID`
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

## Authors
Wilma was developed at the Westphalian University of Applied Sciences in the research project DiNaOpt4KMU by: 
- Agnes Widera
- Calvin Hünting
- Yannik Knist

## Licence

Copyright © 2024–2027, Westfälische Hochschule; Neidenburger Straße 43,
45897 Gelsenkirchen.

Licensed under the EUPL, Version 1.2 or – as soon as approved by the European
Commission – subsequent versions of the EUPL (the "Licence").

## Funding notice

<img src="docs/funding.png" alt="Kofinanziert von der Europäischen Union / Ministerium für Wirtschaft, Industrie, Klimaschutz und Energie des Landes Nordrhein-Westfalen" width="600">

This research project is supported and co-funded by the European Union and the
State of North Rhine-Westphalia through the "Regio.NRW – Transformation" funding
programme under the EFRE/JTF Programme NRW 2021–2027 (funding reference
EFRE-20600012).

Dieses Forschungsprojekt wird im Rahmen des Förderprogramms „Regio.NRW –
Transformation" des EFRE/JTF-Programms NRW 2021–2027 (Förderkennzeichen
EFRE-20600012) von der Europäischen Union und dem Land Nordrhein-Westfalen
unterstützt und kofinanziert.