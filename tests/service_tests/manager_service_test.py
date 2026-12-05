import datetime
import re

import pytest

from types import SimpleNamespace
from unittest.mock import patch
from peewee import PeeweeException

from services import manager_service as ms
from controllers import service_records_controller as src

from database.members.members_model import Members
from database.providers.providers_model import Providers
from database.services.services_model import Services
from database.service_records.service_records_model import ServiceRecords

from exceptions import DatabaseError


#--------------------------------#
# Test Weekly Record Retrieval   #
#--------------------------------#

# Verify that get_weekly_records calls the controller and returns its results,
# and converts Peewee exceptions into the application's DatabaseError.
def test_get_weekly_records_mock():

    start = datetime.datetime(2026, 11, 20)

    end = datetime.datetime(2026, 11, 27)

    expected_records = [SimpleNamespace(record_id=1)]

    with patch(
        "services.manager_service.src.get_records_by_date_range",
        return_value=expected_records
    ) as mock:

        result = ms.get_weekly_records(start, end)

        mock.assert_called_once_with(start, end)

        assert result == expected_records

    with patch(
        "services.manager_service.src.get_records_by_date_range",
        side_effect=PeeweeException("Database failed")
    ):

        with pytest.raises(DatabaseError, match="Database transaction failed"):

            ms.get_weekly_records(start, end)


# Verify that get_weekly_records retrieves records from SQLite within the
# reporting period, excluding records outside the date range.
def test_get_weekly_records_integration(test_db):

    seed_database()

    inside = create_record()

    outside = create_record()

    ServiceRecords.update(
        recorded_at=datetime.datetime(2026, 11, 21, 10, 0)
    ).where(
        ServiceRecords.record_id == inside.record_id
    ).execute()

    ServiceRecords.update(
        recorded_at=datetime.datetime(2026, 11, 29, 10, 0)
    ).where(
        ServiceRecords.record_id == outside.record_id
    ).execute()

    start = datetime.datetime(2026, 11, 20)

    end = datetime.datetime(2026, 11, 27)

    records = ms.get_weekly_records(start, end)

    assert len(records) == 1

    assert records[0].record_id == inside.record_id


#--------------------------------#
# Test Member Report Generation  #
#--------------------------------#

# Verify that generate_member_reports writes the correct member details,
# required service information, and consultations sorted by service date.
def test_generate_member_reports_mock(tmp_path, monkeypatch):

    monkeypatch.chdir(tmp_path)

    start = datetime.datetime(2026, 11, 20)

    end = datetime.datetime(2026, 11, 27)

    member = SimpleNamespace(
        member_id="000000001",
        name="Jane Doe",
        street_address="123 Main Street",
        city="Portland",
        state="OR",
        zip_code="97201"
    )

    provider = SimpleNamespace(name="Dr. Smith")

    service = SimpleNamespace(service_name="Consultation")

    later_record = SimpleNamespace(
        record_id=1,
        member_id="000000001",
        member=member,
        provider=provider,
        service_code=service,
        service_date=datetime.date(2026, 11, 23),
        fee=75.00
    )

    earlier_record = SimpleNamespace(
        record_id=2,
        member_id="000000001",
        member=member,
        provider=provider,
        service_code=service,
        service_date=datetime.date(2026, 11, 21),
        fee=75.00
    )

    # Supply records in reverse order to verify report sorting.
    with patch(
        "services.manager_service.get_weekly_records",
        return_value=[later_record, earlier_record]
    ) as mock:

        ms.generate_member_reports(start, end)

        mock.assert_called_once_with(start, end)

    # Verify the report is saved in the correct directory.
    report_directory = tmp_path / "data_center" / "member_reports"

    report_files = list(report_directory.glob("*.txt"))

    assert len(report_files) == 1

    # Filename contains the member, reporting period, and generation date.
    assert re.fullmatch(
        r"Jane Doe_000000001_11-20-2026_to_11-27-2026_"
        r"generated_\d{2}-\d{2}-\d{4}\.txt",
        report_files[0].name,
    )

    content = report_files[0].read_text(encoding="utf-8")

    # Verify member information.
    assert "Jane Doe" in content

    assert "000000001" in content

    assert "123 Main Street" in content

    assert "Portland" in content

    assert "OR" in content

    assert "97201" in content

    # Verify consultation information.
    assert "Dr. Smith" in content

    assert "Consultation" in content

    # Verify services are sorted by service date.
    assert content.index("11-21-2026") < content.index("11-23-2026")


# Verify that generate_member_reports uses real Peewee foreign keys and
# writes a member report from an in-memory SQLite database.
def test_generate_member_reports_integration(test_db, tmp_path, monkeypatch):

    monkeypatch.chdir(tmp_path)

    seed_database()

    record = create_record()

    ServiceRecords.update(
        recorded_at=datetime.datetime(2026, 11, 21, 10, 0)
    ).where(
        ServiceRecords.record_id == record.record_id
    ).execute()

    start = datetime.datetime(2026, 11, 20)

    end = datetime.datetime(2026, 11, 27)

    ms.generate_member_reports(start, end)

    # Verify the report is saved in the correct directory.
    report_directory = tmp_path / "data_center" / "member_reports"

    report_files = list(report_directory.glob("*.txt"))

    assert len(report_files) == 1

    # Filename contains the member, reporting period, and generation date.
    assert re.fullmatch(
        r"Jane Doe_000000001_11-20-2026_to_11-27-2026_"
        r"generated_\d{2}-\d{2}-\d{4}\.txt",
        report_files[0].name,
    )

    content = report_files[0].read_text(encoding="utf-8")

    # Verify actual database information appears in the report.
    assert "Jane Doe" in content

    assert "000000001" in content

    assert "123 Main Street" in content

    assert "Dr. Smith" in content

    assert "Consultation" in content

    assert "11-21-2026" in content


# Verify that no member report is generated when there are no records.
def test_generate_member_reports_empty(tmp_path, monkeypatch):

    monkeypatch.chdir(tmp_path)

    start = datetime.datetime(2026, 11, 20)

    end = datetime.datetime(2026, 11, 27)

    with patch(
        "services.manager_service.get_weekly_records",
        return_value=[]
    ) as mock:

        ms.generate_member_reports(start, end)

        mock.assert_called_once_with(start, end)

    report_directory = tmp_path / "data_center" / "member_reports"

    assert list(report_directory.glob("*.txt")) == []


#--------------------------------#
# Test Provider Report Generation #
#--------------------------------#

# Verify that generate_provider_reports creates the correct report,
# sorts consultations by recorded_at, and calculates provider totals.
def test_generate_provider_reports_mock(tmp_path, monkeypatch):

    monkeypatch.chdir(tmp_path)

    start = datetime.datetime(2026, 11, 20)

    end = datetime.datetime(2026, 11, 27)

    provider = SimpleNamespace(
        provider_id="000000001",
        name="Dr. Smith",
        address="456 Clinic Street",
        city="Portland",
        state="OR",
        zip_code="97201"
    )

    member = SimpleNamespace(
        member_id="000000001",
        name="Jane Doe"
    )

    earlier_record = SimpleNamespace(
        record_id=1,
        provider_id="000000001",
        provider=provider,
        member_id="000000001",
        member=member,
        service_code_id="123456",
        service_date=datetime.date(2026, 11, 21),
        recorded_at=datetime.datetime(2026, 11, 21, 10, 0),
        fee=75.00
    )

    later_record = SimpleNamespace(
        record_id=2,
        provider_id="000000001",
        provider=provider,
        member_id="000000001",
        member=member,
        service_code_id="123456",
        service_date=datetime.date(2026, 11, 22),
        recorded_at=datetime.datetime(2026, 11, 23, 14, 0),
        fee=125.00
    )

    # Supply records in reverse order to verify chronological sorting.
    with patch(
        "services.manager_service.get_weekly_records",
        return_value=[later_record, earlier_record]
    ) as mock:

        ms.generate_provider_reports(start, end)

        mock.assert_called_once_with(start, end)

    # Verify one provider report was created.
    report_directory = tmp_path / "data_center" / "provider_reports"

    report_files = list(report_directory.glob("*.txt"))

    assert len(report_files) == 1

    # Filename contains the provider, reporting period, and generation date.
    assert re.fullmatch(
        r"Dr\. Smith_000000001_11-20-2026_to_11-27-2026_"
        r"generated_\d{2}-\d{2}-\d{4}\.txt",
        report_files[0].name,
    )

    content = report_files[0].read_text(encoding="utf-8")

    # Verify provider information.
    assert "Dr. Smith" in content

    assert "000000001" in content

    assert "456 Clinic Street" in content

    assert "Portland" in content

    assert "OR" in content

    assert "97201" in content

    # Verify consultation details.
    assert "Jane Doe" in content

    assert "123456" in content

    assert "$75.00" in content

    assert "$125.00" in content

    # Verify chronological order.
    assert content.index("11-21-2026 10:00:00") < content.index(
        "11-23-2026 14:00:00"
    )

    # Verify provider totals.
    assert "Total Consultations: 2" in content

    assert "Total Fees: $200.00" in content


# Verify that generate_accounts_payable groups consultations by provider
# and calculates individual and overall totals correctly.
def test_generate_accounts_payable_mock(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    start = datetime.datetime(2026, 11, 20)
    end = datetime.datetime(2026, 11, 27)

    provider1 = SimpleNamespace(
        provider_id="000000001",
        name="Dr. Smith"
    )

    provider2 = SimpleNamespace(
        provider_id="000000002",
        name="Dr. Johnson"
    )

    records = [
        SimpleNamespace(
            provider_id="000000001",
            provider=provider1,
            fee=75.00
        ),
        SimpleNamespace(
            provider_id="000000001",
            provider=provider1,
            fee=125.00
        ),
        SimpleNamespace(
            provider_id="000000002",
            provider=provider2,
            fee=50.00
        )
    ]

    with patch(
        "services.manager_service.get_weekly_records",
        return_value=records
    ) as mock:

        report_path = ms.generate_accounts_payable(start, end)

        mock.assert_called_once_with(start, end)

    report_directory = tmp_path / "data_center" / "accounts_payable"
    report_files = list(report_directory.glob("*.txt"))

    assert len(report_files) == 1
    assert report_path == report_files[0].relative_to(tmp_path)
    assert re.fullmatch(
        r"accounts_payable_11-20-2026_to_11-27-2026_"
        r"generated_\d{2}-\d{2}-\d{4}\.txt",
        report_files[0].name,
    )

    content = report_files[0].read_text(encoding="utf-8")

    assert "Dr. Smith" in content
    assert "Dr. Johnson" in content

    assert "Consultations: 2" in content
    assert "Total Fee: $200.00" in content

    assert "Consultations: 1" in content
    assert "Total Fee: $50.00" in content

    assert "Total Providers: 2" in content
    assert "Total Consultations: 3" in content
    assert "Total Fee: $250.00" in content
    
    # Verify that generate_accounts_payable retrieves actual SQLite records
# and correctly calculates provider consultation counts and total fees.
def test_generate_accounts_payable_integration(test_db, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    seed_database()

    first = create_record()
    second = create_record()

    # Set timestamps within the reporting period.
    ServiceRecords.update(
        recorded_at=datetime.datetime(2026, 11, 21, 10, 0)
    ).where(
        ServiceRecords.record_id == first.record_id
    ).execute()

    ServiceRecords.update(
        recorded_at=datetime.datetime(2026, 11, 23, 14, 0)
    ).where(
        ServiceRecords.record_id == second.record_id
    ).execute()

    start = datetime.datetime(2026, 11, 20)
    end = datetime.datetime(2026, 11, 27)

    report_path = ms.generate_accounts_payable(start, end)

    # Verify the report was generated.
    report_directory = tmp_path / "data_center" / "accounts_payable"
    report_files = list(report_directory.glob("*.txt"))

    assert len(report_files) == 1
    assert report_path == report_files[0].relative_to(tmp_path)
    assert re.fullmatch(
        r"accounts_payable_11-20-2026_to_11-27-2026_"
        r"generated_\d{2}-\d{2}-\d{4}\.txt",
        report_files[0].name,
    )

    content = report_files[0].read_text(encoding="utf-8")

    # Verify provider information.
    assert "Dr. Smith" in content
    assert "000000001" in content

    # Verify totals calculated from actual database records.
    assert "Consultations: 2" in content
    assert "Total Fee: $150.00" in content

    # Verify overall accounting summary.
    assert "Total Providers: 1" in content
    assert "Total Consultations: 2" in content


# Verify that generating the same accounting report twice on the same day
# updates the same file rather than creating another one.
def test_generate_accounts_payable_same_day_overwrites(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    start = datetime.datetime(2026, 11, 20)
    end = datetime.datetime(2026, 11, 27)

    with patch("services.manager_service.get_weekly_records", return_value=[]):
        first_path = ms.generate_accounts_payable(start, end)
        second_path = ms.generate_accounts_payable(start, end)

    assert first_path == second_path
    assert (tmp_path / first_path).is_file()
    assert len(list((tmp_path / "data_center" / "accounts_payable").glob("*.txt"))) == 1


#--------------------------------#
# Integration Test Data Helpers  #
#--------------------------------#

# Seed one active member, one provider, and one service.
def seed_database():

    Members.insert(
        member_id="000000001",
        name="Jane Doe",
        street_address="123 Main Street",
        city="Portland",
        state="OR",
        zip_code="97201",
        status="A",
        is_deleted=False
    ).execute()

    Providers.insert(
        provider_id="000000001",
        name="Dr. Smith",
        address="456 Clinic Street",
        city="Portland",
        state="OR",
        zip_code="97201",
        is_deleted=False
    ).execute()

    Services.insert(
        service_code="123456",
        service_name="Consultation",
        fee=75.00,
        is_deleted=False
    ).execute()


# Create a consultation through the actual ServiceRecords controller.
def create_record():

    return src.add_service_record(
        service_date=datetime.date(2026, 11, 21),
        provider="000000001",
        member="000000001",
        service_code="123456",
        comments="Routine visit"
    )
