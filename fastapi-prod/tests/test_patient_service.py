from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError

from app.api.deps import get_current_user
from app.api.v1.endpoints.patients import router as patients_router
from app.core.exceptions import AppException, PatientNotFoundError
from app.db.session import get_db
from app.models.patient import Gender, Patient
from app.models.user import User
from app.schemas.patient import PatientCreate, PatientUpdate
from app.services import patient_service


def _make_test_app(current_user: User, db: AsyncMock) -> FastAPI:
    app = FastAPI()

    @app.exception_handler(AppException)
    async def app_exception_handler(request, exc: AppException):
        from fastapi.responses import JSONResponse

        return JSONResponse(
            status_code=exc.status_code,
            content={"error": exc.error_code, "message": exc.message},
        )

    app.include_router(patients_router, prefix="/api/v1")
    app.dependency_overrides[get_current_user] = lambda: current_user
    app.dependency_overrides[get_db] = lambda: db
    return app


def test_patient_model_validators_reject_invalid_values():
    with pytest.raises(ValueError, match="greater than 10"):
        Patient(user_id=1, city="Pune", age=10, gender=Gender.MALE, height=170.0, weight=65.0)

    with pytest.raises(ValueError, match="Height"):
        Patient(user_id=1, city="Pune", age=25, gender=Gender.MALE, height=0, weight=65.0)

    with pytest.raises(ValueError, match="Weight"):
        Patient(user_id=1, city="Pune", age=25, gender=Gender.MALE, height=170.0, weight=-5)


def test_patient_schema_validation():
    valid = PatientCreate(
        city="  Mumbai  ",
        age=11,
        gender=Gender.FEMALE,
        height=162.5,
        weight=55.0,
    )
    assert valid.city == "Mumbai"
    assert valid.gender == Gender.FEMALE

    with pytest.raises(ValidationError):
        PatientCreate(city="Mumbai", age=10, gender=Gender.FEMALE, height=162.5, weight=55.0)

    with pytest.raises(ValidationError):
        PatientCreate(city="   ", age=20, gender=Gender.FEMALE, height=162.5, weight=55.0)

    with pytest.raises(ValidationError):
        PatientCreate(city="Mumbai", age=20, gender="unknown", height=162.5, weight=55.0)

    with pytest.raises(ValidationError):
        PatientUpdate(height=0)


@pytest.mark.asyncio
async def test_create_patient_assigns_user_and_commits():
    db = AsyncMock()
    db.add = Mock()
    user = User(id=7)
    payload = PatientCreate(
        city="Delhi",
        age=30,
        gender=Gender.OTHER,
        height=175.0,
        weight=70.0,
    )

    patient = await patient_service.create_patient(db, user, payload)

    assert patient.user_id == 7
    assert patient.city == "Delhi"
    assert patient.gender == Gender.OTHER
    db.add.assert_called_once_with(patient)
    db.commit.assert_awaited_once()
    db.refresh.assert_awaited_once_with(patient)


@pytest.mark.asyncio
async def test_list_patients_returns_users_page_in_newest_first_order():
    patients = [SimpleNamespace(id=5), SimpleNamespace(id=4)]
    scalars = Mock()
    scalars.all.return_value = patients
    result = Mock()
    result.scalars.return_value = scalars
    db = AsyncMock()
    db.execute.return_value = result

    returned = await patient_service.list_patients(db, User(id=7), limit=10, offset=2)

    statement = db.execute.await_args.args[0]
    sql = str(statement.compile(compile_kwargs={"literal_binds": True}))
    assert returned == patients
    assert "LIMIT 10 OFFSET 2" in sql
    assert "ORDER BY patients.id DESC" in sql


@pytest.mark.asyncio
async def test_get_patient_not_found_raises():
    db = AsyncMock()
    db.scalar.return_value = None

    with pytest.raises(PatientNotFoundError):
        await patient_service.get_patient(db, User(id=7), patient_id=99)


@pytest.mark.asyncio
async def test_update_patient_applies_partial_fields_and_commits():
    patient = Patient(
        id=3,
        user_id=7,
        city="Pune",
        age=25,
        gender=Gender.MALE,
        height=172.0,
        weight=68.0,
    )
    db = AsyncMock()
    db.scalar.return_value = patient

    updated = await patient_service.update_patient(
        db,
        User(id=7),
        patient_id=3,
        payload=PatientUpdate(city="Bengaluru", weight=71.5),
    )

    assert updated.city == "Bengaluru"
    assert updated.weight == 71.5
    assert updated.age == 25
    db.commit.assert_awaited_once()
    db.refresh.assert_awaited_once_with(patient)


@pytest.mark.asyncio
async def test_delete_patient_deletes_and_commits():
    patient = Patient(
        id=3,
        user_id=7,
        city="Pune",
        age=25,
        gender=Gender.MALE,
        height=172.0,
        weight=68.0,
    )
    db = AsyncMock()
    db.scalar.return_value = patient

    await patient_service.delete_patient(db, User(id=7), patient_id=3)

    db.delete.assert_awaited_once_with(patient)
    db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_patient_endpoints_crud_and_not_found():
    now = datetime.now(UTC)
    patient_obj = SimpleNamespace(
        id=1,
        user_id=7,
        city="Pune",
        age=28,
        gender=Gender.MALE,
        height=175.0,
        weight=72.0,
        created_at=now,
    )
    db = AsyncMock()
    db.add = Mock()

    async def _refresh(obj):
        obj.id = 1
        obj.created_at = now

    db.refresh.side_effect = _refresh
    app = _make_test_app(User(id=7), db)

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver",
    ) as client:
        create_resp = await client.post(
            "/api/v1/patients/",
            json={
                "city": "Pune",
                "age": 28,
                "gender": "male",
                "height": 175.0,
                "weight": 72.0,
            },
        )
        assert create_resp.status_code == 201
        assert create_resp.json()["city"] == "Pune"
        assert create_resp.json()["gender"] == "male"

        bad_resp = await client.post(
            "/api/v1/patients/",
            json={
                "city": "Pune",
                "age": 10,
                "gender": "male",
                "height": 175.0,
                "weight": 72.0,
            },
        )
        assert bad_resp.status_code == 422

        db.scalar.return_value = patient_obj
        get_resp = await client.get("/api/v1/patients/1")
        assert get_resp.status_code == 200
        assert get_resp.json()["id"] == 1

        db.scalar.return_value = None
        missing_resp = await client.get("/api/v1/patients/999")
        assert missing_resp.status_code == 404
        assert missing_resp.json()["error"] == "PATIENT_NOT_FOUND"

        db.scalar.return_value = patient_obj
        del_resp = await client.delete("/api/v1/patients/1")
        assert del_resp.status_code == 204
