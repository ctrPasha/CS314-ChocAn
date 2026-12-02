import pytest
from unittest.mock import patch
from peewee import PeeweeException, IntegrityError

from chocan_dataclasses import PersonData
from data_center import operator_service
from controllers import member_controllers, providers_controller
from exceptions import (
    FieldValueError,
    DatabaseError,
    MemberNotFound
)

@pytest.fixture
def mock_member() -> member_controllers.Members:
    return member_controllers.Members(
        member_id="000000000",
        name="Name",
        street_address="1234 Main St",
        city="Portland",
        state="OR",
        zip_code="97222",
        status="A",
        is_deleted=False
    )

@pytest.fixture
def mock_provider() -> providers_controller.Providers:
    return providers_controller.Providers(
        provider_id="000000000",
        name="Name",
        street_address="1234 Main St",
        city="Portland",
        state="OR",
        zip_code="97222",
        status="A",
        is_deleted=False
    )

@pytest.fixture
def mock_person() -> PersonData:
    return PersonData(
        name="Name",
        street_address="1234 Main St",
        city="Portland",
        state="OR",
        zip_code="97222"
    )

####### Manage Members #######
def test_get_members():
    pass

def test_check_member_exists(mock_member):
    # Make sure get_member_by_id is called and return value is True if member returned
    with patch("controllers.member_controllers.get_member_by_id", return_value=mock_member) as mock:  
        result = operator_service.check_member_exists("000000000")
        mock.assert_called_once()
        assert result

    # Make sure return value is False if get_member_by_id returns None
    with patch("controllers.member_controllers.get_member_by_id", return_value=None) as mock:
        result = operator_service.check_member_exists("000000000")
        mock.assert_called_once()
        assert not result

    # DatabaseError raised if PeeweeException occurs
    with patch("controllers.member_controllers.get_member_by_id", side_effect=PeeweeException) as mock:
        with pytest.raises(DatabaseError, match="Database transaction failed"):
            operator_service.check_member_exists("000000000")


def test_add_member(mock_member, mock_person):
    with patch("controllers.member_controllers.add_member", return_value=mock_member) as mock:
        operator_service.add_member("A", mock_person)
        mock.assert_called_once_with(
            status="A",
            name=mock_person.name,
            street_address=mock_person.street_address,
            city=mock_person.city,
            state=mock_person.state,
            zip_code=mock_person.zip_code
        )

    with patch("controllers.member_controllers.add_member", side_effect=FieldValueError("X", "Y")) as mock:
        with pytest.raises(FieldValueError, match="X") as exc_info:
            operator_service.add_member("A", mock_person)

        assert exc_info.value.field == "Y"

    with patch("controllers.member_controllers.add_member", side_effect=IntegrityError) as mock:
        with pytest.raises(FieldValueError, match="Violated database constraint"):
            operator_service.add_member("A", mock_person)

    with patch("controllers.member_controllers.add_member", side_effect=PeeweeException) as mock:
        with pytest.raises(DatabaseError, match="Database transaction failed") as exc_info:
            operator_service.add_member("A", mock_person)


def test_update_member(mock_person):
    with patch("controllers.member_controllers.update_member") as mock:
        operator_service.update_member("000000000", mock_person)
        mock.assert_called_once_with(
            "000000000",
            name=mock_person.name,
            street_address=mock_person.street_address,
            city=mock_person.city,
            state=mock_person.state,
            zip_code=mock_person.zip_code
        )

    with patch("controllers.member_controllers.update_member", side_effect=FieldValueError("X", "Y")) as mock:
        with pytest.raises(FieldValueError, match="X") as exc_info:
            operator_service.update_member("000000000", mock_person)
        
        assert exc_info.value.field == "Y"

    with patch("controllers.member_controllers.update_member", side_effect=MemberNotFound("Y")) as mock:
        with pytest.raises(MemberNotFound, match="Y"):
            operator_service.update_member("000000000", mock_person)

    with patch("controllers.member_controllers.update_member", side_effect=IntegrityError) as mock:
        with pytest.raises(FieldValueError, match="Violated database constraint"):
            operator_service.update_member("000000000", mock_person)

    with patch("controllers.member_controllers.update_member", side_effect=PeeweeException) as mock:
        with pytest.raises(DatabaseError, match="Database transaction failed") as exc_info:
            operator_service.update_member("000000000", mock_person)
    

def test_update_member_status():
    with patch("controllers.member_controllers.update_member_status") as mock:
        operator_service.update_member_status("000000000", "A")
        mock.assert_called_once_with("000000000", "A")

    with patch("controllers.member_controllers.update_member_status", side_effect=FieldValueError("X", "Y")) as mock:
        with pytest.raises(FieldValueError, match="X") as exc_info:
            operator_service.update_member_status("000000000", "A")
        
        assert exc_info.value.field == "Y"

    with patch("controllers.member_controllers.update_member_status", side_effect=MemberNotFound("Y")) as mock:
        with pytest.raises(MemberNotFound, match="Y"):
            operator_service.update_member_status("000000000", "A")

    with patch("controllers.member_controllers.update_member_status", side_effect=IntegrityError) as mock:
        with pytest.raises(FieldValueError, match="Violated database constraint"):
            operator_service.update_member_status("000000000", "A")

    with patch("controllers.member_controllers.update_member_status", side_effect=PeeweeException) as mock:
        with pytest.raises(DatabaseError, match="Database transaction failed") as exc_info:
            operator_service.update_member_status("000000000", "A")
    

def test_remove_member():
    with patch("controllers.member_controllers.delete_member") as mock:
        operator_service.remove_member("000000000")
        mock.assert_called_once_with("000000000")

    with patch("controllers.member_controllers.delete_member", side_effect=MemberNotFound("Y")) as mock:
        with pytest.raises(MemberNotFound, match="Y"):
            operator_service.remove_member("000000000")



####### Manage Providers #######

def test_get_providers():
    with patch("controllers.providers_controller.get_all_providers", return_value=[mock_provider.__data__]):
        results = operator_service.get_providers()
        assert results == mock_provider.__data__

def test_check_provider_exists(mock_provider):
    # Make sure get_member_by_id is called and return value is True if member returned
    with patch("controllers.providers_controller.get_provider_by_id", return_value=mock_provider) as mock:  
        result = operator_service.check_provider_exists("000000000")
        mock.assert_called_once()
        assert result

    # Make sure return value is False if get_member_by_id returns None
    with patch("controllers.providers_controller.get_provider_by_id", return_value=None) as mock:
        result = operator_service.check_provider_exists("000000000")
        mock.assert_called_once()
        assert not result

    # DatabaseError raised if PeeweeException occurs
    with patch("controllers.providers_controller.get_provider_by_id", side_effect=PeeweeException) as mock:
        with pytest.raises(DatabaseError, match="Database transaction failed"):
            operator_service.check_provider_exists("000000000")


def test_add_provider(mock_provider, mock_person):
    with patch("controllers.providers_controller.add_provider", return_value=mock_provider) as mock:
        operator_service.add_provider(mock_person)
        mock.assert_called_once_with(
            name=mock_person.name,
            street_address=mock_person.street_address,
            city=mock_person.city,
            state=mock_person.state,
            zip_code=mock_person.zip_code
        )

    with patch("controllers.providers_controller.add_provider", side_effect=FieldValueError("X", "Y")) as mock:
        with pytest.raises(FieldValueError, match="X") as exc_info:
            operator_service.add_provider(mock_person)

        assert exc_info.value.field == "Y"

    with patch("controllers.providers_controller.add_provider", side_effect=IntegrityError) as mock:
        with pytest.raises(FieldValueError, match="Violated database constraint"):
            operator_service.add_provider(mock_person)

    with patch("controllers.providers_controller.add_provider", side_effect=PeeweeException) as mock:
        with pytest.raises(DatabaseError, match="Database transaction failed") as exc_info:
            operator_service.add_provider(mock_person)

def test_get_providers():
    pass

def test_update_provider(mock_person):
    with patch("controllers.providers_controller.update_provider") as mock:
        operator_service.update_provider("000000000", mock_person)
        mock.assert_called_once_with(
            "000000000",
            name=mock_person.name,
            street_address=mock_person.street_address,
            city=mock_person.city,
            state=mock_person.state,
            zip_code=mock_person.zip_code
        )

    with patch("controllers.providers_controller.update_provider", side_effect=FieldValueError("X", "Y")) as mock:
        with pytest.raises(FieldValueError, match="X") as exc_info:
            operator_service.update_provider("000000000", mock_person)
        
        assert exc_info.value.field == "Y"

    with patch("controllers.providers_controller.update_provider", side_effect=MemberNotFound("Y")) as mock:
        with pytest.raises(MemberNotFound, match="Y"):
            operator_service.update_provider("000000000", mock_person)

    with patch("controllers.providers_controller.update_provider", side_effect=IntegrityError) as mock:
        with pytest.raises(FieldValueError, match="Violated database constraint"):
            operator_service.update_provider("000000000", mock_person)

    with patch("controllers.providers_controller.update_provider", side_effect=PeeweeException) as mock:
        with pytest.raises(DatabaseError, match="Database transaction failed") as exc_info:
            operator_service.update_provider("000000000", mock_person)
    

def test_remove_provider():
    with patch("controllers.providers_controller.delete_provider") as mock:
        operator_service.remove_provider("000000000")
        mock.assert_called_once_with("000000000")

    with patch("controllers.providers_controller.delete_provider", side_effect=MemberNotFound("Y")) as mock:
        with pytest.raises(MemberNotFound, match="Y"):
            operator_service.remove_provider("000000000")


