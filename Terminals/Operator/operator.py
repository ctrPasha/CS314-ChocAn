# This will be the main entry point of the operator program!

import services.operator_service as dc
from chocan_dataclasses import PersonData
from exceptions import DatabaseError, FieldValueError, MemberNotFound, ProviderNotFound

class Operator:
    
    """
    Function: get_operator_option
    Arguments: self
    Description: This function will let the operator to choose the menu options.
                 Function loops until operator enters a valid option
                 Function returns integer which is the option that operator chose.
                 The loop also checks for invalid options (numbers and data types)
    Return type: Integer (the option)
    """
    
    def get_operator_option(self) -> int:
        option:int = 0
        
        while option <= 0 or option > 7:
            print("\n\nAvailable options for Operators:")
            print("1. Add member.")
            print("2. Remove member.")
            print("3. Update member information")
            print("-----------------------------")
            print("4. Add provider")
            print("5. Remove provider")
            print("6. Update provider information")
            print("-----------------------------")
            print("7. Return back to main menu.\n")
            
            try:
                option = int(input("Enter your choice [1-7]: "))     
                if option <= 0 or option > 7:
                    print("\nInvalid option. Please enter [1-7].")
            except ValueError:
                print("\nInvalid input. Please enter a numeric value.")
        
        return option
    
    """
    Function: operator_interface
    Arguments: self
    Description: This function handles an option that operator chose. Function has an infinite loop, until 
                 operator enters 7 which will bring them back to the main menu
                 The loop handles the option with match/case statements.
    Return type: None
    """
    
    def operator_interface(self) -> None:
        option = 0
        
        while option != 7:
            option = self.get_operator_option()
            
            match option:
                case 1:
                    print("\nYou chose to add new member. Enter following information:")
                    data:PersonData = self.get_valid_member()
                    
                    try:
                        dc.add_member('A', data)
                    except FieldValueError as e:
                        print(f"\nInput error: {e}")
                    except DatabaseError as e:
                        print(f"\nDatabase error: {e}")
                               
                case 2:
                    print("You chose to remove member.")
                    member_id = input("Enter member number (9 digits): ")
                    
                    try:
                        if len(member_id) != 9 or not member_id.isdigit():
                            raise ValueError("Member ID has to be 9 digits!")
                                
                        dc.remove_member(member_id)
                        print("Member successfully removed.")
                                            
                    except ValueError as e:
                        print(f"\nInput error: {e}")
                    except MemberNotFound as e:
                        print(f"\nMember not found: {e}")
                    except DatabaseError as e:
                        print(f"\nDatabase error: {e}")
                        
                
                case 3:
                    print("You chose to update member information.")

                    member_id = input("Enter member number (9 digits): ")
                    try:
                        if len(member_id) != 9 or not member_id.isdigit():
                            raise ValueError("Member ID has to be 9 digits!")
                        
                        if not dc.check_member_exists(member_id):
                            raise MemberNotFound(f"Member with id: {member_id} doesn't exist")
                        
                        new_data = self.get_valid_member()
                        
                        dc.update_member(member_id, new_data)
                        
                        print(f"Member with id: {member_id} has been updated.")
                        
                    except ValueError as e:
                        print(f"Input error: {e}")                    
                    except MemberNotFound as e:
                        print(f"Member Not Found: {e}")
                    
                case 4:
                    print("You chose to add a new provider. Enter following information.")
                    data:PersonData = self.get_valid_provider()
                    
                    try:
                        dc.add_provider(data)
                        print("\nProvider successfully added.") 
                    except DatabaseError as e:
                        print(f"\nDatabase error: {e}")
                   
                case 5:
                    print("You chose to remove provider.")
                    
                    try:
                        provider_id = input("Enter provider number (9 digits): ")
                        if len(provider_id) != 9 or not provider_id.isdigit():
                            raise ValueError("Invalid ID format.")
                        
                        dc.remove_provider(provider_id)
                        print(f"\nProvider with ID: {provider_id} has been removed successfuly.")                        
                        
                    except ValueError as e:
                        print(f"\nInput error: {e}")
                    except ProviderNotFound as e:
                        print(f"\nProvider not found: {e}")
                    except DatabaseError as e:
                        print(f"\nDatabase error: {e}")
                        

                case 6:
                    print("You chose to update provider information.")
                    provider_id = input("Enter provider's number (9 digits): ")
                    
                    try:
                        if len(provider_id) != 9 or not provider_id.isdigit():
                            raise ValueError("Provider ID has to be 9 digits!")
                        
                        if not dc.check_provider_exists(provider_id):
                            raise ProviderNotFound(f"Provider with ID: {provider_id} does not exist.")
                        
                        new_data = self.get_valid_provider()
                        dc.update_provider(provider_id, new_data)          
                        print(f"Provider with ID: {provider_id} has been updated.")
                    except ValueError as e:
                        print(f"Input error: {e}")
                    except ProviderNotFound as e:
                        print(f"Provider Not Found: {e}")
                        
    """
    Function: get_valid_member
    Arguments: self
    Description: This function will loop and retrieve the valid member information until operator enters
                 the right information. Once operator enters the right information, the function will return it.
                 This function is used to gather MEMBER information.
    Return type: PersonData which is DTO (Data Transfer Object)
    """
    
    def get_valid_member(self) -> PersonData:
        valid:bool = False        
    
        while not valid:
            try:
                member = PersonData(
                    name            = input("\nEnter member name: "),
                    street_address  = input("Enter member's street address: "),
                    city            = input("Enter member's city: "),
                    state           = input("Enter member's state (2 letters): "),
                    zip_code        = input("Enter member's zip code: ")
                )
                
                valid = True
                return member
            except ValueError as e:
                print(f"\nInput error: {e}")
                print("Please try again.\n")
            except FieldValueError as e:
                print(f"Error: {e}")
                
    """
        Function: get_valid_provider
        Arguments: self
        Description: This function will loop and retrieve the valid provider information until operator enters
                     the right information. Once operator enters the right information, the function will return it.
                     This function is used to gather PROVIDER information.
        Return type: PersonData which is DTO (Data Transfer Object)
        """
    def get_valid_provider(self) -> PersonData:
        valid:bool = False
        
        while not valid:
            try:
                provider = PersonData(
                    name            = input("\nEnter provider name: "),
                    street_address  = input("Enter provider's street address: "),
                    city            = input("Enter provider's city: "),
                    state           = input("Enter provider's state (2 letters): "),
                    zip_code        = input("Enter provider's zip code: ")
                )
                
                valid = True
                return provider
            except ValueError as e:
                print(f"\nInput error: {e}")
                print("Please try again.\n")                
            except FieldValueError as e:
                print(f"Error: {e}")