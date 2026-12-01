import uuid
from typing import List
from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_analyst_or_above, require_senior_or_admin
from app.models.user import User
from app.models.customer import Customer, Account, Device, Merchant
from app.repositories.customer_repo import (
    customer_repo,
    account_repo,
    device_repo,
    merchant_repo,
)
from app.schemas.customer import (
    CustomerCreate,
    CustomerRead,
    AccountCreate,
    AccountRead,
    DeviceCreate,
    DeviceRead,
    MerchantCreate,
    MerchantRead,
)

router = APIRouter(prefix="/entities", tags=["Entities & Provisioning"])


# --- Customers ---
@router.post(
    "/customers",
    response_model=CustomerRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a customer",
)
def create_customer(
    payload: CustomerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> CustomerRead:
    existing = customer_repo.get_by_external_id(db, payload.external_customer_id)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Customer with external ID '{payload.external_customer_id}' already exists",
        )
    customer = Customer(
        id=uuid.uuid4(),
        external_customer_id=payload.external_customer_id,
        first_name=payload.first_name,
        last_name=payload.last_name,
        email=payload.email,
        phone=payload.phone,
        kyc_status=payload.kyc_status,
        baseline_risk_score=payload.baseline_risk_score,
        customer_metadata=payload.customer_metadata or {},
    )
    res = customer_repo.create(db, customer)
    return CustomerRead.model_validate(res)


@router.get(
    "/customers",
    response_model=List[CustomerRead],
    summary="List customers",
)
def list_customers(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> List[CustomerRead]:
    customers = customer_repo.get_all(db, skip=skip, limit=limit)
    return [CustomerRead.model_validate(c) for c in customers]


@router.get(
    "/customers/{customer_id}",
    response_model=CustomerRead,
    summary="Get customer by ID",
)
def get_customer(
    customer_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> CustomerRead:
    customer = customer_repo.get(db, customer_id)
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer with ID '{customer_id}' not found",
        )
    return CustomerRead.model_validate(customer)


# --- Accounts ---
@router.post(
    "/accounts",
    response_model=AccountRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create an account",
)
def create_account(
    payload: AccountCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> AccountRead:
    existing = account_repo.get_by_account_number(db, payload.account_number)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Account with number '{payload.account_number}' already exists",
        )
    account = Account(
        id=uuid.uuid4(),
        customer_id=payload.customer_id,
        account_number=payload.account_number,
        account_type=payload.account_type,
        currency=payload.currency,
        balance=payload.balance,
        status=payload.status,
    )
    res = account_repo.create(db, account)
    return AccountRead.model_validate(res)


@router.get(
    "/accounts",
    response_model=List[AccountRead],
    summary="List accounts",
)
def list_accounts(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> List[AccountRead]:
    accounts = account_repo.get_all(db, skip=skip, limit=limit)
    return [AccountRead.model_validate(a) for a in accounts]


@router.get(
    "/accounts/{account_id}",
    response_model=AccountRead,
    summary="Get account by ID",
)
def get_account(
    account_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> AccountRead:
    account = account_repo.get(db, account_id)
    if not account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Account with ID '{account_id}' not found",
        )
    return AccountRead.model_validate(account)


# --- Devices ---
@router.post(
    "/devices",
    response_model=DeviceRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register a device",
)
def create_device(
    payload: DeviceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> DeviceRead:
    existing = device_repo.get_by_fingerprint(db, payload.device_fingerprint)
    if existing:
        return DeviceRead.model_validate(existing)
    device = Device(
        id=uuid.uuid4(),
        customer_id=payload.customer_id,
        device_fingerprint=payload.device_fingerprint,
        device_type=payload.device_type,
        os=payload.os,
        browser=payload.browser,
        ip_address=payload.ip_address,
        is_trusted=payload.is_trusted,
    )
    res = device_repo.create(db, device)
    return DeviceRead.model_validate(res)


# --- Merchants ---
@router.post(
    "/merchants",
    response_model=MerchantRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a merchant",
)
def create_merchant(
    payload: MerchantCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> MerchantRead:
    merchant = Merchant(
        id=uuid.uuid4(),
        merchant_name=payload.merchant_name,
        merchant_category_code=payload.merchant_category_code,
        country_code=payload.country_code,
        risk_level=payload.risk_level,
    )
    res = merchant_repo.create(db, merchant)
    return MerchantRead.model_validate(res)


@router.get(
    "/merchants",
    response_model=List[MerchantRead],
    summary="List merchants",
)
def list_merchants(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> List[MerchantRead]:
    merchants = merchant_repo.list_all(db, skip=skip, limit=limit)
    return [MerchantRead.model_validate(m) for m in merchants]
