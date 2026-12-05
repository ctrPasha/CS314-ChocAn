"""
This service provides an interface for generating member and provider reports, accounts payable
summaries, and EFT data. Reports and EFT data are stored as files in the member_reports, 
provider_reports, and eft_data directories in the data_center package.
"""
import datetime 
from controllers import service_records_controller as src
from database.service_records.service_records_model import ServiceRecords
import exceptions as ex 
from peewee import PeeweeException, IntegrityError
from pathlib import Path


def get_weekly_records(
    start_date: datetime.datetime,
    end_date: datetime.datetime
) -> list[ServiceRecords]:
    """
    Retrieve all service records recorded during a specified period.

    Parameters:
        start_date: Inclusive start of the reporting period.
        end_date: Exclusive end of the reporting period.
        
 	Returns:
		A list of paths to generated report files.
		Returns an empty list if no reports were generated.

    Raises:
        FieldValueError: If either datetime is invalid.
        DatabaseError: If the database transaction fails.
    """

    try:
        records = src.get_records_by_date_range(start_date, end_date)
        return records

    except PeeweeException as e:
        raise ex.DatabaseError("Database transaction failed") from e


#-------------------------#
# Generate Member Reports #
#-------------------------#



def generate_member_reports(
    start_date: datetime.datetime,
    end_date: datetime.datetime
) -> list[Path]:
    """
    Generate a report file for each member who received services
    during the reporting period.

    Each report includes the member's information and a list of
    services received, sorted by service date.

    Raises:
        FieldValueError: If the date range is invalid.
        DatabaseError: If a database operation fails.
        OSError: If a report file cannot be written.
    """

    records = get_weekly_records(start_date, end_date)

    # Group records by member ID
    member_records = {}

    for record in records:
        member_id = record.member_id

        if member_id not in member_records:
            member_records[member_id] = []

        member_records[member_id].append(record)

    # Directory where member reports are saved
    report_directory = Path("data_center/member_reports")
    report_directory.mkdir(parents=True, exist_ok=True)

    generated_files = []
    
    # Generate a report for each member
    for member_id, member_services in member_records.items():

        # Sort records by service date
        member_services.sort(key=lambda r: (r.service_date, r.record_id))

        # Get member information through the foreign key
        member_info = member_services[0].member

        # Format report date for filename
        report_date = datetime.date.today().strftime("%m-%d-%Y")
        
        report_filename = report_directory / (
    		f"{member_info.name}_{member_id}_"
    		f"{start_date:%m-%d-%Y}_to_{end_date:%m-%d-%Y}_"
   		 	f"generated_{report_date}.txt"
	    )

        with report_filename.open("w", encoding="utf-8") as report_file:

            report_file.write("Member Information:\n")
            report_file.write(f"Name: {member_info.name}\n")
            report_file.write(f"ID: {member_info.member_id}\n")
            report_file.write(f"Address: {member_info.street_address}\n")
            report_file.write(f"City: {member_info.city}\n")
            report_file.write(f"State: {member_info.state}\n")
            report_file.write(f"Zip: {member_info.zip_code}\n\n")

            report_file.write("Services Received:\n")

            for service in member_services:

                report_file.write(
                    f"Date: {service.service_date.strftime('%m-%d-%Y')} | "
                    f"Provider: {service.provider.name} | "
                    f"Service: {service.service_code.service_name}\n"
                )
        generated_files.append(report_filename)

    return generated_files
#---------------------------#
# Generate Provider Reports #
#---------------------------#


def generate_provider_reports(
    start_date: datetime.datetime,
    end_date: datetime.datetime
) -> list[Path]:
    """
    Generate a report file for each provider who performed services
    during the reporting period.

    Each report includes consultation details, the number of
    consultations, and the total amount owed to the provider.

    Raises:
        FieldValueError: If the date range is invalid.
        DatabaseError: If a database operation fails.
        OSError: If a report file cannot be written.
        
    Returns:
        A list of paths to generated report files.
    	Returns an empty list if no reports were generated.
    """

    records = get_weekly_records(start_date, end_date)

    # Group records by provider ID
    provider_records = {}

    for record in records:
        provider_id = record.provider_id

        if provider_id not in provider_records:
            provider_records[provider_id] = []

        provider_records[provider_id].append(record)

    # Directory where provider reports are saved
    report_directory = Path("data_center/provider_reports")
    report_directory.mkdir(parents=True, exist_ok=True)

    generated_files = []

    # Generate a report for each provider
    for provider_id, provider_services in provider_records.items():

        # Sort records by the time they were received
        provider_services.sort(
            key=lambda r: (r.recorded_at, r.record_id)
        )

        # Get provider information through the foreign key
        provider_info = provider_services[0].provider

        # Format report date for filename
        report_date = datetime.date.today().strftime("%m-%d-%Y")

        # Create report file
        report_filename = report_directory / (
    		f"{provider_info.name}_{provider_id}_"
    		f"{start_date:%m-%d-%Y}_to_{end_date:%m-%d-%Y}_"
    		f"generated_{report_date}.txt"
		)

        # Calculate provider totals
        total_consultations = len(provider_services)

        total_fee = sum(service.fee for service in provider_services)

        with report_filename.open("w", encoding="utf-8") as report_file:

            report_file.write("Provider Information:\n")
            report_file.write(f"Name: {provider_info.name}\n")
            report_file.write(f"ID: {provider_info.provider_id}\n")
            report_file.write(f"Address: {provider_info.address}\n")
            report_file.write(f"City: {provider_info.city}\n")
            report_file.write(f"State: {provider_info.state}\n")
            report_file.write(f"Zip: {provider_info.zip_code}\n\n")

            report_file.write("Services Provided:\n")

            for service in provider_services:

                report_file.write(
                    f"Service Date: {service.service_date.strftime('%m-%d-%Y')}\n"
                    f"Recorded At: {service.recorded_at.strftime('%m-%d-%Y %H:%M:%S')}\n"
                    f"Member Name: {service.member.name}\n"
                    f"Member ID: {service.member_id}\n"
                    f"Service Code: {service.service_code_id}\n"
                    f"Fee: ${service.fee:.2f}\n\n"
                )

            # Provider summary
            report_file.write("Weekly Summary:\n")
            report_file.write(f"Total Consultations: {total_consultations}\n")
            report_file.write(f"Total Fees: ${total_fee:.2f}\n")
            
        generated_files.append(report_filename)
    return generated_files



#----------------------------------#
# Generate Accounts Payable Summary #
#----------------------------------#

def generate_accounts_payable(
    start_date: datetime.datetime,
    end_date: datetime.datetime
) -> Path:
    """
    Generate the accounts payable summary for the reporting period.

    Includes each provider's number of consultations and total fees,
    as well as the overall provider count, consultation count,
    and total fees owed.

    Raises:
        FieldValueError: If the date range is invalid.
        DatabaseError: If a database operation fails.
        OSError: If the summary file cannot be written.
    """
    
    records = get_weekly_records(start_date, end_date)
    
    provider_summary = {}
    
    for record in records:
        provider_id = record.provider_id
        
        if provider_id not in provider_summary:
            provider_summary[provider_id] = {
                "name": record.provider.name,
                "consultations": 0,
                "total_fee": 0.0
            }
        
        provider_summary[provider_id]["consultations"] += 1
        provider_summary[provider_id]["total_fee"] += record.fee
        
    total_providers = len(provider_summary)
    
    total_consultations = len(records)
    
    total_fee = sum(record.fee for record in records)
    
    report_directory = Path("data_center/accounts_payable")
    
    report_directory.mkdir(parents=True, exist_ok=True)

    report_date = datetime.date.today().strftime("%m-%d-%Y")
    
    report_filename = report_directory / (
    f"accounts_payable_"
    f"{start_date:%m-%d-%Y}_to_{end_date:%m-%d-%Y}_"
    f"generated_{report_date}.txt"
)

    with report_filename.open("w") as report_file:
        report_file.write("Accounts Payable Summary:\n")
        report_file.write(f"Report Date: {start_date} to {end_date}\n\n")
        
        for provider_id, data in provider_summary.items():
            report_file.write(f"Provider: {data['name']}\n")
            report_file.write(f"Provider ID: {provider_id}\n")
            report_file.write(f"Consultations: {data['consultations']}\n")
            report_file.write(f"Total Fee: ${data['total_fee']:.2f}\n\n")
            
        report_file.write("Overall Summary:\n")
        report_file.write(f"Total Providers: {total_providers}\n")
        report_file.write(f"Total Consultations: {total_consultations}\n")
        report_file.write(f"Total Fee: ${total_fee:.2f}\n")

    return report_filename

#-------------------#
# Generate EFT File #
#-------------------#

def generate_eft_file(
    start_date: datetime.datetime,
    end_date: datetime.datetime
) -> None:
    """
    Generate a file containing electronic funds transfer data.

    Each entry includes the provider's name, provider number,
    and total amount to be transferred.

    No actual bank transfers are performed.

    Raises:
        FieldValueError: If the date range is invalid.
        DatabaseError: If a database operation fails.
        OSError: If the EFT file cannot be written.
    """

    records = get_weekly_records(start_date, end_date)
    provider_summary = {}

    for record in records:
        provider_id = record.provider_id
        
        if provider_id not in provider_summary:
            provider_summary[provider_id] = {
                "name": record.provider.name,
                "total_fee": 0.0
            }

        provider_summary[provider_id]["total_fee"] += record.fee
    eft_directory = Path("data_center/eft_data")
    eft_directory.mkdir(parents=True, exist_ok=True)
    
    report_date = datetime.date.today().strftime("%m-%d-%Y")
    eft_filename = eft_directory / (f"eft_{start_date:%m-%d-%Y}_to_{end_date:%m-%d-%Y}.txt")
    
    with eft_filename.open("w", encoding="utf-8") as eft_file:

        eft_file.write("Electronic Funds Transfer Data:\n\n")

        for provider_id, data in provider_summary.items():
            eft_file.write(f"Provider Name: {data['name']}\n")
            eft_file.write(f"Provider Number: {provider_id}\n")
            eft_file.write(f"Amount to Transfer: ${data['total_fee']:.2f}\n\n")
        
        return eft_filename
    
#------------------------------#
# Run Weekly Accounting Reports #
#------------------------------#

def run_weekly_accounting(
    start_date: datetime.datetime,
    end_date: datetime.datetime
) -> None:
    """
    Run the complete accounting procedure for a reporting period.

    Generates member reports, provider reports, an accounts payable
    summary, and an EFT data file.

    Raises:
        FieldValueError: If the date range is invalid.
        DatabaseError: If a database operation fails.
        OSError: If any output file cannot be written.
    """

    # Generate member reports
    member_files = generate_member_reports(start_date, end_date)

    # Generate provider reports
    provider_files = generate_provider_reports(start_date, end_date)

    # Generate accounts payable summary
    accounts_payable_file = generate_accounts_payable(start_date, end_date)

    # Generate EFT file
    eft_file = generate_eft_file(start_date, end_date)

    print("\n\nWeekly accounting completed successfully!")
    print(f"Member reports generated: {len(member_files)}")
    print(f"Provider reports generated: {len(provider_files)}")
    print(f"Accounts payable summary: {accounts_payable_file}")
    print(f"EFT file generated: {eft_file}")
  