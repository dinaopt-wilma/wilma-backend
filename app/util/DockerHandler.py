import logging
import time

import docker
from alembic import command
from alembic.config import Config
from docker.errors import NotFound
from sqlalchemy import create_engine
from sqlmodel import Session

from app.util.db_setup import fill_e_learn_quiz, fill_pdca, fill_pre_check
from app.util.db_setup import add_topics_if_necessary, prefill_company_profile, prefill_threshold, add_vsme_topics, \
    update_essential_topics, move_ocean_water_discharge_topic, prefill_smart_goal, fill_pyramid, update_topic_names, \
    update_pre_check_questions
from app.util.data_helpers import upgrade_custom_topic_codes

PORT_RANGE: list = [5400, 5500]


class DockerHandler:
    def __init__(self):
        self.docker_client = docker.from_env()
        self.ports = self.get_used_ports()

        self.init_containers()
        self.run_migrations()

    def get_used_ports(self) -> list:
        used_ports = []

        try:
            for container in self.docker_client.containers.list(all=True):
                ports = container.attrs['NetworkSettings']['Ports']
                if ports:
                    for container_port, bindings in ports.items():
                        if bindings:
                            for binding in bindings:
                                if 'HostPort' in binding:
                                    used_ports.append(int(binding['HostPort']))
        except Exception as e:
            print(f"An error occurred while checking used ports: {e}")

        return used_ports

    def init_containers(self):
        containers = self.docker_client.containers.list(all=True)

        for container in containers:
            container_name = container.name

            if container_name.startswith("db"):
                if container.status != 'running':
                    logging.info(f"Container {container_name} is offline. Starting...")
                    container.start()
                    time.sleep(5)

    def run_migrations(self):
        containers = self.docker_client.containers.list(all=True)

        for container in containers:
            if container.name.startswith("db_"):
                user_id = container.name.split("db_")[1]

                ports = container.attrs['NetworkSettings']['Ports']
                if '5432/tcp' in ports and ports['5432/tcp']:
                    host_port = ports['5432/tcp'][0]['HostPort']

                    alembic_cfg = Config("alembic.ini")
                    alembic_cfg.set_main_option("sqlalchemy.url",
                                                f"postgresql://postgres:postgres@{container.name}:5432")

                    try:
                        command.upgrade(alembic_cfg, "head")
                        engine = create_engine(
                            f"postgresql://postgres:postgres@{container.name}:5432"
                        )
                        add_topics_if_necessary(engine)
                        update_topic_names(engine)
                        move_ocean_water_discharge_topic(engine)
                        add_vsme_topics(engine)
                        update_essential_topics(engine)
                        fill_e_learn_quiz(engine)
                        prefill_smart_goal(engine)
                        fill_pdca(engine)
                        fill_pyramid(engine)
                        fill_pre_check(engine)
                        update_pre_check_questions(engine)

                        with Session(engine) as session:
                            upgrade_custom_topic_codes(session)

                        logging.info(f"Migrations applied to the database for user_id {user_id} on port {host_port}")
                    except Exception as e:
                        logging.error(f"Failed to apply migrations for user_id {user_id} on port {host_port}: {e}")

    def create_instance(self, user_id: str):
        try:
            self.docker_client.containers.get(f"db_{user_id}")
            return
        except NotFound:
            logging.info(f"No existing container found for user_id {user_id}. Creating...")

        available_ports = [port for port in range(PORT_RANGE[0], PORT_RANGE[1] + 1) if port not in self.ports]

        if len(available_ports) == 0:
            raise RuntimeError("No available ports in the specified range.")

        available_port = available_ports[0]

        container = self.docker_client.containers.run(
            "postgres:18",
            name=f"db_{user_id}",
            detach=True,
            ports={'5432/tcp': ('127.0.0.1', available_port)},
            environment={"POSTGRES_HOST_AUTH_METHOD": "trust"},
            network="wilma-network"
        )

        logging.info(f"Created new container: {container.name} on port {available_port}")
        self.ports.append(available_port)

        time.sleep(5)

        logging.info("Running migrations...")
        alembic_cfg = Config("alembic.ini")
        alembic_cfg.set_main_option("sqlalchemy.url",
                                    f"postgresql://postgres:postgres@{container.name}:5432")

        try:
            command.upgrade(alembic_cfg, "head")
        except Exception as e:
            logging.error(f"Failed to apply migrations for user_id {user_id}: {e}")

        engine = create_engine(
            f"postgresql://postgres@{container.name}:5432/postgres"
        )

        add_topics_if_necessary(engine)
        update_topic_names(engine)
        move_ocean_water_discharge_topic(engine)
        add_vsme_topics(engine)
        prefill_company_profile(engine)
        prefill_threshold(engine)
        fill_pre_check(engine)
        update_pre_check_questions(engine)
