FROM python:3.10-slim

ENV DB_URL='postgresql://postgres:postgres@172.17.0.1:5432'
ENV SMTP_SERVER='smtpx.w-hs.de'
ENV SMTP_PORT='587'
ENV SMTP_USER=''
ENV SMTP_PASSWORD=''
ENV MAIL_TARGET_ADDRESS=''
ENV AUTH_CHECK='false'
ENV MULTIUSER='false'
ENV KEYCLOAK_BASE_URL=https://keycloak.test-wilma.w-hs.de
ENV KEYCLOAK_REALM=wilma
ENV KEYCLOAK_CLIENT_ID=wilma-frontend


# install dependencies
COPY ./requirements.txt .
RUN pip install --no-cache-dir --upgrade -r ./requirements.txt

# install docker stuff and make
RUN apt update && apt install -y \
    docker.io pandoc make \
    && rm -rf /var/lib/apt/lists/*

# copy files
COPY . .

# run app
EXPOSE 8000
CMD ["make", "run"]