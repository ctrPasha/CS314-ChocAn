# This will be the main entry point of the provider program!

from chocan_dataclasses import ServiceRecord
from services import provider_service as ps
from exceptions import (
    DatabaseError,
    FieldValueError,
    MemberNotFound,
    ProviderNotFound,
    ServiceNotFound,
    FileWriteError
)
import datetime as dt


class Provider:

    def get_provider_option(self) -> int:
        """
        Function: get_provider_option
        Arguments: self
        Description: This function will let the provider to choose the menu options.
                     Function loops until provider enters a valid option
                     Function returns integer which is the option that provider chose.
                     The loop also checks for invalid options (numbers and data types)
        Return type: Integer (the option)
        """

        option = 0

        while option <= 0 or option > 5:
            print("\n\nAvailable options for Providers:")
            print("1. Validate member information.")
            print("2. Submit service record")
            print("-----------------------------")
            print("3. Look up service codes")
            print("4. View Provider Directory")
            print("-----------------------------")
            print("5. Return back to main menu.\n")

            try:
                option = int(input("Enter your choice [1-5]: "))

                if option <= 0 or option > 5:
                    print("Invalid option. Please enter [1-5].")

            except ValueError:
                print("Please enter a valid number.")

        return option

    def provider_interface(self):
        """
        Function: provider_interface
        Arguments: self
        Description: This function handles an option that provider chose. Function has an infinite loop, until 
                     provider enters 5 which will bring them back to the main menu
                     The loop handles the option with match/case statements.
        Return type: None
        """

        # Validate provider ID before allowing access
        provider_id = input("Enter your Provider ID: ")

        try:
            result = ps.check_provider_exists(provider_id)

            if not result:
                raise ProviderNotFound(
                    f"Provider with ID {provider_id} does not exist.",
                    provider_id
                )

            print("Provider ID validated successfully.")

        except ProviderNotFound as error:
            print(error)
            return

        except DatabaseError as error:
            print(error)
            return

        # Provider menu
        option = 0

        while option != 5:
            option = self.get_provider_option()

            match option:

                case 1:
                    print("\nEnter the member's ID for validation.")
                    member_id = input("Enter Member ID: ")

                    try:
                        result = ps.validate_member(member_id)

                        if result:
                            print("Member is valid.")
                        else:
                            print("Member is not valid.")

                    except MemberNotFound as error:
                        print(error)

                    except DatabaseError as error:
                        print(error)

                    except ValueError as error:
                        print(error)

                case 2:
                    print("\nSubmit Service Record")

                    member_id = input("Enter Member ID: ")
                    service_code = input("Enter Service Code: ")

                    date_input = input(
                        "Enter Date of Service (MM-DD-YYYY): "
                    )

                    comments = input("Enter Comments: ")
                    while len(comments) > 100:
                        print("Comments cannot exceed 100 characters.")
                        comments = input("Enter Comments: ")

                    try:
                        service_date = dt.datetime.strptime(
                            date_input, "%m-%d-%Y"
                        ).date()

                        record = ServiceRecord(
                            service_date=service_date,
                            member=member_id,
                            provider=provider_id,
                            service_code=service_code,
                            comments=comments if comments else None
                        )

                        ps.submit_service_record(record)

                        print("Service record submitted successfully.")

                    except ValueError as error:
                        print(f"Invalid date or field value: {error}")

                    except (DatabaseError, FieldValueError,
                            MemberNotFound, ProviderNotFound,
                            ServiceNotFound) as error:
                        print(error)

                case 3:
                    print("\nLook Up Service Code")

                    code = input("Enter Service Code: ")

                    try:
                        service = ps.get_service(code)

                        if service:
                            print(f"Service Name: {service.name}")
                            print(f"Service Code: {service.code}")
                            print(f"Service Fee: ${service.fee}")
                        else:
                            print("Service code not found.")

                    except ServiceNotFound as error:
                        print(error)

                    except DatabaseError as error:
                        print(error)

                case 4:
                    try:
                        ps.send_provider_directory()

                        print(
                            "Provider directory generated successfully."
                        )

                    except DatabaseError as error:
                        print(error)
                    except FileWriteError as error:
                        print(error)
                    except ValueError as error:
                        print(error)

                case 5:
                    print("Returning to main menu...")
