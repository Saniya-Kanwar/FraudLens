"""
Repositories for Customer, Account, Device, and Merchant entities.
"""
import uuid
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.customer import Customer, Account, Device, Merchant
from app.models.enums import AccountStatus
from app.repositories.base import BaseRepository


class CustomerRepository(BaseRepository[Customer]):
    def __init__(self):
        super().__init__(Customer)

    def get_by_external_id(self, db: Session, external_id: str) -> Optional[Customer]:
        stmt = select(Customer).where(Customer.external_customer_id == external_id)
        return db.scalars(stmt).first()


class AccountRepository(BaseRepository[Account]):
    def __init__(self):
        super().__init__(Account)

    def get_by_account_number(self, db: Session, account_number: str) -> Optional[Account]:
        stmt = select(Account).where(Account.account_number == account_number)
        return db.scalars(stmt).first()

    def get_active_by_id(self, db: Session, account_id: str) -> Optional[Account]:
        stmt = select(Account).where(
            Account.id == account_id,
            Account.status == AccountStatus.ACTIVE,
        )
        return db.scalars(stmt).first()


class DeviceRepository(BaseRepository[Device]):
    def __init__(self):
        super().__init__(Device)

    def get_by_fingerprint(self, db: Session, fingerprint: str) -> Optional[Device]:
        stmt = select(Device).where(Device.device_fingerprint == fingerprint)
        return db.scalars(stmt).first()


class MerchantRepository(BaseRepository[Merchant]):
    def __init__(self):
        super().__init__(Merchant)

    def list_all(self, db: Session, skip: int = 0, limit: int = 100) -> List[Merchant]:
        stmt = select(Merchant).offset(skip).limit(limit)
        return list(db.scalars(stmt).all())


customer_repo = CustomerRepository()
account_repo = AccountRepository()
device_repo = DeviceRepository()
merchant_repo = MerchantRepository()
