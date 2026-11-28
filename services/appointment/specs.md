# Appointment Service (Orchestrator)

| | |
|---|---|
| **Port** | 5001 |
| **Tech** | Python 3.8+ / Flask + MySQL (`clinic_system`) |
| **Owns tables** | `appointments` |
| **Calls other services** | Doctor & Schedule, Billing, Patient, Notification |
| **Called by** | JSP app, Patient, Notification |
| **Phase** | 2 (book + GET endpoints); 3 (cancel, complete, F1, F2) |

Receives booking requests from the JSP app and coordinates the other services: book, cancel, complete.

## Database table

```sql
CREATE TABLE appointments (
  appointment_id INT PRIMARY KEY AUTO_INCREMENT,
  patient_id INT NOT NULL,
  doctor_id INT NOT NULL,
  slot_id INT NOT NULL,
  reason VARCHAR(255),
  status ENUM('CONFIRMED','CANCELLED','COMPLETED') NOT NULL DEFAULT 'CONFIRMED',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);
```

## Endpoints

| Method | Path | Body / returns | Errors |
|---|---|---|---|
| POST | `/api/appointments/book` | Body: `patient_id`, `doctor_id`, `slot_id`, `reason`. Returns 201 (see below). | 400, 404, 409, 503 |
| GET | `/api/appointments/{appointment_id}` | One appointment | 404 |
| GET | `/api/appointments?patient_id=3` | That patient's appointments, newest first | 400 if `patient_id` is missing |
| PUT | `/api/appointments/{appointment_id}/cancel` | Cancels a CONFIRMED appointment | 404, 409 `INVALID_STATUS` |
| PUT | `/api/appointments/{appointment_id}/complete` | Marks a CONFIRMED appointment COMPLETED | 404, 409 `INVALID_STATUS` |
| GET | `/api/appointments?doctor_id=1&date=2026-12-27` | **(F1)** That doctor's appointments on that date | not specified in the PDF |
| PUT | `/api/appointments/{id}/reschedule` | **(F2)** Body: `new_slot_id`. Same doctor only, CONFIRMED appointments only. | not specified in the PDF |
| GET | `/health` | `{"service": "appointment", "status": "UP"}` _(service name inferred; the PDF only shows `billing`)_ | none |

### Booking response (201)

```json
{
  "appointment_id": 15,
  "status": "CONFIRMED",
  "doctor": {"doctor_id": 1, "name": "Dr. Mona Khaled", "room": "A-101"},
  "slot": {"slot_id": 2, "slot_date": "2026-12-27", "start_time": "10:30"},
  "invoice": {"total": 135.00, "insurance_covered": 432.00, "booking_fee": 27.00},
  "notification": "SENT"
}
```

## Flow 6.1: Book (`POST /api/appointments/book`)

1. Validate the body: all four fields are present and the IDs are positive integers. If not, return **400**.
2. Call Patient `GET /api/patients/{patient_id}`. If not found, return **404**.
3. Call Doctor & Schedule `GET /api/slots/{slot_id}`. If not found, return **404**. If the slot's `doctor_id` is not the requested doctor, return **400**.
4. Call `PUT /api/slots/{slot_id}/reserve`. If the slot is already booked, return **409 `SLOT_NOT_AVAILABLE`**.
5. Insert the appointment with status `CONFIRMED` in your own table.
6. Call Billing `POST /api/billing/invoices`.
   **If this fails, compensate:** release the slot, set the appointment to `CANCELLED`, and return **503**.
7. Call Notification `POST /api/notifications/send` with type `CONFIRMED`.
   **If this fails, the booking still succeeds.** Return `"notification": "FAILED"` instead of `"SENT"`.
8. Return **201** with the booking response.

Note: in step 7 the Notification Service calls the Appointment Service back. This works because the appointment was already saved in step 5.

A booking must never leave a slot `BOOKED` with no appointment, or an appointment with no invoice.

## Flow 6.2: Cancel (`PUT /api/appointments/{id}/cancel`)

1. Load the appointment. If not found, return **404**. If its status is not `CONFIRMED`, return **409 `INVALID_STATUS`**.
2. Set the status to `CANCELLED`.
3. Call Doctor & Schedule `PUT /api/slots/{slot_id}/release` (the slot can now be booked again).
4. Call Billing `PUT /api/billing/invoices/{appointment_id}/cancel`.
5. Call Notification with type `CANCELLED`. If this fails, the cancellation still succeeds.
6. Return **200** with the updated appointment.

## Flow 6.3: Complete (`PUT /api/appointments/{id}/complete`)

1. Load the appointment. If not found, return **404**. If its status is not `CONFIRMED`, return **409 `INVALID_STATUS`**.
2. Set the status to `COMPLETED`.
3. Call Patient `PUT /api/patients/{patient_id}/visits` (this is how a patient reaches the loyalty discount).
4. Call Notification with type `COMPLETED`.
5. Return **200**.

Test `complete` from Postman first. In Phase 3 it is also called from the doctor dashboard (F1).

## Feature F1: Doctor dashboard support

Endpoint: `GET /api/appointments?doctor_id=1&date=2026-12-27`.
The `appointments` table has no date column, so get each appointment's slot from the Doctor & Schedule Service and keep the ones on that date. Used by `doctor.jsp` (pick doctor + date, see patient names, "Mark completed" calls `complete`).

## Feature F2: Reschedule

`PUT /api/appointments/{id}/reschedule` with `new_slot_id`, **same doctor only**, for `CONFIRMED` appointments. Order of steps:

1. Reserve the new slot.
2. Release the old slot.
3. Update the appointment's `slot_id`.
4. Notify with type `RESCHEDULED`.

The invoice does not change (same doctor, same fee). The JSP page `my-appointments.jsp` gets a Reschedule button.

## Service calls

> Note: the PDF only says which services are called; the exact endpoints below are inferred from the other services' specs.

| Calls | Endpoint | Used in |
|---|---|---|
| Patient (5004) | `GET /api/patients/{id}`, `PUT /api/patients/{id}/visits` | book, complete |
| Doctor (5002) | `GET /api/slots/{id}`, `PUT .../reserve`, `PUT .../release` | book, cancel, F1, F2 |
| Billing (5003) | `POST /api/billing/invoices`, `PUT /api/billing/invoices/{id}/cancel` | book, cancel |
| Notification (5005) | `POST /api/notifications/send` | book, cancel, complete, F2 |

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
5. Inter-service calls use `requests` with `timeout=3`; if the other service is down return 503 `SERVICE_UNAVAILABLE`. Never crash, never return an HTML error page.
6. Service URLs and DB settings live in one `config.py`.
7. Call `conn.commit()` after every `INSERT` / `UPDATE`.
