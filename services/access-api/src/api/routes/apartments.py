from fastapi import APIRouter, status, Response, Depends
from ..models import ApartmentCreate, ApartmentResponse, ApartmentUpdate, User
from ..exceptions import APIException
from ..utils import apartment_return_format
from ..dependencies import get_current_user
import src.db as db
import src.activity_log_settings as activity_log_settings

router = APIRouter(prefix="/apartments", tags=["apartments"])


@router.get("", status_code=status.HTTP_200_OK, response_model=list[ApartmentResponse])
def list_apartments(current_user: User = Depends(get_current_user)):
    if current_user.role == "admin":
        return [
            apartment_return_format(apartment) for apartment in db.get_all_apartments()
        ]
    else:
        # For non-admin users, return only their apartment
        return [apartment_return_format(current_user.apartment)]


@router.post("", status_code=status.HTTP_201_CREATED, response_model=ApartmentResponse)
def create_apartment(
    apartment: ApartmentCreate, current_user: User = Depends(get_current_user)
):
    if current_user.role != "admin":
        raise APIException(status_code=403, detail="Admin access required")
    new_apartment = db.add_apartment(apartment.number, apartment.description)
    return apartment_return_format(new_apartment)


@router.put(
    "/{apartment_id}", status_code=status.HTTP_200_OK, response_model=ApartmentResponse
)
def update_apartment(
    apartment_id: int,
    updated_apartment: ApartmentUpdate,
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise APIException(status_code=403, detail="Admin access required")
    changes = updated_apartment.dict(exclude_unset=True)
    full_log = changes.pop("full_activity_log", None)
    apartment = db.update_apartment(apartment_id, changes)
    if apartment and full_log is not None:
        apartment = activity_log_settings.set_apartment_full_log(
            apartment_id, full_log, updated_by_user_id=current_user.id
        )
    if apartment:
        return apartment_return_format(apartment)
    raise APIException(status_code=404, detail="Apartment not found")


@router.delete("/{apartment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_apartment(apartment_id: int, current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise APIException(status_code=403, detail="Admin access required")

    if db.remove_apartment(apartment_id):
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    else:
        raise APIException(
            status_code=400,
            detail="Cannot delete apartment - please remove all users from this apartment first",
        )
