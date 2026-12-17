"""
FASTAPI BASICS - learning notes
================================

What is FastAPI?
    A Python framework for building web APIs. You write normal Python
    functions, and FastAPI turns them into URLs (routes) that a browser,
    mobile app or another program can call.

How to install (Windows, inside the virtual environment):
    pip install "fastapi[standard]"

How to run this file:
    fastapi dev main.py          (auto-reloads when you save the file)
    or
    uvicorn main:app --reload    ("main" = file name, "app" = the FastAPI object)

Free documentation pages, created automatically from this code:
    http://127.0.0.1:8000/docs   -> Swagger UI (you can try every route here)
    http://127.0.0.1:8000/redoc  -> ReDoc (read-only, nicer to read)

Topics in this file:
    1.  Creating the app and a simple GET route
    2.  Returning data (dict, list, set)
    3.  Helper functions (reading a JSON file as a pretend database)
    4.  Path parameters            -> /students/5
    5.  Query parameters           -> /filter?course=BBA
    6.  Validating input and raising errors (HTTPException)
    7.  Sorting
    8.  Pagination
    9.  Sorting + pagination together
    10. Request body with a Pydantic model (POST)
    11. response_model and status codes
    12. Update (PUT) and delete (DELETE)
    13. async routes
"""

import json
from typing import Literal

from fastapi import FastAPI, HTTPException, Path, Query, status
from pydantic import BaseModel, EmailStr, Field


# ---------------------------------------------------------------------------
# 1. CREATING THE APP
# ---------------------------------------------------------------------------
# `app` is the main FastAPI object. Every route below is attached to it.
# The name `app` matters: `uvicorn main:app` looks for exactly this variable.
# title / version show up at the top of the /docs page.
app = FastAPI(title="Student API", version="1.0")


# ---------------------------------------------------------------------------
# 2. SIMPLE GET ROUTES
# ---------------------------------------------------------------------------
# @app.get("/") is a "decorator". It tells FastAPI:
#   "when someone sends a GET request to "/", run the function below".
# HTTP methods and what they are normally used for:
#   GET    -> read data
#   POST   -> create new data
#   PUT    -> update (replace) existing data
#   PATCH  -> update part of existing data
#   DELETE -> remove data
# Whatever the function returns is converted to JSON automatically.
@app.get("/")
def greet():
    return {"message": "Hello World"}


# Returning a dict gives {"key": "value"} JSON.
# Note: {"Hello From FastAPI"} (no colon) is a Python SET, not a dict.
# FastAPI turns a set into a JSON list: ["Hello From FastAPI"].
# A dict with a key is the usual choice, so the caller knows what the value means.
@app.get("/hello")
def hello():
    return {"message": "Hello From FastAPI"}


# ---------------------------------------------------------------------------
# 3. HELPER FUNCTIONS (pretend database)
# ---------------------------------------------------------------------------
# A plain function with no decorator is NOT a route. It is just a helper
# that routes can call. Here students.json acts as our "database".
#
# `with open(...) as file:` opens the file and closes it automatically,
# even if an error happens. json.load() turns JSON text into Python
# lists/dicts.
def get_data():
    with open("students.json", "r") as file:
        return json.load(file)


# Writes the list back to the file. indent=2 keeps the file readable.
# Used by the POST / PUT / DELETE routes further down.
def save_data(data):
    with open("students.json", "w") as file:
        json.dump(data, file, indent=2)


# Returns all students. FastAPI converts the Python list to a JSON array.
@app.get("/students")
def students_data():
    return get_data()


# ---------------------------------------------------------------------------
# 4. PATH PARAMETERS
# ---------------------------------------------------------------------------
# {id} in the URL is a PATH PARAMETER: a value that is part of the path.
#   /students/3  -> id = 3
#
# `id: int` -> FastAPI converts the text "3" to the number 3 for us.
#   If someone calls /students/abc, FastAPI answers 422 (validation error)
#   on its own, before our function even runs.
#
# Path(...) adds extra info and rules:
#   ...         -> "Ellipsis", means the value is REQUIRED
#   description -> text shown on the /docs page
#   examples    -> sample values shown on the /docs page
#   ge=1        -> must be greater than or equal to 1
@app.get("/students/{id}")
def get_student_by_id(
    id: int = Path(..., ge=1, description="Student ID (a number)", examples=[1, 2]),
):
    data = get_data()

    for student in data:
        if student["id"] == id:
            return student

    # HTTPException stops the function and sends an error to the caller.
    # 404 = "Not Found". The detail text appears in the JSON response:
    #   {"detail": "Student Not Found"}
    raise HTTPException(status_code=404, detail="Student Not Found")


# ---------------------------------------------------------------------------
# 5. QUERY PARAMETERS
# ---------------------------------------------------------------------------
# A QUERY PARAMETER comes after "?" in the URL:
#   /filter?course=BBA            -> course = "BBA"
#   /filter?course=BBA&page=2     -> several are joined with "&"
#
# Any function argument that is NOT in the path is treated as a query parameter.
#
# `str | None = Query(None)` means:
#   - the value is a string OR None
#   - default is None, so the parameter is OPTIONAL
@app.get("/filter")
def filter_student(
    course: str | None = Query(None, description="Class name", examples=["B.Tech", "BBA"]),
):
    data = get_data()

    # No filter given -> return everything.
    if course is None:
        return data

    # .lower() on both sides makes the match case-insensitive
    # ("bba" matches "BBA").
    filtered = []
    for student in data:
        if student["class"].lower() == course.lower():
            filtered.append(student)

    # The same loop written as a LIST COMPREHENSION (shorter, same result):
    #   filtered = [s for s in data if s["class"].lower() == course.lower()]
    return filtered


# ---------------------------------------------------------------------------
# 6 + 7. VALIDATING INPUT BY HAND, AND SORTING
# ---------------------------------------------------------------------------
# Constants (ALL_CAPS by convention) list the values we accept.
SORT_FIELDS = ["marks", "age", "name"]
ORDER_FIELDS = ["asc", "desc"]


# /sort?sort_by=marks&order=desc
@app.get("/sort")
def sort_students(
    sort_by: str = Query(..., description="Field to sort by", examples=["marks", "age"]),
    order: str = Query("asc", description="Sort direction", examples=["asc", "desc"]),
):
    # Check the input ourselves and reject bad values.
    # 400 = "Bad Request" -> the caller sent something wrong.
    # (404 means "the thing you asked for does not exist", which is not the case here.)
    if sort_by.lower() not in SORT_FIELDS:
        raise HTTPException(400, f"Invalid sort_by '{sort_by}'. Choose from {SORT_FIELDS}")

    if order.lower() not in ORDER_FIELDS:
        raise HTTPException(400, f"Invalid order '{order}'. Choose from {ORDER_FIELDS}")

    data = get_data()

    # sorted(list, key=..., reverse=...) returns a NEW sorted list.
    #   key     -> a function that picks the value to compare.
    #              `lambda s: s["marks"]` is a tiny one-line function:
    #              "given a student s, give back s['marks']".
    #   reverse -> False = ascending (small to big), True = descending.
    reverse = order.lower() == "desc"
    return sorted(data, key=lambda s: s[sort_by.lower()], reverse=reverse)


# ---------------------------------------------------------------------------
# 8. PAGINATION
# ---------------------------------------------------------------------------
# Pagination = sending the data in small pieces (pages) instead of all at once.
#   page  -> which page you want (starts at 1)
#   limit -> how many items per page
#
# Example with limit = 5:
#   page 1 -> items at index 0..4   (start 0,  end 5)
#   page 2 -> items at index 5..9   (start 5,  end 10)
#   page 3 -> items at index 10..14 (start 10, end 15)
#
# Formula: start = (page - 1) * limit, end = start + limit
# A list slice data[start:end] includes start but NOT end.
def get_start_and_end_index(page, limit):
    start_index = (page - 1) * limit
    end_index = start_index + limit
    return start_index, end_index  # returns a tuple; unpack it with a, b = ...


# /page?page=2&limit=5
# ge=1 -> FastAPI rejects page=0 or negative numbers with a 422 error.
# le=100 -> "less than or equal to 100", stops someone asking for a huge page.
@app.get("/page")
def paginated_students(
    page: int = Query(1, ge=1, description="Page number", examples=[1, 2]),
    limit: int = Query(5, ge=1, le=100, description="Items per page", examples=[5, 10, 20]),
):
    data = get_data()
    start_index, end_index = get_start_and_end_index(page, limit)
    return data[start_index:end_index]


# ---------------------------------------------------------------------------
# 9. SORTING + PAGINATION TOGETHER
# ---------------------------------------------------------------------------
# Order matters: SORT FIRST, THEN cut out the page.
# If you cut the page first, you only sort those few items, so
# "page 1 sorted by marks desc" would not hold the top scorers.
#
# Literal["asc", "desc"] -> FastAPI only accepts these exact values.
# Anything else gets a 422 error automatically, no manual `if` needed.
# The /docs page also shows a dropdown with the allowed values.
@app.get("/paginated")
def filtered_students(
    sort_by: Literal["marks", "age", "name"] = Query("name", description="Field to sort by"),
    order_by: Literal["asc", "desc"] = Query("asc", description="Sort direction"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(10, ge=1, le=100, description="Items per page"),
):
    data = get_data()

    reverse = order_by == "desc"
    sorted_data = sorted(data, key=lambda s: s[sort_by], reverse=reverse)

    start_index, end_index = get_start_and_end_index(page, limit)
    return sorted_data[start_index:end_index]


# ---------------------------------------------------------------------------
# 10. REQUEST BODY WITH A PYDANTIC MODEL (POST)
# ---------------------------------------------------------------------------
# Path and query parameters are fine for small values. To SEND a whole
# object (for example a new student), the caller puts JSON in the
# REQUEST BODY.
#
# We describe the expected JSON with a Pydantic model (see pydantic_basics.py).
# FastAPI then:
#   - reads the JSON body
#   - checks every field against the rules
#   - answers 422 with a clear message if something is wrong
#   - gives our function a ready-made Python object
class StudentCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=50)
    email: EmailStr
    age: int = Field(..., gt=0, lt=100)
    course: str = Field(..., examples=["B.Tech"])
    marks: int = Field(..., ge=0, le=100)


# The model used for the RESPONSE. It has an `id` because the server
# creates the id, the caller does not send it.
class StudentOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    age: int
    course: str
    marks: int


# Helper: turn one stored row into the response shape.
# The JSON file calls the field "class"; our model calls it "course"
# ("class" is a reserved word in Python, so it cannot be a field name).
def to_student_out(row) -> StudentOut:
    return StudentOut(
        id=row["id"],
        name=row["name"],
        email=row["email"],
        age=row["age"],
        course=row["class"],
        marks=row["marks"],
    )


# ---------------------------------------------------------------------------
# 11. response_model AND STATUS CODES (used in the routes below)
# ---------------------------------------------------------------------------
# response_model=StudentOut
#   -> FastAPI checks what we return matches StudentOut,
#      drops any extra fields, and shows the shape on /docs.
# status_code=201
#   -> 201 = "Created". The normal answer when something new was made.
#      `status.HTTP_201_CREATED` is the same number with a readable name.
#
# Common status codes:
#   200 OK          -> success (the default)
#   201 Created     -> new item created
#   204 No Content  -> success, nothing to send back (often for DELETE)
#   400 Bad Request -> the caller sent invalid input
#   404 Not Found   -> the item does not exist
#   422 Unprocessable Entity -> FastAPI's own validation error
#   500 Internal Server Error -> a bug in our code
@app.post("/students", response_model=StudentOut, status_code=status.HTTP_201_CREATED)
def create_student(student: StudentCreate):
    data = get_data()

    # New id = biggest existing id + 1 (or 1 when the list is empty).
    new_id = max((s["id"] for s in data), default=0) + 1

    new_row = {
        "id": new_id,
        "name": student.name,
        "email": student.email,
        "age": student.age,
        "class": student.course,
        "marks": student.marks,
    }
    data.append(new_row)
    save_data(data)

    return to_student_out(new_row)


# ---------------------------------------------------------------------------
# 12. UPDATE (PUT) AND DELETE (DELETE)
# ---------------------------------------------------------------------------
# PUT /students/3 with a JSON body -> replaces student 3's fields.
# The route uses a path parameter (which student) AND a body (the new values).
@app.put("/students/{id}", response_model=StudentOut)
def update_student(student: StudentCreate, id: int = Path(..., ge=1)):
    data = get_data()

    for row in data:
        if row["id"] == id:
            row["name"] = student.name
            row["email"] = student.email
            row["age"] = student.age
            row["class"] = student.course
            row["marks"] = student.marks
            save_data(data)
            return to_student_out(row)

    raise HTTPException(status_code=404, detail="Student Not Found")


# DELETE /students/3 -> removes student 3.
# 204 means "done, nothing to send back", so the function returns None.
@app.delete("/students/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_student(id: int = Path(..., ge=1)):
    data = get_data()

    # Keep every student except the one with this id.
    remaining = [s for s in data if s["id"] != id]

    # Same length -> nobody was removed -> the id did not exist.
    if len(remaining) == len(data):
        raise HTTPException(status_code=404, detail="Student Not Found")

    save_data(remaining)
    return None


# ---------------------------------------------------------------------------
# 13. ASYNC ROUTES
# ---------------------------------------------------------------------------
# FastAPI accepts both `def` and `async def` routes.
#   def        -> fine for normal code (FastAPI runs it in a thread pool).
#   async def  -> use when the function `await`s something slow, such as an
#                 async database call or an HTTP request to another service.
#                 While it waits, the server can handle other requests.
# Rule of thumb: if you never write `await` inside, plain `def` is fine.
@app.get("/health")
async def health_check():
    return {"status": "ok"}
