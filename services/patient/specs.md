# Patient Service

| | |
|---|---|
| **Port** | 5004 |
| **Tech** | Python / Flask + MySQL (`clinic_system`) |
| **Owns tables** | `patients` |
| **Calls other services** | Billing (plan check), Appointment (patient history) |
| **Called by** | JSP app, Appointment, Billing, Notification |
| **Phase** | 1 (register, login, profile, visits); 3 (`.../appointments`) |

Manages patient accounts, login and visit history.

## Database table

```sql
CREATE TABLE patients (
  patient_id INT PRIMARY KEY AUTO_INCREMENT,
  name VARCHAR(100) NOT NULL,
  email VARCHAR(100) NOT NULL UNIQUE,
  phone VARCHAR(20) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  insurance_plan_code VARCHAR(20) NULL,   -- NULL = no insurance
  completed_visits INT NOT NULL DEFAULT 0,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

Do **not** insert patients with SQL. Create them through `POST /api/patients/register` so passwords are hashed. Create at least 3 test patients: one with no insurance, one on `BASIC`, one on `GOLD`.

## Endpoints

| Method | Path | Body / returns | Errors |
|---|---|---|---|
| POST | `/api/patients/register` | Body: `name`, `email`, `phone`, `password`, `insurance_plan_code` (optional). Returns 201 + the patient. | 400, 409 `EMAIL_EXISTS`, 503 |
| POST | `/api/patients/login` | Body: `email`, `password`. Returns `{"patient_id": 3, "name": "..."}`. | 400, 401 `INVALID_CREDENTIALS` |
| GET | `/api/patients/{patient_id}` | Profile: id, name, email, phone, `insurance_plan_code`, `completed_visits` | 404 |
| GET | `/api/patients/{patient_id}/appointments` | Profile + list of appointments, obtained by calling the Appointment Service | 404, 503 |
| PUT | `/api/patients/{patient_id}/visits` | Adds 1 to `completed_visits`. Called by the Appointment Service only. | 404 |
| GET | `/health` | `{"service": "patient", "status": "UP"}` _(service name inferred; the PDF only shows `billing`)_ | none |

## Validation on register

- `name` not empty
- `email` contains `@`
- `phone` is 11 digits starting with `01`
- `password` at least 6 characters
- If `insurance_plan_code` is given, verify it by calling Billing `GET /api/billing/plans/{plan_code}`. If the plan is not found, return **400**. If Billing is down, return **503**.

## Security rules

- Store passwords with `werkzeug.security.generate_password_hash`; verify with `check_password_hash`.
- **Never** return `password_hash` in any response.

## Service calls

> Note: the PDF only says which services are called; the exact endpoints below are inferred from the other services' specs.

| Calls | Endpoint | Why |
|---|---|---|
| Billing (5003) | `GET /api/billing/plans/{plan_code}` | Validate insurance plan on register |
| Appointment (5001) | `GET /api/appointments?patient_id={id}` | Build the patient's appointment history |

## Common rules (apply to every service)

1. Each service owns its tables: run SQL only on your own tables and get other services' data by calling their APIs (reading another service's table directly loses the marks for that endpoint). Parameterized SQL only (`cursor.execute(sql, params)`). Every error case listed in a spec must return the matching status and error code.
2. Every response is JSON. Money = number rounded to 2 decimals; dates `YYYY-MM-DD`; times `HH:MM`.
3. Error format and statuses:
   ```json
   {"error": {"code": "SLOT_NOT_AVAILABLE", "message": "Slot 12 is already booked"}}
   ```
   | Status | When |
   |---|---|
   | 200 / 201 | OK / created |
   | 400 | `VALIDATION_ERROR` |
   | 401 | `INVALID_CREDENTIALS` |
   | 404 | `NOT_FOUND` |
   | 409 | `SLOT_NOT_AVAILABLE`, `EMAIL_EXISTS`, `INVALID_STATUS` |
   | 503 | `SERVICE_UNAVAILABLE` |
4. `GET /health` on every service.
5. Inter-service calls use `requests` with `timeout=3`; never crash, never return an HTML error page.
6. Service URLs and DB settings live in one `config.py`.
7. Call `conn.commit()` after every `INSERT` / `UPDATE`.
