FROM python:3.10-alpine

ENV DB_URL='postgresql://postgres:postgres@host.docker.internal:5432'

# install dependencies
COPY ./requirements.txt .
RUN pip install --no-cache-dir --upgrade -r ./requirements.txt

# copy files
COPY . .

# set up database
RUN alembic upgrade head
RUN python db_setup.py

# run app
EXPOSE 8000
CMD ["fastapi", "run", "app/main.py", "--port", "8000"]