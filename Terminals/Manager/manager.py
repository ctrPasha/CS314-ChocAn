# This will be the main entry point of the Manager program!
from services import manager_service as ms

class Manager():
    def get_manager_option(self) -> int:
        option = 0
        
        while option <= 0 or option > 7:
            print("\n\nAvailable options for Managers:")
            print("1. View Accounts Payable Summary.")
            print("2. View Member Report")
            print("3. View Provider Report")
            print("4. Friday Report Generation")
            print("-----------------------------")
            print("5. Return back to main menu.\n")
            
            option = int(input("Enter your choice [1-5]: "))
            
            if option <= 0 or option > 5:
                print("Invalid option. Please enter [1-5].")
        
        return option

    def manager_interface(self):
        option = 0
            
        while option != 5:
            option = self.get_manager_option()
                
            match option:
                case 1:
                    pass
                case 2:
                    pass
                case 3:
                    pass
                case 4:
                    pass