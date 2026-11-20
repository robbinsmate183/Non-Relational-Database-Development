@app.post("/students")
def add_student():
    data = request.get_json()
    result = students.insert_one(data)
    return jsonify({"message": "Created"}), 201
    if data is None:
        return jsonify(), 400