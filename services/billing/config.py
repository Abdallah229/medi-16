# Billing Service - configuration (port 5003).
# This service calls no other service, so there are no service URLs here.

TEAM_NUMBER = "T"

SERVICE_PORT = 5003

DB_CONFIG = {
    "host": "localhost",
    "user": "clinic_user",
    "password": "choose_a_password",  # must match the CREATE USER statement
    "database": "clinic_system",
}