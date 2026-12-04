"""
This service provides an interface for validating provider IDs, member validation and lookup,
and submitting billing records for services. It can also retrieve and return the provider 
directory.
"""
############## Imports ##############
from pathlib import Path
import datetime as dt
from dataclasses import asdict
from peewee import PeeweeException

from controllers import (
    member_controllers, 
    providers_controller, 
    services_controller, 
    service_records_controller
)
from exceptions import DatabaseError, MemberNotFound, ServiceNotFound, FileWriteError
from chocan_dataclasses import Service, ServiceRecord

############## Global variables ##############
OUTBOX_FILEPATH = Path(__file__).resolve().parent / Path("outbox")
PROVIDER_DIR_FILEPATH = "ProviderDirectory_%s"

# Cached provider directory, loaded when generate_provider_directory is first called
provider_directory = None

############## Classes ##############
class ProviderDirectory:
    def __init__(self):
        self.services: dict[Service] = {}

    @staticmethod
    def generate_directory():
        """
        Generate a ProviderDirectory object loaded with the provider directory from the database.
        """
        new_directory = ProviderDirectory()
        try:
            all_services = services_controller.get_all_services()
        except PeeweeException as ex:
            raise DatabaseError("Could not retrieve services from databse.") from ex

        for service in all_services:
            new_service = Service(
                code=service.service_code,
                name=service.service_name,
                fee=service.fee
            )
            new_directory.services[service.service_code] = new_service

        return new_directory


    def search_directory(self, service_code: str) -> Service | None:
        """
        Searches the directory for the given service code and returns the corresponding service's
        information.
        Parameters:
            service_code: 6-digit service code string. Doesn't raise an error if it's not a 6-digit string, just returns None.
        Returns:
            Either a Service object with the service's information, or None if no matching service was found.
        """
        if not self.services:
            raise ValueError("This object does not have a provider directory generated. Create a new object using ProviderDirectory.generate_directory().")

        return self.services.get(service_code)


    def send_directory_email(self):
        """
        Format the generated directory as a string and save it to the file path.
        Parameters:
            filepath: The pathname of the file to be created. Will be overwritten if it exists.
        Raises:
            FileWriteError: If the write to file fails.
        """
        today = dt.datetime.today().strftime("%Y%m%d_%H%S")
        filepath = OUTBOX_FILEPATH / Path(PROVIDER_DIR_FILEPATH % today)

        if not self.services:
            raise ValueError("This object does not have a provider directory generated. Create a new object using ProviderDirectory.generate_directory().")

        msg = (
            "                    Service Name                    |  Code  |   Fee   \n" +
            "----------------------------------------------------+--------+---------"
        )

        service_list = list(self.services.values())
        service_list.sort()

        for service in service_list:
            fee_str = f"${service.fee:.2f}"
            msg = msg + f"\n {service.name:<50} | {service.code:<6} | {fee_str:7}"

        try:
            with open(filepath, "w") as writer:
                writer.write(msg)
        except IOError as ex:
            raise FileWriteError(filepath, "Couldn't output provider directory to file.")


############## Methods ##############
def send_provider_directory():
    """
    Generates the provider directory and saves it to the outbox as a formatted file.
    Raises:
        FileWriteError: If the write to file fails.
        DatabaseError: If the database transaction fails to retrieve the service list
        ValueError:
    """
    global provider_directory
    if not provider_directory:
        provider_directory = ProviderDirectory.generate_directory()

    provider_directory.send_directory_email()


def get_service(code: str) -> Service:
    """
    Retrieves a service from the provider directory by service code.
    Parameters:
        code: 6-digit service code string. Doesn't raise an error if it's not a 6-digit string, just returns None.
    Returns:
        Either a Service object with the service's information, or None if no matching service was found.
    """
    global provider_directory
    if not provider_directory:
        provider_directory = ProviderDirectory.generate_directory()

    result = provider_directory.search_directory(code)
    return result
        


def submit_service_record(service_record: ServiceRecord):
    """
    Submits the provided service record into the database.
    Parameters:
        service_record: The data for the service provided.
    Raises:
        ServiceNotFound: If the service's service code is not valid.
        ProviderNotFound: If the service's provider ID is not found in the database.
        MemberNotFound: If the service's member ID is not found in the database.
        FieldValueError: If a field has an invalid value.
        DatabaseError: If the database transaction fails.
    """
    try:
        service_records_controller.add_service_record(
            **asdict(service_record)
        )
    except PeeweeException as ex:
        raise DatabaseError("Failed to submit service record") from ex


def validate_member(member_id: str) -> bool:
    """
    Checks the status of the given member_id.
    Parameters:
        member_id: Member ID string. Doesn't raise an error if it's not a 9-digit string, just returns False.
    Returns:
        True if the member's status is "A" (active) and false otherwise.
    Raises:
        MemberNotFound: If no member with this ID exists.
        DatabaseError: If the database transaction fails or if the member has an incorrect staus string.
    """
    try:
        result = member_controllers.validate_member(member_id)

    except ValueError as e:
        # Member status is not a valid string
        raise DatabaseError from e
    except PeeweeException as e:
        raise DatabaseError("Database transaction failed") from e

    return result

def check_provider_exists(provider_id: str) -> bool:
    """
    Checks database for provider with `provider_id`.
    Parameters:
        provider_id: Provider ID string. Doesn't raise an error if it's not a 9-digit string, just returns False.
    Returns:
        True if a provider with this ID exists and False otherwise.
    Raises:
        DatabaseError: If the database transaction fails.
    """
    try:
        result = providers_controller.get_provider_by_id(provider_id)
    except PeeweeException as ex:
        raise DatabaseError("Database transaction failed") from ex

    return (result is not None)