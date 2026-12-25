from fastapi import APIRouter, Depends, HTTPException

from app.core.database import connection
from app.core.dependencies import current_user_id
from app.repositories.certification import find_certificate, issue_certificate, learner_course_progress
from app.schemas.certification import CertificateResponse

router = APIRouter(prefix="/api/v1", tags=["Certification"])


@router.post("/courses/{course_id}/certificate", response_model=CertificateResponse)
def create_certificate(course_id: str, user_id: str = Depends(current_user_id)) -> CertificateResponse:
    with connection() as conn:
        with conn.cursor() as cursor:
            existing = find_certificate(cursor, user_id, course_id)
            if existing:
                row = existing
            else:
                progress = learner_course_progress(cursor, user_id, course_id)
                if not progress or not progress[0]:
                    raise HTTPException(status_code=409, detail="Certificate not eligible")
                row = issue_certificate(cursor, user_id, course_id)
    return CertificateResponse(certificate_id=str(row[0]), course_id=str(row[1]), certificate_number=row[2], issued_at=row[3].isoformat(), verification_status=row[4])


@router.get("/me/certificates", response_model=list[CertificateResponse])
def list_certificates(user_id: str = Depends(current_user_id)) -> list[CertificateResponse]:
    with connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT certificate_id, course_id, certificate_number, issued_at, verification_status FROM certification.certificates WHERE learner_id = %s ORDER BY issued_at DESC", (user_id,))
            return [CertificateResponse(certificate_id=str(row[0]), course_id=str(row[1]), certificate_number=row[2], issued_at=row[3].isoformat(), verification_status=row[4]) for row in cursor.fetchall()]
