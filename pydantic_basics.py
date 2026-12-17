"""
PYDANTIC BASICS - learning notes
=================================

What is Pydantic?
    A library that checks (validates) data using Python type hints.
    You describe the shape of your data once as a class, and Pydantic:
      - checks every value against its type and rules
      - converts values when it safely can (for example "20" -> 20)
      - raises a clear error when the data is wrong
    FastAPI uses Pydantic for request bodies and responses.

How to install (Windows, inside the virtual environment):
    pip install pydantic
    pip install "pydantic[email]"   (needed for EmailStr)

How to run this file:
    python pydantic_basics.py

Topics in this file:
    1.  A first model (BaseModel + type hints)
    2.  Type conversion
    3.  Field() rules, required fields and defaults
    4.  EmailStr
    5.  field_validator (your own rule) and computed_field (a calculated value)
    6.  model_dump() and model_dump_json() (model -> dict / JSON)
    7.  Handling errors with ValidationError
    8.  Creating a model from a dict (model_validate)
    9.  Lists, Literal and nested models
    10. model_validator (a rule that checks several fields together)
    11. model_config (settings for the whole model)
    12. model_copy (copy a model and change some fields)
"""

from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    ValidationError,
    computed_field,
    field_validator,
    model_validator,
)


# ---------------------------------------------------------------------------
# 1. A FIRST MODEL
# ---------------------------------------------------------------------------
# A model is a class that inherits from BaseModel.
# Each line `name: type` declares a field and the type it must have.
# Fields with no default value are REQUIRED.
class BasicStudent(BaseModel):
    name: str
    age: int
    marks: int


# ---------------------------------------------------------------------------
# 2. TYPE CONVERSION
# ---------------------------------------------------------------------------
# age is given as the TEXT "20", but the field type is int.
# Pydantic converts "20" -> 20 because it is safe to do so.
# "twenty" cannot be converted, so that would raise a ValidationError.
basic = BasicStudent(name="Karthik", age="20", marks=100)
# print(basic.age, type(basic.age))   # 20 <class 'int'>


# ---------------------------------------------------------------------------
# 3. Field() RULES, REQUIRED FIELDS AND DEFAULTS
# ---------------------------------------------------------------------------
# Field() adds rules to a field.
#
# Number rules:
#   gt = greater than               gt=0   -> 1, 2, 3 ... (0 not allowed)
#   ge = greater than or equal to   ge=0   -> 0, 1, 2 ...
#   lt = less than                  lt=100 -> ... 98, 99 (100 not allowed)
#   le = less than or equal to      le=100 -> ... 99, 100
#
# Text rules:
#   min_length / max_length -> number of characters allowed
#   pattern                 -> a regular expression the text must match
#
# Required vs optional:
#   Field(...)        -> "..." (Ellipsis) means REQUIRED, no default
#   = "Python"        -> optional, uses "Python" when not given
#   str | None = None -> optional, can be a string or None, default None
#
# Info for documentation (shown on FastAPI's /docs page):
#   description, examples
class RuleStudent(BaseModel):
    name: str = Field(..., min_length=3, max_length=50)
    age: int = Field(..., gt=0, lt=100)       # 1 to 99
    marks: int = Field(..., ge=0, le=100)     # 0 to 100
    course: str = "Python"                    # default value
    phone: str | None = Field(None, pattern=r"^\d{10}$")  # optional, 10 digits if given


rule_student = RuleStudent(name="Karthik Y", age=21, marks=77)
# print(rule_student.course)   # Python  (default was used)
# print(rule_student.phone)    # None    (default was used)


# ---------------------------------------------------------------------------
# 4. EmailStr
# ---------------------------------------------------------------------------
# EmailStr checks that the text really looks like an email address
# ("abc@gmail.com" passes, "abc" fails). It needs the email-validator
# package: pip install "pydantic[email]"
class EmailStudent(BaseModel):
    name: str
    email: EmailStr


email_student = EmailStudent(name="Karthik Yerra", email="karthik@gmail.com")
# print(email_student.email)


# ---------------------------------------------------------------------------
# 5. field_validator AND computed_field
# ---------------------------------------------------------------------------
# field_validator("name")
#   -> your own rule for one field, for checks Field() cannot express.
#   -> It must be a @classmethod. `cls` is the class, `value` is the input.
#   -> Raise ValueError to reject the value.
#   -> Whatever you RETURN becomes the stored value, so you can also
#      clean it up (here: "karthik y" is stored as "Karthik Y").
#
# computed_field
#   -> a value Pydantic CALCULATES from other fields. You never pass it in.
#   -> Written as a @property, so you read it like a field: student.grade
#   -> It is included in model_dump() output.
class Student(BaseModel):
    name: str = Field(..., min_length=2, max_length=50)
    id: str = Field(..., examples=["STUD001"])
    age: int = Field(..., gt=0, lt=100)
    course: str = Field(..., max_length=50)
    marks: int = Field(..., ge=0, le=100)
    email: EmailStr

    @field_validator("name")
    @classmethod
    def check_name(cls, value):
        # Remove spaces, then check what is left is only letters.
        if not value.replace(" ", "").isalpha():
            raise ValueError("Name must contain only letters and spaces")
        # .title() makes the first letter of each word a capital.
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


k = Student(id="STUD001", name="karthik y", age=21, course="Python", marks=99, email="karthik@gmail.com")
# print(k.name)    # Karthik Y  (cleaned by the validator)
# print(k.grade)   # A+         (calculated)


# ---------------------------------------------------------------------------
# 6. model_dump() AND model_dump_json()
# ---------------------------------------------------------------------------
# model_dump()       -> turns the model back into a normal Python dict.
# model_dump_json()  -> turns the model into a JSON string (ready to send or save).
#
# Useful options:
#   include={"name", "marks"}  -> only these fields
#   exclude={"email"}          -> every field except these
#   exclude_none=True          -> leave out fields whose value is None
print(k.model_dump())
# print(k.model_dump(include={"name", "grade"}))
# print(k.model_dump_json(indent=2))
# print(rule_student.model_dump(exclude_none=True))   # phone is left out


# ---------------------------------------------------------------------------
# 7. HANDLING ERRORS WITH ValidationError
# ---------------------------------------------------------------------------
# When data breaks a rule, Pydantic raises ValidationError.
# Catch it with try/except so the program does not crash.
# e.errors() gives a list with one entry per problem:
#   loc -> which field, msg -> what is wrong
# (FastAPI catches this for you and answers with a 422 error.)
try:
    Student(id="STUD002", name="R2D2", age=150, course="Python", marks=50, email="not-an-email")
except ValidationError as e:
    for err in e.errors():
        print(err["loc"], "->", err["msg"])
# Output shows three problems at once: name, age and email.


# ---------------------------------------------------------------------------
# 8. CREATING A MODEL FROM A DICT (model_validate)
# ---------------------------------------------------------------------------
# Data often arrives as a dict (from JSON, a file or a database).
# Two ways to turn it into a model:
#   Student(**data)               -> "**" unpacks the dict into keyword arguments
#   Student.model_validate(data)  -> Pydantic's own method, same result
# model_validate_json('{"name": ...}') does the same from a JSON string.
raw = {"id": "STUD003", "name": "Priya", "age": 20, "course": "BBA", "marks": 85, "email": "priya@gmail.com"}
from_dict = Student.model_validate(raw)
# print(from_dict.grade)   # A


# ---------------------------------------------------------------------------
# 9. LISTS, Literal AND NESTED MODELS
# ---------------------------------------------------------------------------
# list[str]               -> a list where every item must be a string
# Literal["A", "B"]       -> only these exact values are allowed
# A field whose type is another model -> a NESTED model.
#   Pydantic checks the inner model too, and accepts a plain dict for it.
class Address(BaseModel):
    city: str
    pincode: str = Field(..., pattern=r"^\d{6}$")   # 6 digits


class FullStudent(BaseModel):
    name: str
    gender: Literal["Male", "Female", "Other"]
    subjects: list[str] = []          # default: empty list
    address: Address                  # nested model


full = FullStudent(
    name="Arjun",
    gender="Male",
    subjects=["Maths", "Physics"],
    address={"city": "Hyderabad", "pincode": "500001"},   # dict becomes an Address
)
# print(full.address.city)   # Hyderabad
# print(full.model_dump())   # nested model becomes a nested dict


# ---------------------------------------------------------------------------
# 10. model_validator (checking several fields together)
# ---------------------------------------------------------------------------
# field_validator sees ONE field. When a rule needs TWO or more fields,
# use model_validator.
#   mode="after" -> runs after every field has passed its own checks,
#                   so `self` is the finished model.
#   It must return self.
class PasswordForm(BaseModel):
    password: str = Field(..., min_length=8)
    confirm_password: str

    @model_validator(mode="after")
    def passwords_match(self):
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self


# PasswordForm(password="secret123", confirm_password="secret999")  # -> ValidationError


# ---------------------------------------------------------------------------
# 11. model_config (settings for the whole model)
# ---------------------------------------------------------------------------
# model_config = ConfigDict(...) changes how the whole model behaves.
# Common settings:
#   str_strip_whitespace=True -> removes spaces at the start and end of text
#   extra="forbid"            -> an unknown field is an error
#                                (the default, "ignore", silently drops it)
#   frozen=True               -> the model cannot be changed after it is made
class StrictStudent(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid", frozen=True)

    name: str
    age: int


strict = StrictStudent(name="  Karthik  ", age=21)
# print(repr(strict.name))                            # 'Karthik' (spaces removed)
# StrictStudent(name="A", age=1, city="Hyd")          # -> error: extra field
# strict.age = 22                                     # -> error: model is frozen


# ---------------------------------------------------------------------------
# 12. model_copy (copy and change)
# ---------------------------------------------------------------------------
# model_copy(update={...}) makes a NEW model with some fields changed.
# The original stays the same. Works on frozen models too.
# Note: the `update` values are NOT validated, so only pass correct values.
older = strict.model_copy(update={"age": 22})
# print(strict.age, older.age)   # 21 22
