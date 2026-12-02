"""
This service provides an interface for validating provider IDs, member validation and lookup,
and submitting billing records for services. It can also retrieve and return the provider 
directory.
"""
############## Imports ##############
from pathlib import Path
from peewee import PeeweeException

from controllers import (
    member_controllers, 
    providers_controller, 
    services_controller, 
    service_records_controller
)
from exceptions import DatabaseError, MemberNotFound, ServiceNotFound
from chocan_dataclasses import Service, ServiceRecord

############## Global variables ##############
OUTBOX_FILEPATH = Path(__file__).resolve().parent / Path("outbox")

# Cached provider directory, loaded when generate_provider_directory is first called
provider_directory: ProviderDirectory = None


############## Classes ##############
class ProviderDirectory:
    def __init__(self):
        self.services: dict[Service] = None

    @staticmethod
    def generate_directory():
        """
        Generate a ProviderDirectory object loaded with the provider directory from the database.
        """
        directory = ProviderDirectory()
        # TODO services_controller.get_all_services()
        # TODO generate dictionary indexed by service code, assign it to directory.services

        raise NotImplementedError()
    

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
            self.generate_directory()

        raise NotImplementedError()


    def send_directory_email(self, filepath):
        """
        Format the generated directory as a string and save it to the file path.
        Parameters:
            filepath: The pathname of the file to be created. Will be overwritten if it exists.
        Raises:
            FileWriteError: If the write to file fails.
        """
        if not self.services:
            self.generate_directory()

        raise NotImplementedError()


############## Methods ##############
def send_provider_directory():
    """
    Generates the provider directory and saves it to the outbox as a formatted file.
    Raises:
        FileWriteError: If the write to file fails.
    """
    if not provider_directory:
        provider_directory = ProviderDirectory.generate_directory()
    
    raise NotImplementedError()


def get_service(code: str) -> Service:
    """
    Retrieves a service from the provider directory by service code.
    Parameters:
        code: 6-digit service code string. Doesn't raise an error if it's not a 6-digit string, just returns None.
    Returns:
        Either a Service object with the service's information, or None if no matching service was found.
    """
    if not provider_directory:
        provider_directory = ProviderDirectory.generate_directory()

    raise NotImplementedError()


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
    raise NotImplementedError()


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

    except MemberNotFound as e:
        # TODO remove when MemberNotFound added to controller function
        raise
    except ValueError as e:
        # Member status is not a valid string
        raise DatabaseError from e
    except PeeweeException as e:
        raise DatabaseError("Database transaction failed") from e

    return result
