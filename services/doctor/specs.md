# Doctor & Schedule Service

| | |
|---|---|
| **Port** | 5002 |
| **Tech** | Python / Flask + MySQL 8.0 (`clinic_system`) |
| **Owns tables** | `doctors`, `slots` |
| **Calls other services** | None |
| **Called by** | JSP app, Appointment, Billing, Notification |
| **Phase** | 1 (all endpoints) |

Manages doctors and their time slots.

## Database tables

```sql
CREATE TABLE doctors (
  doctor_id INT PRIMARY KEY AUTO_INCREMENT,
  name VARCHAR(100) NOT NULL,
  specialty VARCHAR(50) NOT NULL,
  consultation_fee DECIMAL(10,2) NOT NULL,
  room VARCHAR(20)
);

CREATE TABLE slots (
  slot_id INT PRIMARY KEY AUTO_INCREMENT,
  doctor_id INT NOT NULL,
  slot_date DATE NOT NULL,
  start_time TIME NOT NULL,
  status ENUM('AVAILABLE','BOOKED') NOT NULL DEFAULT 'AVAILABLE',
  FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id),
  UNIQUE (doctor_id, slot_date, start_time)
);
```

### Sample data

```sql
INSERT INTO doctors (name, specialty, consultation_fee, room) VALUES
('Dr. Mona Khaled', 'Cardiology', 600.00, 'A-101'),
('Dr. Hany Fawzy', 'ENT', 350.00, 'A-102'),
('Dr. Salma Adel', 'Dermatology', 400.00, 'B-201'),
('Dr. Omar Nabil', 'Pediatrics', 300.00, 'B-202'),
('Dr. Laila Samir', 'Dentistry', 250.00, 'C-301');

-- 4 slots for every doctor (20 rows)
INSERT INTO slots (doctor_id, slot_date, start_time)
SELECT d.doctor_id, t.slot_date, t.start_time
FROM doctors d
CROSS JOIN (
  SELECT '2026-12-27' AS slot_date, '10:00:00' AS start_time
  UNION ALL SELECT '2026-12-27', '10:30:00'
  UNION ALL SELECT '2026-12-28', '11:00:00'
  UNION ALL SELECT '2026-12-28', '11:30:00'
) t;
```

## JSON shapes

Doctor:
```json
{"doctor_id": 1, "name": "Dr. Mona Khaled", "specialty": "Cardiology", "consultation_fee": 600.00, "room": "A-101"}
```

Slot:
```json
{"slot_id": 1, "doctor_id": 1, "slot_date": "2026-12-27", "start_time": "10:00", "status": "AVAILABLE"}
```

## Endpoints

| Method | Path | Returns | Errors |
|---|---|---|---|
| GET | `/api/doctors?specialty=ENT` | List of doctors. `specialty` is optional. | none |
| GET | `/api/doctors/{doctor_id}` | One doctor | 404 |
| GET | `/api/doctors/{doctor_id}/slots?date=2026-12-27` | Available slots only, sorted by date and time. `date` is optional. | 404 if the doctor does not exist |
| GET | `/api/slots/{slot_id}` | One slot with its status | 404 |
| PUT | `/api/slots/{slot_id}/reserve` | Slot becomes `BOOKED` | 404, 409 `SLOT_NOT_AVAILABLE` |
| PUT | `/api/slots/{slot_id}/release` | Slot becomes `AVAILABLE` | 404, 409 `INVALID_STATUS` |
| GET | `/health` | `{"service": "doctor", "status": "UP"}` _(service name inferred; the PDF only shows `billing`)_ | none |

## Business rule: safe reserve

Two patients may click "Book" on the same slot at the same moment. Reserve in **one statement** and check how many rows changed:

```python
cursor.execute("UPDATE slots SET status='BOOKED' WHERE slot_id=%s AND status='AVAILABLE'", (slot_id,))
if cursor.rowcount == 0:
    # slot does not exist (404) or is already booked (409)
```

Reading the status first and updating it afterwards is a **bug**: both requests can read `AVAILABLE`.

## Implementation notes (mysql-connector-python)

- `DECIMAL` columns come back as Python `Decimal`; convert before `jsonify`, e.g. `float(fee)`.
- `TIME` columns come back as `timedelta`; use `(datetime.min + start_time).strftime('%H:%M')`.
- `DATE` columns come back as `datetime.date`; use `slot_date.isoformat()` for `YYYY-MM-DD`.
- Call `conn.commit()` after every `INSERT` / `UPDATE`.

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
