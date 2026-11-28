from flask import Flask, request, jsonify
import config
app = Flask(__name__) 

def get_db_connection():
    return "Connected to db"


@app.get("/api/doctors" ) 
def get_doctors():
    specialty = request.args.get("specialty")
    return []

@app.get("/api/doctors/<int:doctor_id>")
def get_doctor(doctor_id):
  return {}


@app.get("/api/doctors/<int:doctor_id>/slots")
def get_slots_sorted_by_date(doctor_id,):
    date = request.args.get("date")
    return []

@app.get("/api/slots/<int:slot_id>")
def get_doctor_slot(slot_id):
    return {}


@app.put("/api/slots/<int:slot_id>/reserve")
def reserve_slot(slot_id) :
    return {}


@app.put("/api/slots/<int:slot_id>/release")
def release_slot(slot_id):
    return {}


@app.get("/health") 
def get_health():
    return jsonify({"service" : "doctors" , "status" : "UP"}) ,200




if (__name__ == "__main__") :
    app.run(config.SERVICE_PORT)