import os
import psycopg
import pytest
from fastapi.testclient import TestClient
from api.main import app


@pytest.fixture
def client():
    with TestClient(app) as session:
        yield session


def owner():
    return psycopg.connect(
        user="postgres", password=os.environ["OWNER_PASSWORD"], autocommit=True
    )
