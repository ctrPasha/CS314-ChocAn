"""
This module contains data package classes that are designed to allow the calling method to easily
pass data into the service modules.
"""
from dataclasses import dataclass
import datetime as dt

@dataclass
class PersonData:
    name: str
    street_address: str
    city: str
    state: str
    zip_code: str
    
    
    def __post_init__(self):
        if not self.name.strip() or len(self.name) > 25:
            raise ValueError("Name must contain 1-25 characters.")
        
        if not self.street_address.strip() or len(self.street_address) > 25:
            raise ValueError("Street address must contain 1-25 characters.")
        
        if not self.city.strip() or len(self.city) > 14:
            raise ValueError("City must contain 1-14 characters.")
        
        if len(self.state) != 2 or not self.state.isalpha():
            raise ValueError("State must contain 2 letters")
        
        if len(self.zip_code) != 5 or not self.zip_code.isdigit():
            raise ValueError("Zip code must be 5 digits")

@dataclass(order=True)
class Service:
    name: str
    code: str
    fee: float

@dataclass
class ServiceRecord:
    recorded_at: dt.datetime
    service_date: dt.date
    provider: str
    member: str
    service_code: str
    comments: str | None = None
