import pytest
import exceptions as exc
from peewee import IntegrityError
from controllers import services_controller as sc
from database.services.services_model import Services


# Verify that looking up a service in an empty database returns None.
def test_get_services_by_code_none(test_db):

    service = sc.get_services_by_code("123456")

    assert service is None


# Verify that an existing, non-deleted service can be retrieved by its code.
def test_get_services_by_code_existing(test_db):

    created = Services.create(service_code="123456", service_name="Consultation", fee=75.00)

    service = sc.get_services_by_code("123456")

    assert service is not None

    assert service.service_code == created.service_code

    assert service.service_name == "Consultation"

    assert service.fee == 75.00


# Verify that a soft-deleted service is hidden from controller lookups.
def test_get_services_by_code_soft_deleted(test_db):

    Services.create(service_code="123456", service_name="Consultation", fee=75.00, is_deleted=True)

    service = sc.get_services_by_code("123456")

    assert service is None


# Verify that adding a valid service stores its code, name, fee, and deletion flag.
def test_add_service_valid(test_db):

    sc.add_service("123456", "Consultation", 75.00)

    service = sc.get_services_by_code("123456")

    assert service is not None

    assert service.service_code == "123456"

    assert service.service_name == "Consultation"

    assert service.fee == 75.00

    assert service.is_deleted is False

    assert Services.select().count() == 1


# Verify that the minimum and maximum allowed fees are accepted.
@pytest.mark.parametrize("fee", [0.00, 999.99])
def test_add_service_valid_fee_boundaries(test_db, fee):

    sc.add_service("123456", "Consultation", fee)

    service = sc.get_services_by_code("123456")

    assert service is not None

    assert service.fee == fee


# Verify that invalid codes raise FieldValueError identifying service_code.
@pytest.mark.parametrize("invalid_code", ["", "12345", "1234567", "ABCDEF", "12A456", "00000 "])
def test_add_service_invalid_code(test_db, invalid_code):

    with pytest.raises(exc.FieldValueError) as exc_info:

        sc.add_service(invalid_code, "Consultation", 75.00)

    assert str(exc_info.value) == "Service code must be a 6-digit number."

    assert exc_info.value.field == "service_code"

    assert Services.select().count() == 0


# Verify that service names must have between 1 and 50 characters.
@pytest.mark.parametrize("invalid_name", ["", "A" * 51])
def test_add_service_invalid_name(test_db, invalid_name):

    with pytest.raises(exc.FieldValueError) as exc_info:

        sc.add_service("123456", invalid_name, 75.00)

    assert str(exc_info.value) == "Service name must be between 1 and 50 characters long."

    assert exc_info.value.field == "service_name"

    assert Services.select().count() == 0


# Verify that service names with exactly 1 and 50 characters are accepted.
@pytest.mark.parametrize("valid_name", ["A", "A" * 50])
def test_add_service_valid_name_boundaries(test_db, valid_name):

    sc.add_service("123456", valid_name, 75.00)

    service = sc.get_services_by_code("123456")

    assert service is not None

    assert service.service_name == valid_name


# Verify that fees outside the permitted range raise a field-specific error.
@pytest.mark.parametrize("invalid_fee", [-0.01, -20.00, 1000.00, 1200.00])
def test_add_service_invalid_fee(test_db, invalid_fee):

    with pytest.raises(exc.FieldValueError) as exc_info:

        sc.add_service("123456", "Consultation", invalid_fee)

    assert str(exc_info.value) == "Fee must be between 0.00 and 999.99."

    assert exc_info.value.field == "fee"

    assert Services.select().count() == 0


# Verify that duplicate service codes raise the current controller's exception.
def test_add_service_duplicate_code(test_db):

    Services.create(service_code="123456", service_name="Original", fee=75.00)

    with pytest.raises(exc.ServiceNotFound) as exc_info:

        sc.add_service("123456", "Duplicate", 100.00)

    assert str(exc_info.value) == "Service with code 123456 already exists."

    assert exc_info.value.service_code == "123456"

    assert Services.select().count() == 1


# Verify that a soft-deleted service's code is still treated as existing.
def test_add_service_duplicate_soft_deleted_code(test_db):

    Services.create(service_code="123456", service_name="Original", fee=75.00, is_deleted=True)

    with pytest.raises(exc.ServiceNotFound) as exc_info:

        sc.add_service("123456", "Replacement", 100.00)

    assert str(exc_info.value) == "Service with code 123456 already exists."

    assert Services.select().count() == 1


# Verify that an existing service fee can be updated without changing its name.
def test_update_service_fee_valid(test_db):

    Services.create(service_code="123456", service_name="Consultation", fee=75.00)

    sc.update_service_fee("123456", 125.50)

    updated = sc.get_services_by_code("123456")

    assert updated is not None

    assert updated.fee == 125.50

    assert updated.service_name == "Consultation"


# Verify that updating a fee to either permitted boundary succeeds.
@pytest.mark.parametrize("new_fee", [0.00, 999.99])
def test_update_service_fee_valid_boundaries(test_db, new_fee):

    Services.create(service_code="123456", service_name="Consultation", fee=75.00)

    sc.update_service_fee("123456", new_fee)

    updated = sc.get_services_by_code("123456")

    assert updated is not None

    assert updated.fee == new_fee


# Verify that invalid updated fees raise FieldValueError and preserve the old fee.
@pytest.mark.parametrize("invalid_fee", [-0.01, -5.00, 1000.00, 1200.00])
def test_update_service_fee_invalid(test_db, invalid_fee):

    Services.create(service_code="123456", service_name="Consultation", fee=75.00)

    with pytest.raises(exc.FieldValueError) as exc_info:

        sc.update_service_fee("123456", invalid_fee)

    assert str(exc_info.value) == "Fee must be between 0.00 and 999.99."

    assert exc_info.value.field == "new_fee"

    assert sc.get_services_by_code("123456").fee == 75.00


# Verify that updating a nonexistent service raises ServiceNotFound.
def test_update_service_fee_nonexistent(test_db):

    with pytest.raises(exc.ServiceNotFound) as exc_info:

        sc.update_service_fee("999999", 50.00)

    assert str(exc_info.value) == "Service with code 999999 does not exist."

    assert exc_info.value.service_code == "999999"


# Verify that a soft-deleted service cannot have its fee updated.
def test_update_service_fee_soft_deleted(test_db):

    Services.create(service_code="123456", service_name="Consultation", fee=75.00, is_deleted=True)

    with pytest.raises(exc.ServiceNotFound) as exc_info:

        sc.update_service_fee("123456", 100.00)

    assert str(exc_info.value) == "Service with code 123456 does not exist."

    assert Services.get_by_id("123456").fee == 75.00


# Verify that deletion only sets is_deleted, leaving the database row intact.
def test_delete_service_valid(test_db):

    Services.create(service_code="123456", service_name="Consultation", fee=75.00)

    sc.delete_service("123456")

    assert sc.get_services_by_code("123456") is None

    stored = Services.get_by_id("123456")

    assert stored.is_deleted is True

    assert Services.select().count() == 1


# Verify that deleting a nonexistent service raises ServiceNotFound.
def test_delete_service_nonexistent(test_db):

    with pytest.raises(exc.ServiceNotFound) as exc_info:

        sc.delete_service("999999")

    assert str(exc_info.value) == "Service with code 999999 does not exist."

    assert exc_info.value.service_code == "999999"


# Verify that deleting the same service twice raises ServiceNotFound the second time.
def test_delete_service_twice(test_db):

    Services.create(service_code="123456", service_name="Consultation", fee=75.00)

    sc.delete_service("123456")

    with pytest.raises(exc.ServiceNotFound) as exc_info:

        sc.delete_service("123456")

    assert str(exc_info.value) == "Service with code 123456 does not exist."

    assert Services.get_by_id("123456").is_deleted is True


# Verify that get_all_services returns an empty list when the database is empty.
def test_get_all_services_empty(test_db):

    services = sc.get_all_services()

    assert services == []

    assert isinstance(services, list)


# Verify that get_all_services returns every non-deleted service.
def test_get_all_services_existing(test_db):

    Services.create(service_code="123456", service_name="Consultation", fee=75.00)

    Services.create(service_code="654321", service_name="Follow-up", fee=50.00)

    services = sc.get_all_services()

    assert isinstance(services, list)

    assert len(services) == 2

    assert {service.service_code for service in services} == {"123456", "654321"}

    assert all(isinstance(service, Services) for service in services)


# Verify that get_all_services excludes soft-deleted rows.
def test_get_all_services_excludes_soft_deleted(test_db):

    Services.create(service_code="123456", service_name="Consultation", fee=75.00)

    Services.create(service_code="654321", service_name="Deleted", fee=50.00, is_deleted=True)

    services = sc.get_all_services()

    assert len(services) == 1

    assert services[0].service_code == "123456"


# Verify that get_all_services returns an empty list when all services are deleted.
def test_get_all_services_all_soft_deleted(test_db):

    Services.create(service_code="123456", service_name="Deleted", fee=75.00, is_deleted=True)

    assert sc.get_all_services() == []
