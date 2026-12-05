# This will be the main entry point of the Manager program!
import datetime
from services import manager_service as ms
from exceptions import (
    DatabaseError,
    FieldValueError,
    MemberNotFound,
    ProviderNotFound,
    ServiceNotFound
)
class Manager():
    def get_manager_option(self) -> int:
        option = 0
        
        while option <= 0 or option > 5:
            print("\n\nAvailable options for Managers:")
            print("1. View Accounts Payable Summary.")
            print("2. View Member Report")
            print("3. View Provider Report")
            print("4. Friday Report Generation")
            print("-----------------------------")
            print("5. Return back to main menu.\n")
            
            try:
                option = int(input("Enter your choice [1-5]: "))
           
                if option <= 0 or option > 5:
                    print("Invalid option. Please enter [1-5].")
           
            except ValueError:
                print("Please enter a valid number.")
        
        return option

    def manager_interface(self):
        option = 0
            
        while option != 5:
            option = self.get_manager_option()
                
            match option:
                case 1:
                    try:
                        end_date = datetime.datetime.strptime(
                        input("Enter current date (MM-DD-YYYY): "), "%m-%d-%Y")
                        start_date = end_date - datetime.timedelta(days=7)
                        report = ms.generate_accounts_payable(start_date, end_date)
                        
                        print("\nAccounts payable summary generated successfully.")
                        print(f"File location: {report}")


                    except ValueError:
                        print("Invalid date. Please enter a date in MM-DD-YYYY format.")
                    except FieldValueError as error:
                        print(error)
                    except DatabaseError as error:
                        print(error)
                    except OSError as error:
                        print(error)
                case 2:
                    try:
                        end_date = datetime.datetime.strptime(
                        input("Enter current date (MM-DD-YYYY): "), "%m-%d-%Y")
                        start_date = end_date - datetime.timedelta(days=7)
                        reports = ms.generate_member_reports(start_date, end_date)

                        if reports:
                            print(f"\n{len(reports)} member reports generated successfully.")
                        else:
                            print("\nNo member reports were generated for this date range.")

                    except ValueError:
                        print("Invalid date. Please enter a date in MM-DD-YYYY format.")
                    except FieldValueError as error:
                        print(error)
                    except DatabaseError as error:
                        print(error)
                    except OSError as error:
                        print(error)
                case 3:
                    try:
                        end_date = datetime.datetime.strptime(
                        input("Enter current date (MM-DD-YYYY): "), "%m-%d-%Y")
                        start_date = end_date - datetime.timedelta(days=7)
                        reports = ms.generate_provider_reports(start_date, end_date)

                        if reports:
                            print(f"\n{len(reports)} provider reports generated successfully.")
                        else:
                            print("\nNo member reports were generated for this date range.")

                    except ValueError:
                        print("Invalid date. Please enter a date in MM-DD-YYYY format.")
                    except FieldValueError as error:
                        print(error)
                    except DatabaseError as error:
                        print(error)
                    except OSError as error:
                        print(error)
                case 4:
                    try:
                        end_date = datetime.datetime.strptime(
                        input("Enter current date (MM-DD-YYYY): "), "%m-%d-%Y")
                        while end_date.weekday() != 4:
                           print("Date entered is not a Friday.")
                           end_date = datetime.datetime.strptime(
                           input("Enter current date (MM-DD-YYYY): "), "%m-%d-%Y")


                        start_date = end_date - datetime.timedelta(days=7)
                        ms.run_weekly_accounting(start_date, end_date)

                    except ValueError:
                        print("Invalid date. Please enter a date in MM-DD-YYYY format.")
                    except FieldValueError as error:
                        print(error)
                    except DatabaseError as error:
                        print(error)
                    except OSError as error:
                        print(error)
                case 5:
                    print("Returning to main menu...")