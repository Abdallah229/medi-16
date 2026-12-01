from flask import Flask, request, jsonify
import mysql.connector
import config
from datetime import datetime
app = Flask(__name__) 

def get_db_connection():
    connection = mysql.connector.connect(**config.DB_CONFIG) # Unpacking the DB configurations
    return connection

def error_response(status, code, message):
    return jsonify({"error": {"code": code, "message": message}}), status

def slot_to_json(slot):
    # Convert the TIME type
    slot["start_time"] = (datetime.min + slot["start_time"]).strftime("%H:%M")
    #  Convert the DATE type to datetime.date -> "YYYY-MM-DD"
    slot["slot_date"] = slot["slot_date"].isoformat()    
    # Note: Enum does not need to be converted as it is returned as a string
    return slot
    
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
        cursor.close()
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
        cursor.close()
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
def get_slots_sorted_by_date(doctor_id):
    date = request.args.get("date")          
    if date:
        try:
            datetime.strptime(date, "%Y-%m-%d")      # validates the format
        except ValueError:
            return error_response(400, "VALIDATION_ERROR", "date must be in YYYY-MM-DD format")

    doctor_select_query = "SELECT doctor_id FROM doctors WHERE doctor_id = %s"
    slots_select_query ="SELECT slot_id, doctor_id, slot_date, start_time, status FROM slots WHERE doctor_id = %s AND status = 'AVAILABLE'"
    params =  [doctor_id]
    if date :
        slots_select_query += " AND slot_date = %s"
        params.append(date)
    slots_select_query += " ORDER BY slot_date ASC, start_time ASC"
    db_conn = None 

    try :
        db_conn = get_db_connection() 
        cursor = db_conn.cursor(dictionary= True) 
        #  Checking if the doctor exist
        cursor.execute(doctor_select_query,[doctor_id])
        if not cursor.fetchone() : 
           cursor.close()
           return error_response(404,"NOT_FOUND", f"Doctor {doctor_id} not found")
        
        
        cursor.execute(slots_select_query, params)
        slots = cursor.fetchall()
        cursor.close()
    except mysql.connector.Error as exc :
        app.logger.error("Database error in get_slots_sorted_by_date: %s" , exc)
        return error_response(503 , "SERVICE_UNAVAILABLE","Could not read the slots from the database")
    finally : 
        if db_conn is not None and db_conn.is_connected():
            db_conn.close()
    
    for slot in slots: 
        slot = slot_to_json(slot)
        
    return jsonify(slots), 200       
        
        

@app.get("/api/slots/<int:slot_id>")
def get_slot(slot_id):
    sql_query = "SELECT slot_id, doctor_id, slot_date, start_time, status FROM slots WHERE slot_id = %s"
    db_conn = None 
    params =[slot_id] 
    try:
        db_conn =get_db_connection()
        cursor = db_conn.cursor(dictionary=True) 
        cursor.execute(sql_query, params)
        slot = cursor.fetchone()
        cursor.close()
    except mysql.connector.Error as exc: 
        app.logger.error("Database error in get_slot: %s" , exc)
        return error_response(503 , "SERVICE_UNAVAILABLE","Could not read the slot from the database")
    finally: 
        if db_conn is not None and db_conn.is_connected():
            db_conn.close()
    
    if slot is None: 
        return error_response(404, "NOT_FOUND", f"Slot {slot_id} not found")
    

    return jsonify(slot_to_json(slot)),200

def change_slot_status(current_status,target_status,slot_id,conflict_code , conflict_message):
    update_query ="UPDATE slots SET status = %s  WHERE slot_id = %s AND status = %s"
    select_query = "SELECT slot_id, doctor_id, slot_date, start_time, status FROM slots WHERE slot_id = %s"
    update_params = [target_status,slot_id,current_status]
    select_params =[slot_id]
    db_conn = None
    try:
        db_conn =get_db_connection()
        cursor = db_conn.cursor(dictionary=True)
        cursor.execute(update_query,update_params)
        db_conn.commit()
        is_updated = cursor.rowcount == 1
        #  Reading the current status of the slot
        cursor.execute(select_query,select_params)
        slot = cursor.fetchone()
        cursor.close()
    except mysql.connector.Error as exc: 
        app.logger.error("Database error in change_slot_status: %s", exc)
        if db_conn is not None and db_conn.is_connected():
            db_conn.rollback()
        return error_response(503, "SERVICE_UNAVAILABLE", "Could not update slot in the database")
    
    finally : 
        if db_conn is not None and db_conn.is_connected():
            db_conn.close()
            
    if slot is None:
        return error_response(404, "NOT_FOUND",f"Slot {slot_id} not found")

    if not is_updated:
        return error_response(409, conflict_code, conflict_message)

    else: 
        return jsonify(slot_to_json(slot)),200

    
@app.put("/api/slots/<int:slot_id>/reserve")
def reserve_slot(slot_id) :
  return change_slot_status(slot_id=slot_id,
                            current_status='AVAILABLE' , 
                            target_status='BOOKED' 
                            ,conflict_code="SLOT_NOT_AVAILABLE", 
                            conflict_message=f"Slot {slot_id} is already booked")
    
        


@app.put("/api/slots/<int:slot_id>/release")
def release_slot(slot_id):
   return change_slot_status(slot_id= slot_id,current_status='BOOKED' , 
                             target_status='AVAILABLE', conflict_code="INVALID_STATUS",
                             conflict_message= f"Slot {slot_id} is not booked")

@app.get("/health") 
def get_health():
    return jsonify({"service" : "doctor" , "status" : "UP"}) ,200




if (__name__ == "__main__") :
    app.run(port = config.SERVICE_PORT)
