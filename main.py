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
    sort_by: str = Query(None, description="Enter the sort by column", examples=["marks, age"]), 
    order: str = Query("asc", description="Enter the order column", examples=["asc", "desc"])
    ):
    # IF GIVEN SORT BY INPUT DOESNT BELONGS TO ANY OF SORT FIELDS, WE WILL RAISE AN ERROR
    if sort_by.lower() not in SORT_FIELDS:
        raise HTTPException(404, f"Invalid sort_by '{sort_by}'. Choose from sort fields '${SORT_FIELDS}'")

     # IF GIVEN ORDER BY INPUT DOESNT BELONGS TO ANY OF ORDER FIELDS, WE WILL RAISE AN ERROR
    if order.lower() not in ORDER_FIELDS:
            raise HTTPException(404, f"Invalid sort_by '{order}'. Choose from order fields '{ORDER_FIELDS}'")

    data = get_data()

    # Sort the list according to the choosen field
    reverse = (order.lower() == "desc") # order == "desc" --> reverse = True otherwise False

    sorted_student = sorted(data, key = lambda s: s[sort_by], reverse=reverse)

    return sorted_student

def get_start_and_end_index(page, limit):
        start_index = (page - 1) * limit
    
        end_index = start_index + limit

        return [start_index, end_index]

@app.get("/page")
def paginated_students(
    page: int = Query(None, description="Enter the page number", examples=[2,3]), 
    limit: int = Query(None, description="Enter the limit number", examples = [5, 10, 20])
    ):
    data = get_data()
    [start_index, end_index] = get_start_and_end_index(page, limit)
    return data[start_index:end_index]

@app.get("/paginated")
def filtered_students(
    sort_by:str,
    order_by:str,
    page:int = Query(1, ge=1, max_length=100, description="give page number"),
    limit:int = Query(10, ge=10)
):
    data = get_data()
    [start_index, end_index] = get_start_and_end_index(page, limit)
    paginated_data = data[start_index:end_index]

    reverse = (order_by == "desc")

    return sorted(paginated_data, key = lambda s: s[sort_by], reverse = reverse)












