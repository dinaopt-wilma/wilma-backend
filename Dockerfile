FROM python:3.10-alpine

ENV DB_URL='postgresql://postgres:postgres@193.175.196.251:5432'

# install dependencies
COPY ./requirements.txt .
RUN pip install --no-cache-dir --upgrade -r ./requirements.txt

# copy files
COPY . .

# run app
EXPOSE 8000
CMD ["sh", "run.sh"]