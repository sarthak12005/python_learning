from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import PatientNotFoundError
from app.models.patient import Patient
from app.models.user import User
from app.schemas.patient import PatientCreate, PatientUpdate


async def create_patient(
    db: AsyncSession,
    current_user: User,
    payload: PatientCreate,
) -> Patient:
    """Create a new patient record owned by the authenticated user."""
    patient = Patient(
        user_id=current_user.id,
        city=payload.city,
        age=payload.age,
        gender=payload.gender,
        height=payload.height,
        weight=payload.weight,
    )
    db.add(patient)
    await db.commit()
    await db.refresh(patient)
    return patient


async def list_patients(
    db: AsyncSession,
    current_user: User,
    limit: int = 50,
    offset: int = 0,
) -> list[Patient]:
    """Return one bounded, newest-first page of the user's patients."""
    stmt = (
        select(Patient)
        .where(Patient.user_id == current_user.id)
        .order_by(Patient.id.desc())
        .limit(limit)
        .offset(offset)
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_patient(
    db: AsyncSession,
    current_user: User,
    patient_id: int,
) -> Patient:
    """Return a single patient owned by the authenticated user."""
    stmt = select(Patient).where(
        Patient.id == patient_id,
        Patient.user_id == current_user.id,
    )
    patient = await db.scalar(stmt)
    if patient is None:
        raise PatientNotFoundError()
    return patient


async def update_patient(
    db: AsyncSession,
    current_user: User,
    patient_id: int,
    payload: PatientUpdate,
) -> Patient:
    """Partially update a patient owned by the authenticated user."""
    patient = await get_patient(db=db, current_user=current_user, patient_id=patient_id)

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(patient, field, value)

    await db.commit()
    await db.refresh(patient)
    return patient


async def delete_patient(
    db: AsyncSession,
    current_user: User,
    patient_id: int,
) -> None:
    """Delete a patient owned by the authenticated user."""
    patient = await get_patient(db=db, current_user=current_user, patient_id=patient_id)
    await db.delete(patient)
    await db.commit()
