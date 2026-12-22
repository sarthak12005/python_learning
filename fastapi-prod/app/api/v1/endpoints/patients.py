from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.patient import PatientCreate, PatientResponse, PatientUpdate
from app.services import patient_service

router = APIRouter(prefix="/patients", tags=["Patients"])

DbSession = Annotated[AsyncSession, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post("/", response_model=PatientResponse, status_code=status.HTTP_201_CREATED)
async def create_patient(
    payload: PatientCreate,
    current_user: CurrentUser,
    db: DbSession,
):
    return await patient_service.create_patient(
        db=db,
        current_user=current_user,
        payload=payload,
    )


@router.get("/", response_model=list[PatientResponse], status_code=status.HTTP_200_OK)
async def list_patients(
    current_user: CurrentUser,
    db: DbSession,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    return await patient_service.list_patients(
        db=db,
        current_user=current_user,
        limit=limit,
        offset=offset,
    )


@router.get("/{patient_id}", response_model=PatientResponse, status_code=status.HTTP_200_OK)
async def get_patient(
    patient_id: int,
    current_user: CurrentUser,
    db: DbSession,
):
    return await patient_service.get_patient(
        db=db,
        current_user=current_user,
        patient_id=patient_id,
    )


@router.patch("/{patient_id}", response_model=PatientResponse, status_code=status.HTTP_200_OK)
async def update_patient(
    patient_id: int,
    payload: PatientUpdate,
    current_user: CurrentUser,
    db: DbSession,
):
    return await patient_service.update_patient(
        db=db,
        current_user=current_user,
        patient_id=patient_id,
        payload=payload,
    )


@router.delete("/{patient_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_patient(
    patient_id: int,
    current_user: CurrentUser,
    db: DbSession,
):
    await patient_service.delete_patient(
        db=db,
        current_user=current_user,
        patient_id=patient_id,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
