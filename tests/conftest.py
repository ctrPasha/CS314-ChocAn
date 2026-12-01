
import pytest
from peewee import SqliteDatabase

from database.members.members_model import Members
from database.providers.providers_model import Providers
from database.service_records.service_records_model import ServiceRecords
from database.services.services_model import Services


@pytest.fixture
def test_db():
    db = SqliteDatabase(
        ":memory:",
        pragmas={"foreign_keys": 1},
    )

    with db.bind_ctx([Members, Providers, Services, ServiceRecords]):
        db.connect()
        
        db.create_tables([Members, Providers, Services, ServiceRecords])

        yield db

        db.drop_tables([Members, Providers, Services, ServiceRecords])
        db.close()
