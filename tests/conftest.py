import os
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

temp = TemporaryDirectory(prefix="nalarq-tests-")
os.environ["NALARQ_DATABASE_URL"] = "sqlite:///" + str(Path(temp.name)/"test.sqlite3")

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from app import demo
from app.db import Base, SessionLocal, engine
from app.main import app

ORIGIN = {"Origin":"http://127.0.0.1:8000"}


@pytest.fixture
def clients():
    Base.metadata.drop_all(engine)
    with engine.begin() as connection:
        connection.exec_driver_sql("DROP TABLE IF EXISTS alembic_version")
    command.upgrade(Config("alembic.ini"),"head")
    with SessionLocal() as db:
        passwords = demo.seed(db)
    with TestClient(app,headers=ORIGIN) as root:
        yield root,passwords


@pytest.fixture
def login_as(clients):
    root,passwords = clients

    def sign_in(role):
        name = "demo."+role
        result = root.post("/api/login",json={"username":name,"password":passwords[name]})
        assert result.status_code == 200, result.text
        return root

    return sign_in
