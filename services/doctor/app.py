from flask import Flask, request, jsonify
import mysql.connector
import config
app = Flask(__name__) 

def get_db_connection():
    connection = mysql.connector.connect(**config.DB_CONFIG) # Unpacking the DB configurations
    return connection

def error_response(status, code, message):
    return jsonify({"error": {"code": code, "message": message}}), status

@app.errorhandler(404) 
def handle_404(e): 
    return error_response(404, "NOT_FOUND" , "Resource Not found")


@app.errorhandler(405)
def handle_405(e): 
    return error_response(405, "METHOD_NOT_ALLOWED" ,"Method not allowed")

@app.errorhandler(500) 
def handle_500(e):
    return error_response(500, "INTERNAL_ERROR", "Unexpected server error")



@app.get("/api/doctors" ) 
def get_all_doctors():
    specialty = request.args.get("specialty")  # getting the optional specialty attribute
    #  Writing the SQL query
    sql_query = "SELECT doctor_id, name, specialty, consultation_fee, room  FROM doctors"
    db_conn = None
    params =[]
    # Execute the query
    if specialty: 
        sql_query+=" WHERE specialty = %s"
        params.append(specialty)
    
    try:
        #  Establish the db connection
        db_conn = get_db_connection() 
        #  Getting the cursor for parametrized SQL
        cursor = db_conn.cursor(dictionary=True )
        cursor.execute(sql_query,params)
         #  fetching the doctors
        doctors= cursor.fetchall()
    except mysql.connector.Error as exc:
        app.logger.error("Database error in get_all_doctors: %s", exc)
        return error_response(503, "SERVICE_UNAVAILABLE", "Could not read doctors from the database")
    finally:
        if db_conn is not None and db_conn.is_connected():
            db_conn.close()
            
    for doctor in doctors: 
        doctor["consultation_fee"] = float(doctor["consultation_fee"])
    #  returning the doctor list
    return jsonify(doctors),200

@app.get("/api/doctors/<int:doctor_id>")
def get_doctor(doctor_id):
     #  Writing the SQL query
    sql_query = "SELECT doctor_id, name, specialty, consultation_fee, room  FROM doctors WHERE doctor_id = %s"
    db_conn = None   
    params=[doctor_id]     
    try:
    #  Establish the db connection
        db_conn = get_db_connection() 
    #  Getting the cursor for parametrized SQL
        cursor = db_conn.cursor(dictionary=True )
        cursor.execute(sql_query,params)
    #  fetching the doctors
        doctor = cursor.fetchone()
    except mysql.connector.Error as exc:
        app.logger.error("Database error in get_doctor: %s", exc)
        return error_response(503, "SERVICE_UNAVAILABLE", "Could not read the doctor from the database")
    finally:
        if db_conn is not None and db_conn.is_connected():
            db_conn.close()
            
    if doctor is None : 
        return error_response(404 , "NOT_FOUND" , f"Doctor {doctor_id} not found")
      
    doctor["consultation_fee"] = float(doctor["consultation_fee"])
    #  returning the doctor list
    return jsonify(doctor),200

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
    app.run(port = config.SERVICE_PORT)