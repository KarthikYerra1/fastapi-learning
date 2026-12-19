from fastapi import FastAPI, HTTPException, Path
from pydantic import BaseModel, EmailStr, Field, field_validator, computed_field
import json

app = FastAPI()

def load_data():
    with open("students.json", "r") as file:
        return json.load(file)
 # Helper function to save the new data
def save_data(data):
    with open("students.json", "w") as file:
        return json.dump(data, file, indent=4)

"""
Request Body
POST -> Data comes in the body (a JSON object sent with the request)

When a function argument is a pydantic model, FastAPI reads it from the body and validates automatically
Bad Data => 422 error
"""

class Student(BaseModel):
    id: int = Field(..., le=10000)
    name    : str = Field(..., min_length=3, max_length=60)
    studentId: str = Field(..., min_length=5, max_length=10)
    email: EmailStr
    gender: str = Field(..., description="Enter the gender", examples=['Male', 'Female'])
    course: str = Field(...)
    age: int = Field(..., ge=18, le=60)
    department: str = Field(...)
    marks: int = Field(..., ge=0, lt=100)
    attendance: int = Field(..., ge=0, lt=100)
    status: str = Field(...)
    city: str = Field(...)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        if not value.replace(" ", "").isalpha():
            raise ValueError("Name must contain only letters or Spaces")
        return value.title()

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

@app.get("/students")
def get_all_students():
    students_data = load_data()

    return students_data


@app.post("/create", status_code=201)
def create_student(student: Student):
    data = load_data()

    if any(s["id"] == student.id for s in data):
        raise HTTPException(409, "Student ID already exists")
    data.append(student.model_dump())
    save_data(data)

    return {
        "message": "student created successfully",
        "status_code": 201,
        "student_data": student
    }


class StudentUpdate(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=60)
    email: EmailStr | None = None
    gender: str | None = Field(None, description="Enter the gender", examples=['Male', 'Female'])
    course: str | None = Field(None)
    age: int |None = Field(None, ge=18, le=60)
    department: str | None = None
    marks: int | None = Field(None, ge=0, lt=100)
    attendance: int | None = Field(None, ge=0, lt=100)
    status: str | None = None
    city: str | None = None


@app.put("/update/{student_id}")
def update_student(
    student_update: StudentUpdate,
    student_id: int = Path(..., description="Provide Student ID"),
    
    ):
    data = load_data()

    existing_student = next((s for s in data if s["id"] == student_id), None)

    if existing_student is None:
        raise HTTPException(401, "Student Id does not exist")

    updated_student = student_update.model_dump(exclude_unset=True)

    for key, value in updated_student.items():
        existing_student[key] = value

    student = Student(**existing_student)

    index = data.index(existing_student)
    data[index] = student.model_dump()

    save_data(data)

    return {
        "message": "Student updated successfully",
        "student_data": updated_student
    }
    
    

@app.delete("/delete/{student_id}")
def delete_student(
    student_id : int = Path(..., description="Enter the student ID")
):
    data = load_data()

    existing_student = next((s for s in data if s["id"] == student_id), None)

    if existing_student is None:
        raise HTTPException(
            404, "Student ID not found"
        )

    #index = data.index(existing_student)
    #del data[index]     
    # save_data(data)                   --> This also worlds
    updated_data = list(filter(lambda s: s != existing_student, data))

    save_data(updated_data)

    return{
        "message": "Student removed successfully",
        "student": existing_student
    }






