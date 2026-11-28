# MediBook-T: Clinic Appointment System

IS434 Service-Oriented Architecture, team project. A booking and billing system for a private clinic, built as one Java JSP web app and five Python Flask microservices that talk to each other over REST/JSON.

## Team

| Name | Student ID | Owns |
| --- | --- | --- |
| Abdallah Mohammed | 20230231 | Doctor & Schedule Service |
| Mohamed Akram | 20230322 | Patient Service |
| Loai Hataba | 20230553 | Billing Service |
| Hossam Mohammed | 20230121 | Appointment Service |

## Architecture

| Part | Port | Owns tables |
| --- | --- | --- |
| Web app (JSP + Servlets, Tomcat 10.x) | 8080 | none |
| Appointment Service | 5001 | `appointments` |
| Doctor & Schedule Service | 5002 | `doctors`, `slots` |
| Billing Service | 5003 | `insurance_plans`, `invoices` |
| Patient Service | 5004 | `patients` |
| Notification Service | 5005 | `notification_log` |
| MySQL 8.0, database `clinic_system` | 3306 | all tables (each owned by one service) |

## Repository structure

```
medibook-T/
  README.md
  .gitignore
  .env.example          copy to .env and fill in (never commit .env)
  database/
    schema.sql
    sample_data.sql
  services/
    appointment/   app.py  config.py  requirements.txt
    doctor/        app.py  config.py  requirements.txt
    billing/       ...
    patient/       ...
    notification/  ...
  webapp/               JSP/Servlet project
  postman/
    medibook-T.postman_collection.json
```

## Prerequisites

- Python 3.8 or newer
- MySQL Server 8.0
- Git
- Postman
- JDK 11 or newer and Apache Tomcat 10.x (only to run the web app)

## 1. Get the code

```bash
git clone https://github.com/Loai-Hataba/IS434-SOA.git
cd IS434-SOA
```

## 2. Set up the database

Run both files as the MySQL `root` user, from the repository root:

```bash
mysql -u root -p < database/schema.sql
mysql -u root -p < database/sample_data.sql
```

Check that it worked:

```sql
USE clinic_system;
SHOW TABLES;                          -- 7 tables
SELECT COUNT(*) FROM doctors;         -- 5
SELECT COUNT(*) FROM slots;           -- 20
SELECT COUNT(*) FROM insurance_plans; -- 3
```

`schema.sql` also creates the limited user `clinic_user` (SELECT, INSERT, UPDATE only). The services connect with this user, never with `root`.

To start from a clean database, drop it and run both files again:

```sql
DROP DATABASE IF EXISTS clinic_system;
```

## 3. Configure secrets

```bash
cp .env.example .env
```

Open `.env` and set `DB_PASSWORD` to the password used in the `CREATE USER` statement. The file is ignored by git, so every team member keeps their own copy.

## 4. Create the virtual environment

One shared virtual environment at the repository root is enough. It is not committed to git, so every team member creates their own.

**Windows (Git Bash):**

```bash
python -m venv .venv
source .venv/Scripts/activate
```

**Windows (PowerShell):**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

When it is active, the prompt starts with `(.venv)`. Check with `python --version` (3.8 or newer).

In Git Bash always use forward slashes in paths. Activate the environment again in every new terminal.

## 5. Install the dependencies

With the environment active, install each service's requirements:

```bash
pip install -r services/doctor/requirements.txt
pip install -r services/patient/requirements.txt
pip install -r services/billing/requirements.txt
pip install -r services/appointment/requirements.txt
pip install -r services/notification/requirements.txt
```

The Python libraries used by the project are `flask`, `mysql-connector-python`, `requests` and `werkzeug`.

## 6. Run the services

Each service runs in its own terminal. In every terminal, activate the virtual environment first, then start one service:

```bash
python services/doctor/app.py          # port 5002
python services/patient/app.py         # port 5004
python services/billing/app.py         # port 5003
python services/appointment/app.py     # port 5001
python services/notification/app.py    # port 5005
```

Check that a service is up:

```bash
curl http://localhost:5002/health
# {"service": "doctor", "status": "UP"}
```

Start order for full bookings: Doctor, Billing, Patient, Appointment, Notification. Services that call others return `503 SERVICE_UNAVAILABLE` when a dependency is down.

## 7. Create the test patients

Patients are never inserted with SQL, because their passwords must be hashed. Create them through the API using the Postman collection:

1. In Postman, import `postman/medibook-T.postman_collection.json`.
2. Make sure the Patient (5004) and Billing (5003) services are running.
3. Right-click the **Setup - 3 test patients** folder and choose **Run folder**.

This creates one patient with no insurance, one on BASIC and one on GOLD.

## 8. Run the web app

1. Open the `webapp/` project in your IDE (NetBeans, IntelliJ or Eclipse).
2. Deploy it to Tomcat 10.x and start Tomcat.
3. Open `http://localhost:8080/` and log in with a test patient.

All five services and MySQL must be running first.

## Team rules (from the project brief)

- Each service touches only its own tables; other data comes from the other service's API.
- Every response is JSON; every error uses `{"error": {"code": "...", "message": "..."}}`.
- Calls between services use `requests` with `timeout=3`.
- SQL is always parameterized; passwords are always hashed and never returned.
