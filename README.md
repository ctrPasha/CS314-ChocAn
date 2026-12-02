# CS314-ChocAn
This is a group project for the CS314 course at PSU(Portland State University) Fall 2026

## General Overview

ChocAn (Chocolate Anonymous) is a fictional healthcare service management system that allows providers to record consultations, operators to manage members and providers, and managers to generate reports and accounting summaries.

The project is implemented as a command-line application using Python and SQLite.

## Technologies Used

- **Python** – Primary programming language
- **SQLite** – Database management
- **Peewee ORM** – Database interaction
- **pytest** – Unit and integration testing
- **Git/GitHub** – Version control and collaboration

## Project Structure



- `controllers/` – Database operations and validation.
- `database/` – Database models and configuration.
- `services/` – Business logic.
- `Terminals/` – Command-line user interfaces.
- `tests/` – Unit and integration tests.
- `data_center/` – Generated reports and accounting files


## Architecture

ChocAn follows a layered architecture, separating database operations, business logic, and user interaction.

```text
SQLite Database
      ↕
Peewee ORM
      ↕
Controllers
      ↕
Services
      ↕
Terminals (CLI)
```

### Layer Responsibilities

1. **SQLite Database:** Stores members, providers, services, and consultation records.
2. **Peewee ORM:** Maps Python models to SQLite tables and handles database queries.
3. **Controllers:** Perform CRUD operations, validate data, and interact with database models.
4. **Services:** Implements business logic by coordinating controller operations.
5. **Terminals:** Provides command-line interfaces for providers, operators, and managers.

Each layer communicates with the layer beneath it, helping keep the code modular and maintainable. 
## Contributors

Developed by: 
- **Pasha**
- **Vepa**
- **Cody**
- **Spencer** 
- **during the Fall 2026 term.
