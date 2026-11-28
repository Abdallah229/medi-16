# Billing Service

| | |
|---|---|
| **Port** | 5003 |
| **Tech** | Python / Flask + MySQL (`clinic_system`) |
| **Owns tables** | `insurance_plans`, `invoices` |
| **Calls other services** | Doctor & Schedule (fee), Patient (plan and completed visits) |
| **Called by** | JSP app, Appointment, Patient, Notification |
| **Phase** | 1 (`GET /plans`); 2 (quote + invoices) |

Calculates what the patient pays and keeps invoices.

## Team parameters (T = your team number)

| Parameter | Value | Example for T = 7 |
|---|---|---|
| Booking fee (EGP, never covered by insurance) | 20 + T | 27.00 |
| Loyalty threshold (completed visits) | 3 + (T mod 3) | 4 |
| Loyalty discount | 10% | 10% |

Keep T in one constant in `config.py`. Using another team's values gives zero for the affected parts.

## Database tables

```sql
CREATE TABLE insurance_plans (
  plan_code VARCHAR(20) PRIMARY KEY,
  plan_name VARCHAR(100) NOT NULL,
  coverage_percent DECIMAL(5,2) NOT NULL,  -- e.g. 80.00 = 80%
  max_coverage DECIMAL(10,2) NOT NULL      -- EGP cap per visit
);

CREATE TABLE invoices (
  invoice_id INT PRIMARY KEY AUTO_INCREMENT,
  appointment_id INT NOT NULL UNIQUE,
  patient_id INT NOT NULL,
  consultation_fee DECIMAL(10,2) NOT NULL,
  loyalty_discount DECIMAL(10,2) NOT NULL,
  insurance_covered DECIMAL(10,2) NOT NULL,
  booking_fee DECIMAL(10,2) NOT NULL,
  total DECIMAL(10,2) NOT NULL,
  status ENUM('ISSUED','CANCELLED') NOT NULL DEFAULT 'ISSUED',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Sample data

```sql
INSERT INTO insurance_plans (plan_code, plan_name, coverage_percent, max_coverage) VALUES
('BASIC', 'Basic Health', 50.00, 200.00),
('GOLD', 'Gold Care', 80.00, 500.00),
('STAFF', 'University Staff', 100.00, 300.00);
```

## Endpoints

| Method | Path | Body / returns | Errors |
|---|---|---|---|
| GET | `/api/billing/plans/{plan_code}` | One insurance plan | 404 |
| POST | `/api/billing/quote` | Body: `patient_id`, `doctor_id`. Returns the price breakdown. **Saves nothing.** | 400, 404, 503 |
| POST | `/api/billing/invoices` | Body: `appointment_id`, `patient_id`, `doctor_id`. Same calculation, saved as an invoice. Returns 201. | 400, 404, 409 if this appointment already has an invoice, 503 |
| GET | `/api/billing/invoices/{appointment_id}` | The invoice | 404 |
| PUT | `/api/billing/invoices/{appointment_id}/cancel` | Invoice status becomes `CANCELLED` | 404, 409 |
| GET | `/health` | `{"service": "billing", "status": "UP"}` | none |

## Price calculation

Billing calls the Doctor Service (fee) and the Patient Service (plan and completed visits), then reads the plan from its own table:

1. `fee` = the doctor's `consultation_fee`
2. `loyalty_discount` = 10% of fee if `completed_visits >= your loyalty threshold`, otherwise 0
3. `after_discount` = fee - loyalty_discount
4. `insurance_covered` = `after_discount * coverage_percent / 100`, but not more than `max_coverage`. It is 0 if the patient has no plan.
5. `booking_fee` = 20 + T (never covered by insurance)
6. `total` = after_discount - insurance_covered + booking_fee

Use Python's `Decimal` and round to 2 decimals.

### Quote response example (T = 7, threshold 4)

Dr. Mona Khaled (600.00), patient on GOLD with 5 completed visits:

```json
{
  "patient_id": 3, "doctor_id": 1,
  "consultation_fee": 600.00,
  "loyalty_discount": 60.00,
  "insurance_plan": "GOLD",
  "insurance_covered": 432.00,
  "booking_fee": 27.00,
  "total": 135.00
}
```

Check: 600 - 60 = 540. 80% of 540 is 432, which is under the 500 cap. 540 - 432 + 27 = **135.00**.

A BASIC patient with 0 visits seeing Dr. Hany Fawzy (350.00) pays 350 - 175 + 27 = **202.00** (50% of 350 is 175, under the 200 cap).

## Service calls

> Note: the PDF only says which services are called; the exact endpoints below are inferred from the other services' specs.

| Calls | Endpoint | Why |
|---|---|---|
| Doctor (5002) | `GET /api/doctors/{doctor_id}` | Consultation fee |
| Patient (5004) | `GET /api/patients/{patient_id}` | Insurance plan code and completed visits |

If either service is down or times out, return **503 `SERVICE_UNAVAILABLE`**.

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
7. `DECIMAL` columns return Python `Decimal`; convert (e.g. `float()`) before `jsonify`. Call `conn.commit()` after every `INSERT` / `UPDATE`.
