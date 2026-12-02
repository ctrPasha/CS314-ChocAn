import pytest
import exceptions as exc
from controllers import providers_controller as pc
from database.providers.providers_model import Providers


def create_test_provider(**overrides):
    """Create a valid provider directly in the isolated test database."""
    data = {
        "provider_id": "123456789",
        "name": "Test Provider",
        "address": "123 Test St",
        "city": "Portland",
        "state": "OR",
        "zip_code": "97201",
        "is_deleted": False,
    }
    data.update(overrides)
    return Providers.create(**data)


def valid_provider_data(**overrides):
    """Valid arguments for the add_provider and update_provider controllers."""
    data = {
        "name": "Test Provider",
        "street_address": "123 Test St",
        "city": "Portland",
        "state": "OR",
        "zip_code": "97201",
    }
    data.update(overrides)
    return data


# Verify that looking up a nonexistent provider returns None.
def test_get_provider_by_id_none(test_db):

    provider = pc.get_provider_by_id("123456789")

    assert provider is None


# Verify an existing provider is returned with the correct stored fields.
def test_get_provider_by_id_existing(test_db):

    created = create_test_provider()

    retrieved = pc.get_provider_by_id("123456789")

    assert retrieved is not None

    assert retrieved.provider_id == created.provider_id

    assert retrieved.name == created.name

    assert retrieved.address == created.address

    assert retrieved.city == created.city

    assert retrieved.state == created.state

    assert retrieved.zip_code == created.zip_code


# Verify soft-deleted providers cannot be retrieved by ID.
def test_get_provider_by_id_soft_deleted(test_db):

    create_test_provider(is_deleted=True)

    assert pc.get_provider_by_id("123456789") is None


# Verify the first generated provider ID is 000000001.
def test_generate_provider_id_empty(test_db):

    assert pc.generate_provider_id() == "000000001"


# Verify the next ID increments the existing provider ID.
def test_generate_provider_id_existing(test_db):

    create_test_provider(provider_id="000000025")

    assert pc.generate_provider_id() == "000000026"


# Verify generated IDs preserve the nine-digit format and leading zeros.
def test_generate_provider_id_leading_zeroes(test_db):

    create_test_provider(provider_id="000000009")

    assert pc.generate_provider_id() == "000000010"


# Verify ID generation uses the highest stored provider ID.
def test_generate_provider_id_uses_highest_id(test_db):

    create_test_provider(provider_id="000000025")

    create_test_provider(provider_id="000000010")

    assert pc.generate_provider_id() == "000000026"


# Verify ID generation fails when the maximum nine-digit ID is reached.
def test_generate_provider_id_limit(test_db):

    create_test_provider(provider_id="999999999")

    with pytest.raises(ValueError) as exc_info:

        pc.generate_provider_id()

    assert (
        str(exc_info.value)
        == "Provider ID limit reached. Cannot generate a new provider ID."
    )


# Verify a provider is created with valid data and stored correctly.
def test_add_provider_valid(test_db):

    created = pc.add_provider(**valid_provider_data())

    retrieved = pc.get_provider_by_id(created.provider_id)

    assert retrieved is not None

    assert retrieved.provider_id == "000000001"

    assert retrieved.name == "Test Provider"

    assert retrieved.address == "123 Test St"

    assert retrieved.city == "Portland"

    assert retrieved.state == "OR"

    assert retrieved.zip_code == "97201"

    assert retrieved.is_deleted is False

    assert Providers.select().count() == 1


# Verify each newly created provider receives a unique sequential ID.
def test_add_provider_auto_increment(test_db):

    first = pc.add_provider(**valid_provider_data())

    second = pc.add_provider(**valid_provider_data(name="Second Provider"))

    assert first.provider_id == "000000001"

    assert second.provider_id == "000000002"

    assert pc.get_provider_by_id(first.provider_id).name == "Test Provider"

    assert pc.get_provider_by_id(second.provider_id).name == "Second Provider"

    assert Providers.select().count() == 2


# Verify soft-deleted provider IDs are not reused.
def test_add_provider_soft_delete_no_id_reuse(test_db):

    first = pc.add_provider(**valid_provider_data())

    pc.delete_provider(first.provider_id)

    second = pc.add_provider(**valid_provider_data(name="Second Provider"))

    assert first.provider_id == "000000001"

    assert second.provider_id == "000000002"

    assert pc.get_provider_by_id(first.provider_id) is None

    assert Providers.get_by_id(first.provider_id).is_deleted is True

    assert Providers.select().count() == 2


# Verify invalid provider names raise FieldValueError and create no row.
@pytest.mark.parametrize("invalid_name", ["", "A" * 26])
def test_add_provider_invalid_name(test_db, invalid_name):

    with pytest.raises(exc.FieldValueError) as exc_info:

        pc.add_provider(**valid_provider_data(name=invalid_name))

    assert (
        str(exc_info.value) == "Provider name must be between 1 and 25 characters long."
    )

    assert exc_info.value.field == "name"

    assert Providers.select().count() == 0


# Verify invalid street addresses raise FieldValueError and create no row.
@pytest.mark.parametrize("invalid_street_address", ["", "A" * 26])
def test_add_provider_invalid_street_address(test_db, invalid_street_address):

    with pytest.raises(exc.FieldValueError) as exc_info:

        pc.add_provider(**valid_provider_data(street_address=invalid_street_address))

    assert (
        str(exc_info.value)
        == "Street address must be between 1 and 25 characters long."
    )

    assert exc_info.value.field == "street_address"

    assert Providers.select().count() == 0


# Verify invalid cities raise FieldValueError and create no row.
@pytest.mark.parametrize("invalid_city", ["", "A" * 15])
def test_add_provider_invalid_city(test_db, invalid_city):

    with pytest.raises(exc.FieldValueError) as exc_info:

        pc.add_provider(**valid_provider_data(city=invalid_city))

    assert str(exc_info.value) == "City must be between 1 and 14 characters long."

    assert exc_info.value.field == "city"

    assert Providers.select().count() == 0


# Verify invalid state abbreviations raise FieldValueError and create no row.
@pytest.mark.parametrize("invalid_state", ["", "A", "AAA"])
def test_add_provider_invalid_state(test_db, invalid_state):

    with pytest.raises(exc.FieldValueError) as exc_info:

        pc.add_provider(**valid_provider_data(state=invalid_state))

    assert str(exc_info.value) == "State must be a 2-character abbreviation."

    assert exc_info.value.field == "state"

    assert Providers.select().count() == 0


# Verify invalid ZIP codes raise FieldValueError and create no row.
@pytest.mark.parametrize("invalid_zip_code", ["", "1234", "123456", "ABCDE", "A1234"])
def test_add_provider_invalid_zip_code(test_db, invalid_zip_code):

    with pytest.raises(exc.FieldValueError) as exc_info:

        pc.add_provider(**valid_provider_data(zip_code=invalid_zip_code))

    assert str(exc_info.value) == "Zip code must be a 5-digit number."

    assert exc_info.value.field == "zip_code"

    assert Providers.select().count() == 0


# Verify a provider can be updated while retaining its original ID.
def test_update_provider_valid(test_db):

    created = pc.add_provider(**valid_provider_data())

    result = pc.update_provider(
        created.provider_id,
        **valid_provider_data(
            name="Updated Provider",
            street_address="456 Updated St",
            city="Salem",
            state="WA",
            zip_code="98101",
        ),
    )

    retrieved = pc.get_provider_by_id(created.provider_id)

    assert result is None

    assert retrieved.name == "Updated Provider"

    assert retrieved.address == "456 Updated St"

    assert retrieved.city == "Salem"

    assert retrieved.state == "WA"

    assert retrieved.zip_code == "98101"

    assert retrieved.provider_id == created.provider_id


# Verify updating a nonexistent provider raises ProviderNotFound.
def test_update_provider_nonexistent(test_db):

    with pytest.raises(exc.ProviderNotFound) as exc_info:

        pc.update_provider("000000999", **valid_provider_data())

    assert str(exc_info.value) == "Provider with ID 000000999 does not exist."

    assert exc_info.value.provider_id == "000000999"


# Verify a soft-deleted provider cannot be updated.
def test_update_provider_soft_deleted(test_db):

    created = pc.add_provider(**valid_provider_data())

    pc.delete_provider(created.provider_id)

    with pytest.raises(exc.ProviderNotFound) as exc_info:

        pc.update_provider(
            created.provider_id, **valid_provider_data(name="Updated Provider")
        )

    assert (
        str(exc_info.value) == f"Provider with ID {created.provider_id} does not exist."
    )

    assert exc_info.value.provider_id == created.provider_id


# Verify invalid provider ID formats raise FieldValueError.
@pytest.mark.parametrize("invalid_id", ["", "123", "1234567890", "ABC123456"])
def test_update_provider_invalid_id(test_db, invalid_id):

    with pytest.raises(exc.FieldValueError) as exc_info:

        pc.update_provider(invalid_id, **valid_provider_data())

    assert str(exc_info.value) == "Provider ID must be a 9-digit number."

    assert exc_info.value.field == "provider_id"


# Verify an invalid updated name is rejected without modifying the provider.
@pytest.mark.parametrize("invalid_name", ["", "A" * 26])
def test_update_provider_invalid_name(test_db, invalid_name):

    created = pc.add_provider(**valid_provider_data())

    with pytest.raises(exc.FieldValueError) as exc_info:

        pc.update_provider(
            created.provider_id, **valid_provider_data(name=invalid_name)
        )

    assert (
        str(exc_info.value) == "Provider name must be between 1 and 25 characters long."
    )

    assert exc_info.value.field == "name"

    assert pc.get_provider_by_id(created.provider_id).name == "Test Provider"


# Verify an invalid updated address is rejected without modifying the provider.
@pytest.mark.parametrize("invalid_street_address", ["", "A" * 26])
def test_update_provider_invalid_street_address(test_db, invalid_street_address):

    created = pc.add_provider(**valid_provider_data())

    with pytest.raises(exc.FieldValueError) as exc_info:

        pc.update_provider(
            created.provider_id,
            **valid_provider_data(street_address=invalid_street_address),
        )

    assert (
        str(exc_info.value)
        == "Street address must be between 1 and 25 characters long."
    )

    assert exc_info.value.field == "street_address"

    assert pc.get_provider_by_id(created.provider_id).address == "123 Test St"


# Verify an invalid updated city is rejected without modifying the provider.
@pytest.mark.parametrize("invalid_city", ["", "A" * 15])
def test_update_provider_invalid_city(test_db, invalid_city):

    created = pc.add_provider(**valid_provider_data())

    with pytest.raises(exc.FieldValueError) as exc_info:

        pc.update_provider(
            created.provider_id, **valid_provider_data(city=invalid_city)
        )

    assert str(exc_info.value) == "City must be between 1 and 14 characters long."

    assert exc_info.value.field == "city"

    assert pc.get_provider_by_id(created.provider_id).city == "Portland"


# Verify an invalid updated state is rejected without modifying the provider.
@pytest.mark.parametrize("invalid_state", ["", "A", "AAA"])
def test_update_provider_invalid_state(test_db, invalid_state):

    created = pc.add_provider(**valid_provider_data())

    with pytest.raises(exc.FieldValueError) as exc_info:

        pc.update_provider(
            created.provider_id, **valid_provider_data(state=invalid_state)
        )

    assert str(exc_info.value) == "State must be a 2-character abbreviation."

    assert exc_info.value.field == "state"

    assert pc.get_provider_by_id(created.provider_id).state == "OR"


# Verify an invalid updated ZIP is rejected without modifying the provider.
@pytest.mark.parametrize("invalid_zip_code", ["", "1234", "123456", "ABCDE", "A1234"])
def test_update_provider_invalid_zip_code(test_db, invalid_zip_code):

    created = pc.add_provider(**valid_provider_data())

    with pytest.raises(exc.FieldValueError) as exc_info:

        pc.update_provider(
            created.provider_id, **valid_provider_data(zip_code=invalid_zip_code)
        )

    assert str(exc_info.value) == "Zip code must be a 5-digit number."

    assert exc_info.value.field == "zip_code"

    assert pc.get_provider_by_id(created.provider_id).zip_code == "97201"


# Verify deletion marks a provider as soft-deleted without removing its row.
def test_delete_provider_valid(test_db):

    created = pc.add_provider(**valid_provider_data())

    result = pc.delete_provider(created.provider_id)

    assert result is None

    assert pc.get_provider_by_id(created.provider_id) is None

    assert Providers.get_by_id(created.provider_id).is_deleted is True

    assert Providers.select().count() == 1


# Verify deleting a nonexistent provider raises ProviderNotFound.
def test_delete_provider_nonexistent(test_db):

    with pytest.raises(exc.ProviderNotFound) as exc_info:

        pc.delete_provider("000000999")

    assert str(exc_info.value) == "Provider with ID 000000999 does not exist."

    assert exc_info.value.provider_id == "000000999"


# Verify a provider cannot be deleted twice.
def test_delete_provider_soft_deleted(test_db):

    created = pc.add_provider(**valid_provider_data())

    pc.delete_provider(created.provider_id)

    with pytest.raises(exc.ProviderNotFound) as exc_info:

        pc.delete_provider(created.provider_id)

    assert (
        str(exc_info.value) == f"Provider with ID {created.provider_id} does not exist."
    )

    assert Providers.get_by_id(created.provider_id).is_deleted is True

    assert Providers.select().count() == 1


# Verify an empty database produces an empty provider list.
def test_get_all_providers_empty(test_db):

    assert pc.get_all_providers() == []


# Verify all existing, non-deleted providers are returned as a list.
def test_get_all_providers_existing(test_db):

    first = create_test_provider(provider_id="000000001", name="First Provider")

    second = create_test_provider(provider_id="000000002", name="Second Provider")

    providers = pc.get_all_providers()

    assert isinstance(providers, list)

    assert len(providers) == 2

    assert all(isinstance(provider, Providers) for provider in providers)

    assert {provider.provider_id for provider in providers} == {
        first.provider_id,
        second.provider_id,
    }


# Verify the provider list excludes soft-deleted rows.
def test_get_all_providers_excludes_soft_deleted(test_db):

    active = create_test_provider(provider_id="000000001", name="Active Provider")

    create_test_provider(
        provider_id="000000002", name="Deleted Provider", is_deleted=True
    )

    providers = pc.get_all_providers()

    assert len(providers) == 1

    assert providers[0].provider_id == active.provider_id

    assert providers[0].is_deleted is False


# Verify the provider list is empty when every provider is deleted.
def test_get_all_providers_all_soft_deleted(test_db):

    create_test_provider(is_deleted=True)

    assert pc.get_all_providers() == []
