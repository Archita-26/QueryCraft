import re
from pydantic import BaseModel, field_validator
from email_validator import validate_email, EmailNotValidError

# Temporary/disposable email websites jinhe block karna hai
DISPOSABLE_DOMAINS = {
    "mailinator.com", "tempmail.com", "temp-mail.org", "10minutemail.com",
    "guerrillamail.com", "yopmail.com", "trashmail.com", "sharklasers.com",
    "throwawaymail.com", "dispostable.com", "getnada.com", "maildrop.cc",
}

# Fake dikhne wale domains
FAKE_DOMAINS = {"example.com", "test.com", "abc.com", "xyz.com", "domain.com", "email.com"}

# Lazy fake naam (jaise test@gmail.com)
FAKE_NAMES = {"test", "testing", "abc", "abcd", "abc123", "fake", "asdf", "qwerty", "demo", "xyz"}


class UserCreate(BaseModel):
    name: str
    email: str
    password: str

    # Name khali nahi hona chahiye
    @field_validator("name")
    @classmethod
    def check_name(cls, value):
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Name kam se kam 2 letters ka hona chahiye")
        return value

    # Email check: format + domain asli hai ya nahi + fake/temporary block
    @field_validator("email")
    @classmethod
    def check_email(cls, value):
        try:
            # check_deliverability=True -> domain ka mail server check karta hai (internet chahiye)
            result = validate_email(value.strip(), check_deliverability=True)
        except EmailNotValidError:
            raise ValueError("Please enter a valid email address")

        email = result.normalized.lower()  # hamesha lowercase mein save hoga
        local_part, domain = email.split("@")

        if domain in DISPOSABLE_DOMAINS:
            raise ValueError("Temporary email allowed nahi hai")
        if domain in FAKE_DOMAINS or local_part in FAKE_NAMES:
            raise ValueError("Please use your real email address")
        return email

    # Password strong hona chahiye
    @field_validator("password")
    @classmethod
    def check_password(cls, value):
        if len(value) < 8:
            raise ValueError("Password kam se kam 8 characters ka hona chahiye")
        if not re.search(r"[A-Z]", value):
            raise ValueError("Password mein ek capital letter hona chahiye")
        if not re.search(r"[a-z]", value):
            raise ValueError("Password mein ek small letter hona chahiye")
        if not re.search(r"[0-9]", value):
            raise ValueError("Password mein ek number hona chahiye")
        if not re.search(r"[^A-Za-z0-9]", value):
            raise ValueError("Password mein ek special character hona chahiye (jaise @, #, !)")
        return value


class QuestionResponse(BaseModel):
    id: int
    title: str
    description: str
    difficulty: str
    topic: str

    class Config:
        from_attributes = True


class QuestionCreate(BaseModel):
    title: str
    description: str
    difficulty: str
    topic: str
    expected_query: str


class SubmissionCreate(BaseModel):
    user_id: int
    question_id: int
    submitted_query: str