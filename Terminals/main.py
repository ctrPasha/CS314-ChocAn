# This will be the main entr
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))
from Operator.operator import Operator
from Provider.provider import Provider
from Manager.manager import Manager

def main():
    run_main_menu()

def run_main_menu():
    # Main Terminal Interface (main menu)    
    option = 0

    while option != 5:
        option = get_option()
        match option:
            case 1:
                provider = Provider()
                provider.provider_interface()
                pass
                            
            case 2:
                operator = Operator()
                operator.operator_interface()
            
            case 3:
                manager = Manager()
                manager.manager_interface()
                pass
                
            case 4:
                instruction_message()
                pass
    
    print("You chose to exit the program.")
    print("Exiting...")
        
    
 
def get_option() -> int:
    option = 0
    while option <= 0 or option > 5:
        print("\n\nAvailable options:")
        print("1. Enter as Provider")
        print("2. Enter as Operator")
        print("3. Enter as Manager")
        print("4. Usage instructions")
        print("5. Quit\n")
        
        try:
            option = int(input("Enter your choice [1-5]: "))
            
            if option <= 0 or option > 5:
                print("Invalid option. Please enter [1-5].\n")
        except ValueError:
            print("Invalid input. Try again with a numeric value.")
        
    return option

   
def instruction_message():
    print("If you are a provider, you should press: 1 and enter your Provider Number")
    print("If you are an operator, press 2 and you can manage the database")
    print("If you are a manager, press 3 and you can generate the reports")
   
if __name__ == "__main__":
    main()