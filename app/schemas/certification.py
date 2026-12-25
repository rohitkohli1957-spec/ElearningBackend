from pydantic import BaseModel


class CertificateResponse(BaseModel):
    certificate_id: str
    course_id: str
    certificate_number: str
    issued_at: str
    verification_status: str
