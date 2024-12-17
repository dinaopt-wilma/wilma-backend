FROM python:3.10-alpine

ENV DB_URL='postgresql://postgres:postgres@172.17.0.1:5432'
ENV SMTP_SERVER='smtpx.w-hs.de'
ENV SMTP_PORT='587'
ENV SMTP_USER=''
ENV SMTP_PASSWORD=''
ENV MAIL_TARGET_ADDRESS=''

# install dependencies
COPY ./requirements.txt .
RUN pip install --no-cache-dir --upgrade -r ./requirements.txt

# copy files
COPY . .

# run app
EXPOSE 8000
CMD ["sh", "run.sh"]