import os 
from dotenv import load_dotenv
# Billing Service - configuration (port 5003).
# This service calls no other service, so there are no service URLs here.

load_dotenv()

TEAM_NUMBER = "16"

SERVICE_PORT = 5003

DB_CONFIG = {
    "host": os.getenv("DATABASE_HOST"),
    "user": os.getenv("DATABASE_USER_NAME"),
    "password": os.getenv("DATABASE_USER_PASSWORD"), 
    "database": os.getenv("DATABASE_NAME"),
}
