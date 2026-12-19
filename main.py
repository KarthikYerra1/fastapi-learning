"""
FASTAPI BASICS - learning notes (GET, POST, PUT, DELETE)
=========================================================

What is FastAPI?
    A Python framework for building web APIs. You write normal Python
    functions, and FastAPI turns them into URLs (routes) that a browser,
    mobile app or another program can call.

How to run this file:
    fastapi dev main1.py          (auto-reloads when you save the file)
    or
    uvicorn main1:app --reload    ("main1" = file name, "app" = the FastAPI object)

Free documentation pages, created automatically from this code:
    http://127.0.0.1:8000/docs   -> Swagger UI (you can try every route here)
    http://127.0.0.1:8000/redoc  -> ReDoc (read-only, nicer to read)

HTTP methods and what they are normally used for:
    GET    -> read data
    POST   -> create new data
    PUT    -> update existing data
    PATCH  -> update part of existing data
    DELETE -> remove data

Web page for this API:
    http://127.0.0.1:8000/ui     -> index.html, a page that uses every route below

Topics in this file:
    1.  Creating the app (plus CORS and the /ui page)
    2.  Helper functions (reading / writing a JSON file as a pretend database)
    3.  Simple GET routes
    4.  Path parameters            -> /students/5
    5.  Query parameters           -> /filter?course=BBA
    6.  Validating input by hand, and sorting
    7.  Pagination
    8.  Sorting + pagination together
    9.  async routes
    10. Request body with a Pydantic model (the Student model)
    11. POST   -> create a student
    12. PUT    -> update a student
    13. DELETE -> remove a student
"""

import json
from typing import Literal

from fastapi import FastAPI, HTTPException, Path, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, EmailStr, Field, computed_field, field_validator


# ---------------------------------------------------------------------------
# 1. CREATING THE APP
# ---------------------------------------------------------------------------
# `app` is the main FastAPI object. Every route below is attached to it.
# The name `app` matters: `uvicorn main1:app` looks for exactly this variable.
app = FastAPI()

# CORS (Cross-Origin Resource Sharing).
# A browser blocks a page from calling an API on a DIFFERENT origin
# (origin = scheme + host + port) unless the API says it is allowed.
#   Page at http://127.0.0.1:8000/ui  -> same origin, no CORS needed.
#   Page opened as a file, or from VS Code Live Server (port 5500)
#                                     -> different origin, needs this.
# allow_origins=["*"] allows every origin. Fine for learning;
# a real app should list only its own website addresses.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# GET /ui -> sends the web page (index.html) that uses all the routes below.
# FileResponse sends a file as it is, instead of turning it into JSON.
# include_in_schema=False hides this route from the /docs page, since it is not part of the API.
@app.get("/ui", include_in_schema=False)
def web_page():
    return FileResponse("index.html")


# ---------------------------------------------------------------------------
# 2. HELPER FUNCTIONS (pretend database)
# ---------------------------------------------------------------------------
# A plain function with no decorator is NOT a route. It is just a helper
# that routes can call. Here students.json acts as our "database".
#
# `with open(...) as file:` opens the file and closes it automatically,
# even if an error happens. json.load() turns JSON text into Python
# lists/dicts.
def load_data():
    with open("students.json", "r") as file:
        return json.load(file)


# Writes the list back to the file. indent=4 keeps the file readable.
# "w" mode wipes the file first, then writes the whole list again.
# Used by the POST / PUT / DELETE routes further down.
def save_data(data):
    with open("students.json", "w") as file:
        return json.dump(data, file, indent=4)


# ---------------------------------------------------------------------------
# 3. SIMPLE GET ROUTES
# ---------------------------------------------------------------------------
# @app.get("/") is a "decorator". It tells FastAPI:
#   "when someone sends a GET request to "/", run the function below".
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


# Returns all students. FastAPI converts the Python list to a JSON array.
@app.get("/students")
def get_all_students():
    students_data = load_data()

    return students_data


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
    data = load_data()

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
    course: str | None = Query(None, description="Course name", examples=["B.Tech", "BBA"]),
):
    data = load_data()

    # No filter given -> return everything.
    if course is None:
        return data

    # .lower() on both sides makes the match case-insensitive
    # ("bba" matches "BBA").
    filtered = []
    for student in data:
        if student["course"].lower() == course.lower():
            filtered.append(student)

    # The same loop written as a LIST COMPREHENSION (shorter, same result):
    #   filtered = [s for s in data if s["course"].lower() == course.lower()]
    return filtered


# ---------------------------------------------------------------------------
# 6. VALIDATING INPUT BY HAND, AND SORTING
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

    data = load_data()

    # sorted(list, key=..., reverse=...) returns a NEW sorted list.
    #   key     -> a function that picks the value to compare.
    #              `lambda s: s["marks"]` is a tiny one-line function:
    #              "given a student s, give back s['marks']".
    #   reverse -> False = ascending (small to big), True = descending.
    reverse = order.lower() == "desc"
    return sorted(data, key=lambda s: s[sort_by.lower()], reverse=reverse)


# ---------------------------------------------------------------------------
# 7. PAGINATION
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
    data = load_data()
    start_index, end_index = get_start_and_end_index(page, limit)
    return data[start_index:end_index]


# ---------------------------------------------------------------------------
# 8. SORTING + PAGINATION TOGETHER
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
    data = load_data()

    reverse = order_by == "desc"
    sorted_data = sorted(data, key=lambda s: s[sort_by], reverse=reverse)

    start_index, end_index = get_start_and_end_index(page, limit)
    return sorted_data[start_index:end_index]


# ---------------------------------------------------------------------------
# 9. ASYNC ROUTES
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


# ---------------------------------------------------------------------------
# 10. REQUEST BODY WITH A PYDANTIC MODEL
# ---------------------------------------------------------------------------
# GET routes take small values from the path or the query string.
# To SEND a whole object (for example a new student), the caller puts
# JSON in the REQUEST BODY.
#
# When a function argument is a Pydantic model, FastAPI:
#   - reads the JSON body
#   - checks every field against the rules in the model
#   - answers 422 with a clear message if something is wrong (bad data)
#   - gives our function a ready-made Python object
#
# Field(...) rules used below:
#   ...                    -> the field is REQUIRED
#   min_length / max_length -> limits on the length of a string
#   ge / le                -> greater/less than OR EQUAL to  (ge=18 allows 18)
#   gt / lt                -> strictly greater/less than     (lt=100 would NOT allow 100)
# Every field the JSON file stores must be in the model. A field missing here
# is dropped by model_dump(), so it would be lost from the file on save.
#   description / examples -> text and samples shown on the /docs page
# EmailStr -> must look like a real email address (needs `pip install email-validator`).
class Student(BaseModel):
    id: int = Field(..., le=10000)
    name    : str = Field(..., min_length=3, max_length=60)
    studentId: str = Field(..., min_length=5, max_length=10)
    email: EmailStr
    gender: str = Field(..., description="Enter the gender", examples=['Male', 'Female'])
    course: str = Field(...)
    age: int = Field(..., ge=18, le=60)
    department: str = Field(...)
    year: int = Field(..., ge=1, description="Year of study", examples=[1, 2, 3, 4])
    marks: int = Field(..., ge=0, le=100)
    attendance: int = Field(..., ge=0, le=100)
    status: str = Field(...)
    city: str = Field(...)

    # @field_validator("name") -> our own extra check for the `name` field.
    # It runs after the Field(...) rules above have passed.
    #   - .replace(" ", "") removes spaces, .isalpha() is True only for letters,
    #     so "Arjun Kumar" passes and "Arjun123" fails.
    #   - raising ValueError makes FastAPI answer 422 with this message.
    #   - whatever we return is the value that gets stored.
    #     .title() turns "arjun kumar" into "Arjun Kumar".
    # @classmethod is needed because the check runs before the object exists
    # (it receives the class `cls`, not `self`).
    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        if not value.replace(" ", "").isalpha():
            raise ValueError("Name must contain only letters or Spaces")
        return value.title()

    # @computed_field -> a field the caller does NOT send; we calculate it.
    # @property      -> lets us read it like a normal field: student.grade
    # It is worked out from `marks` every time, and it is included in
    # model_dump() and in the JSON response, so "grade" is saved to the file too.
    @computed_field
    @property
    def grade(self) -> str:
        if self.marks >= 90:
            return "A+"
        elif self.marks >= 80:
            return "A"
        elif self.marks >= 70:
            return "B"
        elif self.marks >= 60:
            return "C"
        else:
            return "F"


# ---------------------------------------------------------------------------
# 11. POST -> CREATE A STUDENT
# ---------------------------------------------------------------------------
# POST /create with a JSON body like:
#   {"id": 12, "name": "ravi teja", "studentId": "STU012", "email": "ravi@example.com",
#    "gender": "Male", "course": "B.Tech", "age": 20, "department": "Computer Science",
#    "marks": 82, "attendance": 90, "status": "Active", "city": "Chennai"}
#
# `student: Student` -> because Student is a Pydantic model, FastAPI reads it
#   from the request body and validates it before this function runs.
# status_code=201 -> 201 = "Created", the normal answer when something new was made.
#   (The default for a successful request is 200 OK.)
@app.post("/create", status_code=201)
def create_student(student: Student):
    data = load_data()

    # any(...) is True if at least one student already has this id.
    # 409 = "Conflict" -> the new data clashes with what is already stored.
    if any(s["id"] == student.id for s in data):
        raise HTTPException(409, "Student ID already exists")

    # model_dump() turns the Pydantic object into a plain Python dict
    # (including the computed "grade"), so it can be saved as JSON.
    data.append(student.model_dump())
    save_data(data)

    # Returning the Pydantic object inside a dict is fine:
    # FastAPI converts it to JSON for the response.
    return {
        "message": "student created successfully",
        "status_code": 201,
        "student_data": student
    }


# ---------------------------------------------------------------------------
# 12. PUT -> UPDATE A STUDENT
# ---------------------------------------------------------------------------
# For an update the caller sends ONLY the fields they want to change, e.g.
#   {"marks": 91, "city": "Pune"}
# So we need a second model where every field is OPTIONAL:
#   `str | None = None` -> the value can be a string or None, default None.
# The rules (min_length, ge, lt ...) still apply when a value IS sent.
# `id` and `studentId` are left out on purpose: they should not be changed.
class StudentUpdate(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=60)
    email: EmailStr | None = None
    gender: str | None = Field(None, description="Enter the gender", examples=['Male', 'Female'])
    course: str | None = Field(None)
    age: int |None = Field(None, ge=18, le=60)
    department: str | None = None
    year: int | None = Field(None, ge=1, description="Year of study", examples=[1, 2, 3, 4])
    marks: int | None = Field(None, ge=0, le=100)
    attendance: int | None = Field(None, ge=0, le=100)
    status: str | None = None
    city: str | None = None


# PUT /update/3 with a JSON body -> changes student 3.
# The route uses a PATH PARAMETER (which student) AND a BODY (the new values).
@app.put("/update/{student_id}")
def update_student(
    student_update: StudentUpdate,
    student_id: int = Path(..., description="Provide Student ID"),

    ):
    data = load_data()

    # next(generator, None) -> gives the FIRST student whose id matches,
    # or None if there is no match. It stops searching once it finds one.
    existing_student = next((s for s in data if s["id"] == student_id), None)

    # 404 = "Not Found" -> there is no student with this id.
    # (Not 401: that means "Unauthorized", i.e. not logged in.)
    if existing_student is None:
        raise HTTPException(404, "Student Id does not exist")

    # exclude_unset=True -> keep only the fields the caller actually sent.
    # Body {"marks": 91} gives {"marks": 91}, not every field set to None.
    # Without it, every field the caller skipped would overwrite the stored value with None.
    updated_student = student_update.model_dump(exclude_unset=True)

    # Copy each sent value onto the stored student dict.
    for key, value in updated_student.items():
        existing_student[key] = value

    # Build a full Student from the merged dict. This:
    #   - runs all Student checks again (e.g. the name validator)
    #   - works out "grade" again from the new marks
    # `**existing_student` unpacks the dict into keyword arguments:
    #   Student(**{"id": 1, "name": "x"})  is the same as  Student(id=1, name="x")
    student = Student(**existing_student)

    # Find where the student sits in the list and replace that entry.
    index = data.index(existing_student)
    data[index] = student.model_dump()

    save_data(data)

    # The response shows only the fields that were changed.
    return {
        "message": "Student updated successfully",
        "student_data": updated_student
    }



# ---------------------------------------------------------------------------
# 13. DELETE -> REMOVE A STUDENT
# ---------------------------------------------------------------------------
# DELETE /delete/3 -> removes student 3. No body is needed, only the id in the path.
@app.delete("/delete/{student_id}")
def delete_student(
    student_id : int = Path(..., description="Enter the student ID")
):
    data = load_data()

    # Same search as in PUT: the first matching student, or None.
    existing_student = next((s for s in data if s["id"] == student_id), None)

    # 404 = "Not Found" -> there is no student with this id.
    if existing_student is None:
        raise HTTPException(
            404, "Student ID not found"
        )

    # Way 1 (also works): find the position and delete it.
    #index = data.index(existing_student)
    #del data[index]
    # save_data(data)

    # Way 2 (used here): filter() keeps every item for which the lambda is True.
    # `lambda s: s != existing_student` is True for every student except the
    # one we want to remove. list(...) turns the result back into a list.
    # Same result as: [s for s in data if s != existing_student]
    updated_data = list(filter(lambda s: s != existing_student, data))

    save_data(updated_data)

    # Send back the removed student so the caller can see what was deleted.
    return{
        "message": "Student removed successfully",
        "student": existing_student
    }
