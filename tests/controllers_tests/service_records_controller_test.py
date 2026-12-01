import datetime

import pytest
from peewee import SqliteDatabase

import exceptions as exc
from controllers import member_controllers as mc
from controllers import providers_controller as pc
from controllers import services_controller as sc
from controllers import service_records_controller as src
from database.members.members_model import Members
from database.providers.providers_model import Providers
from database.services.services_model import Services
from database.service_records.service_records_model import ServiceRecords


# Override the shared fixture for this file: all four models must use the SAME
# fresh SQLite database. Each test gets a new database and clean tables.
@pytest.fixture
def test_db():

    db = SqliteDatabase(":memory:", pragmas={"foreign_keys": 1})

    models = [Members, Providers, Services, ServiceRecords]

    with db.bind_ctx(models):

        db.connect()

        db.create_tables(models)

        try:

            yield db

        finally:

            db.drop_tables(list(reversed(models)))

            db.close()


# Seed only the database rows required by a foreign-key test. The controller
# receives ID strings; the referenced rows still need to exist in SQLite.
# Use insert() to explicitly write string primary keys (rather than Model.create()).
def seed_member(status="A", is_deleted=False, member_id="000000001"):

    Members.insert(
        member_id=member_id,
        name="Test Member",
        street_address="123 Main Street",
        city="Portland",
        state="OR",
        zip_code="97201",
        status=status,
        is_deleted=is_deleted,
    ).execute()

    # Fail immediately if the inserted member is invisible to the controller.
    assert Members.get_or_none(Members.member_id == member_id) is not None

    if not is_deleted:

        assert mc.get_member_by_id(member_id) is not None


def seed_provider(is_deleted=False, provider_id="000000001"):

    Providers.insert(
        provider_id=provider_id,
        name="Test Provider",
        address="123 Clinic St",
        city="Portland",
        state="OR",
        zip_code="97201",
        is_deleted=is_deleted,
    ).execute()

    assert Providers.get_or_none(Providers.provider_id == provider_id) is not None

    if not is_deleted:

        assert pc.get_provider_by_id(provider_id) is not None


def seed_service(is_deleted=False, service_code="123456", fee=75.00):

    Services.insert(
        service_code=service_code,
        service_name="Consultation",
        fee=fee,
        is_deleted=is_deleted,
    ).execute()

    assert Services.get_or_none(Services.service_code == service_code) is not None

    if not is_deleted:

        assert sc.get_services_by_code(service_code) is not None


def seed_valid_references():

    seed_member()

    seed_provider()

    seed_service()


def add_test_record(service_date=None, comments="Routine visit"):
    if service_date is None:
        service_date = datetime.date(2026, 11, 20)
    return src.add_service_record(
        service_date=service_date,
        provider="000000001",
        member="000000001",
        service_code="123456",
        comments=comments,
    )


# Verify that getting a record by ID returns None when no record exists.
def test_get_service_record_by_id_none(test_db):

    assert src.get_service_record_by_id(999) is None


# Verify that an existing service record can be retrieved by its ID.
def test_get_service_record_by_id_existing(test_db):

    seed_valid_references()

    created = add_test_record()

    retrieved = src.get_service_record_by_id(created.record_id)

    assert retrieved is not None

    assert retrieved.record_id == created.record_id

    assert retrieved.service_date == datetime.date(2026, 11, 20)


# Verify that a soft-deleted service record cannot be retrieved by ID.
def test_get_service_record_by_id_soft_deleted(test_db):

    seed_valid_references()

    record = add_test_record()

    record.is_deleted = True

    record.save()

    assert src.get_service_record_by_id(record.record_id) is None


# Verify that adding a valid service record saves its fields and fee snapshot.
def test_add_service_record_valid(test_db):

    seed_valid_references()

    created = add_test_record()

    stored = ServiceRecords.get_by_id(created.record_id)

    assert stored.service_date == datetime.date(2026, 11, 20)

    assert stored.provider.provider_id == "000000001"

    assert stored.member.member_id == "000000001"

    assert stored.service_code.service_code == "123456"

    assert stored.comments == "Routine visit"

    assert stored.fee == 75.00

    assert stored.is_deleted is False

    assert ServiceRecords.select().count() == 1


# Verify that comments are optional when adding a service record.
def test_add_service_record_no_comments(test_db):

    seed_valid_references()

    record = add_test_record(comments=None)

    assert ServiceRecords.get_by_id(record.record_id).comments is None


# Verify that an empty comment is allowed.
def test_add_service_record_empty_comments(test_db):

    seed_valid_references()

    record = add_test_record(comments="")

    assert ServiceRecords.get_by_id(record.record_id).comments == ""


# Verify that a comment of exactly 100 characters is valid.
def test_add_service_record_comments_boundary(test_db):

    seed_valid_references()

    record = add_test_record(comments="A" * 100)

    assert ServiceRecords.get_by_id(record.record_id).comments == "A" * 100


# Verify that the service-record fee keeps its original value after the service fee changes.
def test_add_service_record_fee_snapshot(test_db):

    seed_valid_references()

    record = add_test_record()

    service = Services.get_by_id("123456")

    service.fee = 125.00

    service.save()

    assert ServiceRecords.get_by_id(record.record_id).fee == 75.00


# Verify that invalid service_date types raise FieldValueError and do not insert records.
@pytest.mark.parametrize("invalid_date", [None, "2026-11-20", datetime.datetime(2026, 11, 20), 12345])
def test_add_service_record_invalid_date(test_db, invalid_date):

    with pytest.raises(exc.FieldValueError) as exc_info:

        src.add_service_record(invalid_date, "000000001", "000000001", "123456")

    assert exc_info.value.field == "service_date"

    assert str(exc_info.value) == "Service date must be a valid date."

    assert ServiceRecords.select().count() == 0


# Verify that a missing provider argument raises FieldValueError.
@pytest.mark.parametrize("provider_id", [None, ""])
def test_add_service_record_missing_provider(test_db, provider_id):

    with pytest.raises(exc.FieldValueError) as exc_info:

        src.add_service_record(datetime.date(2026, 11, 20), provider_id, "000000001", "123456")

    assert exc_info.value.field == "provider"

    assert str(exc_info.value) == "Provider ID must be provided."

    assert ServiceRecords.select().count() == 0


# Verify that a missing member argument raises FieldValueError.
@pytest.mark.parametrize("member_id", [None, ""])
def test_add_service_record_missing_member(test_db, member_id):

    with pytest.raises(exc.FieldValueError) as exc_info:

        src.add_service_record(datetime.date(2026, 11, 20), "000000001", member_id, "123456")

    assert exc_info.value.field == "member"

    assert str(exc_info.value) == "Member ID must be provided."

    assert ServiceRecords.select().count() == 0


# Verify that a missing service code raises FieldValueError.
@pytest.mark.parametrize("service_code", [None, ""])
def test_add_service_record_missing_service_code(test_db, service_code):

    with pytest.raises(exc.FieldValueError) as exc_info:

        src.add_service_record(datetime.date(2026, 11, 20), "000000001", "000000001", service_code)

    assert exc_info.value.field == "service_code"

    assert str(exc_info.value) == "Service code must be provided."

    assert ServiceRecords.select().count() == 0


# Verify that comments longer than 100 characters raise FieldValueError.
def test_add_service_record_comments_too_long(test_db):

    with pytest.raises(exc.FieldValueError) as exc_info:

        add_test_record(comments="A" * 101)

    assert exc_info.value.field == "comments"

    assert str(exc_info.value) == "Comments must be 100 characters or fewer."

    assert ServiceRecords.select().count() == 0


# Verify that a nonexistent member raises MemberNotFound.
def test_add_service_record_member_nonexistent(test_db):

    with pytest.raises(exc.MemberNotFound) as exc_info:

        src.add_service_record(datetime.date(2026, 11, 20), "000000001", "999999999", "123456")

    assert exc_info.value.member_id == "999999999"

    assert ServiceRecords.select().count() == 0


# Verify that an inactive member cannot receive a service record.
@pytest.mark.parametrize("status", ["I", "S"])
def test_add_service_record_member_ineligible(test_db, status):

    seed_member(status=status)

    with pytest.raises(exc.MemberNotFound) as exc_info:

        add_test_record()

    assert str(exc_info.value) == "Member with ID 000000001 is not valid."

    assert ServiceRecords.select().count() == 0


# Verify that a soft-deleted member cannot receive a service record.
def test_add_service_record_member_soft_deleted(test_db):

    seed_member(is_deleted=True)

    with pytest.raises(exc.MemberNotFound):

        add_test_record()

    assert ServiceRecords.select().count() == 0


# Verify that a nonexistent provider raises ProviderNotFound.
def test_add_service_record_provider_nonexistent(test_db):

    seed_member()

    with pytest.raises(exc.ProviderNotFound) as exc_info:

        src.add_service_record(datetime.date(2026, 11, 20), "999999999", "000000001", "123456")

    assert exc_info.value.provider_id == "999999999"

    assert ServiceRecords.select().count() == 0


# Verify that a soft-deleted provider cannot be used to create a service record.
def test_add_service_record_provider_soft_deleted(test_db):

    seed_member()

    seed_provider(is_deleted=True)

    with pytest.raises(exc.ProviderNotFound):

        add_test_record()

    assert ServiceRecords.select().count() == 0


# Verify that a nonexistent service code raises ServiceNotFound.
def test_add_service_record_service_nonexistent(test_db):

    seed_member()

    seed_provider()

    with pytest.raises(exc.ServiceNotFound) as exc_info:

        src.add_service_record(datetime.date(2026, 11, 20), "000000001", "000000001", "999999")

    assert str(exc_info.value) == "Service with code 999999 does not exist."

    assert ServiceRecords.select().count() == 0


# Verify that a soft-deleted service cannot be used to create a service record.
def test_add_service_record_service_soft_deleted(test_db):

    seed_member()

    seed_provider()

    seed_service(is_deleted=True)

    with pytest.raises(exc.ServiceNotFound):

        add_test_record()

    assert ServiceRecords.select().count() == 0


# Verify that querying a member with no service records returns an empty list.
def test_get_service_records_by_member_empty(test_db):

    assert src.get_service_records_by_member("000000001") == []


# Verify that member lookup returns only the specified member's service records.
def test_get_service_records_by_member_existing(test_db):

    seed_valid_references()

    first = add_test_record()

    second = add_test_record(comments="Second visit")

    records = src.get_service_records_by_member("000000001")

    assert {record.record_id for record in records} == {first.record_id, second.record_id}

    assert src.get_service_records_by_member("999999999") == []


# Verify that member lookup excludes soft-deleted service records.
def test_get_service_records_by_member_excludes_deleted(test_db):

    seed_valid_references()

    kept = add_test_record()

    deleted = add_test_record()

    deleted.is_deleted = True

    deleted.save()

    records = src.get_service_records_by_member("000000001")

    assert [record.record_id for record in records] == [kept.record_id]


# Verify that querying a provider with no records returns an empty list.
def test_get_records_by_provider_empty(test_db):

    assert src.get_records_by_provider("000000001") == []


# Verify that provider lookup returns the correct service records.
def test_get_records_by_provider_existing(test_db):

    seed_valid_references()

    first = add_test_record()

    second = add_test_record(comments="Second visit")

    records = src.get_records_by_provider("000000001")

    assert {record.record_id for record in records} == {first.record_id, second.record_id}

    assert src.get_records_by_provider("999999999") == []


# Verify that provider lookup excludes soft-deleted service records.
def test_get_records_by_provider_excludes_deleted(test_db):

    seed_valid_references()

    kept = add_test_record()

    deleted = add_test_record()

    deleted.is_deleted = True

    deleted.save()

    records = src.get_records_by_provider("000000001")

    assert [record.record_id for record in records] == [kept.record_id]


# Verify that a date-range query requires a datetime start date.
@pytest.mark.parametrize("invalid_start", [None, "2026-11-20", datetime.date(2026, 11, 20)])
def test_get_records_by_date_range_invalid_start(test_db, invalid_start):

    with pytest.raises(exc.FieldValueError) as exc_info:

        src.get_records_by_date_range(invalid_start, datetime.datetime(2026, 11, 21))

    assert exc_info.value.field == "start_date"

    assert str(exc_info.value) == "Start date must be a valid datetime."


# Verify that a date-range query requires a datetime end date.
@pytest.mark.parametrize("invalid_end", [None, "2026-11-21", datetime.date(2026, 11, 21)])
def test_get_records_by_date_range_invalid_end(test_db, invalid_end):

    with pytest.raises(exc.FieldValueError) as exc_info:

        src.get_records_by_date_range(datetime.datetime(2026, 11, 20), invalid_end)

    assert exc_info.value.field == "end_date"

    assert str(exc_info.value) == "End date must be a valid datetime."


# Verify that start dates equal to or later than end dates are rejected.
@pytest.mark.parametrize("start,end", [
    (datetime.datetime(2026, 11, 20), datetime.datetime(2026, 11, 20)),
    (datetime.datetime(2026, 11, 21), datetime.datetime(2026, 11, 20)),
])
def test_get_records_by_date_range_invalid_order(test_db, start, end):

    with pytest.raises(exc.FieldValueError) as exc_info:

        src.get_records_by_date_range(start, end)

    assert exc_info.value.field == "start_date"

    assert str(exc_info.value) == "Start date must be earlier than end date."


# Verify that a date range includes its start timestamp but excludes its end timestamp.
def test_get_records_by_date_range_boundaries(test_db):

    seed_valid_references()

    at_start = add_test_record()

    inside = add_test_record()

    at_end = add_test_record()

    start = datetime.datetime(2026, 11, 20, 10, 0, 0)

    end = datetime.datetime(2026, 11, 20, 12, 0, 0)

    for record, timestamp in [
        (at_start, start),
        (inside, datetime.datetime(2026, 11, 20, 11, 0, 0)),
        (at_end, end),
    ]:
        ServiceRecords.update(recorded_at=timestamp).where(ServiceRecords.record_id == record.record_id).execute()

    records = src.get_records_by_date_range(start, end)

    assert {record.record_id for record in records} == {at_start.record_id, inside.record_id}


# Verify that date-range results exclude soft-deleted records.
def test_get_records_by_date_range_excludes_deleted(test_db):

    seed_valid_references()

    kept = add_test_record()

    deleted = add_test_record()

    deleted.is_deleted = True

    deleted.save()

    start = datetime.datetime(2000, 1, 1)

    end = datetime.datetime(2100, 1, 1)

    records = src.get_records_by_date_range(start, end)

    assert [record.record_id for record in records] == [kept.record_id]


# Verify that the date-range lookup returns an empty list when no records match.
def test_get_records_by_date_range_empty(test_db):

    start = datetime.datetime(2026, 11, 20)

    end = datetime.datetime(2026, 11, 21)

    assert src.get_records_by_date_range(start, end) == []


# Verify that listing all records returns an empty list for an empty database.
def test_get_all_service_records_empty(test_db):

    assert src.get_all_service_records() == []


# Verify that listing all records returns every non-deleted service record.
def test_get_all_service_records_existing(test_db):

    seed_valid_references()

    first = add_test_record()

    second = add_test_record(comments="Second visit")

    records = src.get_all_service_records()

    assert {record.record_id for record in records} == {first.record_id, second.record_id}


# Verify that listing all records excludes soft-deleted service records.
def test_get_all_service_records_excludes_deleted(test_db):

    seed_valid_references()

    kept = add_test_record()

    deleted = add_test_record()

    deleted.is_deleted = True

    deleted.save()

    records = src.get_all_service_records()

    assert [record.record_id for record in records] == [kept.record_id]


# Verify that listing all records returns an empty list if all records are soft-deleted.
def test_get_all_service_records_all_deleted(test_db):

    seed_valid_references()

    deleted = add_test_record()

    deleted.is_deleted = True

    deleted.save()

    assert src.get_all_service_records() == []


# Verify that the member query does not return another member's records.
def test_get_service_records_by_member_filters_other_member(test_db):

    seed_valid_references()

    seed_member(member_id="000000002")

    own = add_test_record()

    other = src.add_service_record(datetime.date(2026, 11, 21), "000000001", "000000002", "123456")

    records = src.get_service_records_by_member("000000001")

    assert [record.record_id for record in records] == [own.record_id]

    assert other.record_id not in [record.record_id for record in records]


# Verify that the provider query does not return another provider's records.
def test_get_records_by_provider_filters_other_provider(test_db):

    seed_valid_references()

    seed_provider(provider_id="000000002")

    own = add_test_record()

    other = src.add_service_record(datetime.date(2026, 11, 21), "000000002", "000000001", "123456")

    records = src.get_records_by_provider("000000001")

    assert [record.record_id for record in records] == [own.record_id]

    assert other.record_id not in [record.record_id for record in records]
