.PHONY: run setup

run:
	@fastapi run app/main.py --port 8000

setup:
	@docker run -d -it --name wilma_db -p 5432:5432 -e POSTGRES_HOST_AUTH_METHOD=trust postgres
	@sleep 1
	@alembic upgrade head
	@python -m app.util.db_setup