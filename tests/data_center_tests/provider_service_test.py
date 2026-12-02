import datetime as dt
from unittest.mock import MagicMock, patch
 
import pytest
from peewee import PeeweeException
 
import data_center.provider_service as ps
from exceptions import (
    DatabaseError,
    FieldValueError,
    FileWriteError,
    MemberNotFound,
    ProviderNotFound,
    ServiceNotFound,
)
from chocan_dataclasses import Service, ServiceRecord
 
VALID_PROVIDER = "123456789"
VALID_MEMBER = "987654321"
VALID_SERVICE_CODE = "598470"
 
 
############## Fixtures ##############
@pytest.fixture
def members_ctrl():
    with patch.object(ps, "member_controllers") as m:
        yield m
 
 
@pytest.fixture
def services_ctrl():
    with patch.object(ps, "services_controller") as m:
        yield m
 
 
@pytest.fixture
def records_ctrl():
    with patch.object(
        ps.service_records_controller, "add_service_record", autospec=True
    ) as m:
        yield m
 
 
@pytest.fixture
def outbox(tmp_path):
    with patch.object(ps, "OUTBOX_FILEPATH", tmp_path):
        yield tmp_path
 
 
@pytest.fixture(autouse=True)
def reset_cached_directory():
    ps.provider_directory = None
    yield
    ps.provider_directory = None
 
 
def make_service_row(code=VALID_SERVICE_CODE, name="Massage Therapy", fee=75.50):
    row = MagicMock()
    row.service_code = code
    row.service_name = name
    row.fee = fee
    return row
 
 
def make_record(**overrides):
    fields = dict(
        recorded_at=dt.datetime(2026, 12, 1, 9, 30, 0),
        service_date=dt.date(2026, 11, 30),
        provider=VALID_PROVIDER,
        member=VALID_MEMBER,
        service_code=VALID_SERVICE_CODE,
        comments=None,
    )
    fields.update(overrides)
    return ServiceRecord(**fields)
 
 
############## validate_member ##############
class TestValidateMember:
    def test_active_member_returns_true(self, members_ctrl):
        members_ctrl.validate_member.return_value = True
        assert ps.validate_member(VALID_MEMBER) is True
        members_ctrl.validate_member.assert_called_once_with(VALID_MEMBER)
 
    def test_inactive_member_returns_false(self, members_ctrl):
        members_ctrl.validate_member.return_value = False
        assert ps.validate_member(VALID_MEMBER) is False
 
    def test_nonexistent_member_raises_member_not_found(self, members_ctrl):
        members_ctrl.validate_member.side_effect = MemberNotFound(VALID_MEMBER)
        with pytest.raises(MemberNotFound):
            ps.validate_member(VALID_MEMBER)
 
    def test_invalid_status_string_raises_database_error(self, members_ctrl):
        members_ctrl.validate_member.side_effect = ValueError("invalid member status")
        with pytest.raises(DatabaseError):
            ps.validate_member(VALID_MEMBER)
 
    def test_database_failure_raises_database_error(self, members_ctrl):
        members_ctrl.validate_member.side_effect = PeeweeException("database transaction failed")
        with pytest.raises(DatabaseError):
            ps.validate_member(VALID_MEMBER)
 
 
############## get_service ##############
class TestGetService:
    def test_returns_service_for_known_code(self, services_ctrl):
        services_ctrl.get_all_services.return_value = [
            make_service_row("111111", "A", 10.00),
            make_service_row("222222", "B", 20.00),
        ]
        service = ps.get_service("222222")
        assert isinstance(service, Service)
        assert service.code == "222222"
        assert service.name == "B"
        assert service.fee == 20.00
 
    def test_unknown_code_returns_none(self, services_ctrl):
        services_ctrl.get_all_services.return_value = [make_service_row("111111")]
        assert ps.get_service("999999") is None
 
    @pytest.mark.parametrize("invalid_code", ["", "12345", "1234567", "abcdef", "11 111"])
    def test_malformed_code_returns_none_without_raising(self, services_ctrl, invalid_code):
        services_ctrl.get_all_services.return_value = [make_service_row("111111")]
        assert ps.get_service(invalid_code) is None
 
    def test_directory_is_loaded_once_and_cached(self, services_ctrl):
        services_ctrl.get_all_services.return_value = [make_service_row("111111")]
        ps.get_service("111111")
        ps.get_service("111111")
        services_ctrl.get_all_services.assert_called_once()
        assert ps.provider_directory is not None
 
    def test_uses_already_cached_directory(self, services_ctrl):
        directory = ps.ProviderDirectory()
        directory.services["333333"] = Service(code="333333", name="X", fee=5.0)
        ps.provider_directory = directory
        assert ps.get_service("333333").name == "X"
        services_ctrl.get_all_services.assert_not_called()
 
 
############## send_provider_directory ##############
class TestSendProviderDirectory:
    def _written_files(self, outbox):
        return list(outbox.glob("ProviderDirectory_*"))
 
    def test_writes_one_file_to_outbox(self, services_ctrl, outbox):
        services_ctrl.get_all_services.return_value = [make_service_row()]
        ps.send_provider_directory()
        assert len(self._written_files(outbox)) == 1
 
    def test_file_contains_header_and_each_service(self, services_ctrl, outbox):
        services_ctrl.get_all_services.return_value = [
            make_service_row("111111", "A", 10.00),
            make_service_row("222222", "B", 20.5),
        ]
        ps.send_provider_directory()
        text = self._written_files(outbox)[0].read_text()
        assert "Service Name" in text and "Code" in text and "Fee" in text
        assert "A" in text and "111111" in text and "$10.00" in text
        assert "B" in text and "222222" in text and "$20.50" in text
 
    def test_services_are_listed_alphabetically_by_name(self, services_ctrl, outbox):
        services_ctrl.get_all_services.return_value = [
            make_service_row("333333", "Service3", 30.00),
            make_service_row("111111", "Service1", 10.00),
            make_service_row("222222", "Service2", 20.00),
        ]
        ps.send_provider_directory()
        text = self._written_files(outbox)[0].read_text()
        print(text)
        assert text.index("Service1") < text.index("Service2") < text.index("Service3")
 
    def test_directory_is_cached_after_first_call(self, services_ctrl, outbox):
        services_ctrl.get_all_services.return_value = [make_service_row()]
        ps.send_provider_directory()
        assert ps.provider_directory is not None
 
    def test_raises_file_write_error_when_write_fails(self, services_ctrl, tmp_path):
        services_ctrl.get_all_services.return_value = [make_service_row()]
        missing_dir = tmp_path / "does_not_exist"
        with patch.object(ps, "OUTBOX_FILEPATH", missing_dir):
            with pytest.raises(FileWriteError):
                ps.send_provider_directory()
 
    def test_database_failure_raises_database_error(self, services_ctrl, outbox):
        services_ctrl.get_all_services.side_effect = PeeweeException("db down")
        with pytest.raises(DatabaseError):
            ps.send_provider_directory()
        assert self._written_files(outbox) == []
 
 
############## submit_service_record ##############
class TestSubmitServiceRecord:
    def test_passes_record_fields_to_controller(self, records_ctrl):
        record = make_record(comments="Follow-up needed")
        ps.submit_service_record(record)
        records_ctrl.assert_called_once_with(
            recorded_at=record.recorded_at,
            service_date=record.service_date,
            provider=record.provider,
            member=record.member,
            service_code=record.service_code,
            comments="Follow-up needed",
        )
 
    def test_comments_are_optional(self, records_ctrl):
        record = make_record(comments=None)
        ps.submit_service_record(record)
        records_ctrl.assert_called_once_with(
            recorded_at=record.recorded_at,
            service_date=record.service_date,
            provider=record.provider,
            member=record.member,
            service_code=record.service_code,
            comments=None,
        )
 
    @pytest.mark.parametrize("error", [
        ServiceNotFound("Service does not exist.", VALID_SERVICE_CODE),
        ProviderNotFound("Provider does not exist.", VALID_PROVIDER),
        MemberNotFound("Member is not valid.", VALID_MEMBER),
        FieldValueError("Comments must be 100 characters or fewer.", "comments"),
    ])
    def test_controller_errors_propagate_unchanged(self, records_ctrl, error):
        records_ctrl.side_effect = error
        with pytest.raises(type(error)) as info:
            ps.submit_service_record(make_record())
        assert info.value is error
 
    def test_database_failure_raises_database_error(self, records_ctrl):
        records_ctrl.side_effect = PeeweeException("db down")
        with pytest.raises(DatabaseError):
            ps.submit_service_record(make_record())
 