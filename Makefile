.PHONY: run setup

run:
	@fastapi run app/main.py --port 8000

setup:
	@docker run -d -it --net wilma-network --name wilma_db -p 5432:5432 -e POSTGRES_HOST_AUTH_METHOD=trust postgres
	@until docker exec wilma_db pg_isready -h 127.0.0.1 -p 5432 -U postgres -q; do sleep 1; done
	@alembic upgrade head
	@python -m app.util.db_setup