from fastapi import FastAPI, HTTPException, Path, Query
import json

app = FastAPI()

"""
Simple homepage Get Route "/"
"""
@app.get("/")
def greet():
    return {"message": "Hello World"}

"""
Simple Hello Page Get Route "/hello"
"""
@app.get("/hello")
def hello():
    return {"Hello From FastAPI"}

"""
Helper function to get data from db 
(pretend db)
"""
def get_data():
    with open("students.json", "r") as file:
        return json.load(file)

"""
Path with /students returns students data
"""
@app.get("/students")
def students_data():
    return get_data()


"""
Path Parameter with /students/(studentId) returns specific Student data
"""
@app.get("/students/{id}")
def get_student_by_id(id:str = Path(..., description="Student ID should be provided", examples=['1', '2'])):
    data = get_data()
    student_data = ""
    for student in data:
       if student["id"] == int(id):
            student_data = student
            break
    if student_data == "":
        raise HTTPException(404, "Student Not Found")
    else:
        return student_data


"""
Route that filters or add query parameters to the data.
"""
@app.get("/filter")
def filter_student(course: str = Query(None, description="Enter class name", examples=["B.tech, BBA"])):
    data = get_data()

    if course is None:
        return data
    
    filtered = []
    for student in data:
        if student["class"].lower() == course.lower():
            filtered.append(student)

    return filtered

SORT_FIELDS = ["marks", "age", "name"]
ORDER_FIELDS = ['asc', 'desc']

@app.get("/sort")
def sort_students(
    sort_by: str, 
    order: str
    ):
    # IF GIVEN SORT BY INPUT DOESNT BELONGS TO ANY OF SORT FIELDS, WE WILL RAISE AN ERROR
    if sort_by not in SORT_FIELDS:
        raise HTTPException(404, f"Invalid sort_by '{sort_by}'. Choose from sort fields '${SORT_FIELDS}'")

     # IF GIVEN ORDER BY INPUT DOESNT BELONGS TO ANY OF ORDER FIELDS, WE WILL RAISE AN ERROR
    if order not in ORDER_FIELDS:
            raise HTTPException(404, f"Invalid sort_by '{order}'. Choose from order fields '{ORDER_FIELDS}'")

    data = get_data()

    # Sort the list according to the choosen field
    reverse = (order == "desc") # order == "desc" --> reverse = True otherwise False

    sorted_student = sorted(data, key = lambda s: s[sort_by], reverse=reverse)

    return sorted_student
















