import enum


class UserRole(str, enum.Enum):
    ADMIN = "ADMIN"
    SENIOR_INVESTIGATOR = "SENIOR_INVESTIGATOR"
    ANALYST = "ANALYST"
    AUDITOR = "AUDITOR"


class KYCStatus(str, enum.Enum):
    UNVERIFIED = "UNVERIFIED"
    PENDING = "PENDING"
    VERIFIED = "VERIFIED"
    REJECTED = "REJECTED"


class AccountType(str, enum.Enum):
    CHECKING = "CHECKING"
    SAVINGS = "SAVINGS"
    CREDIT_CARD = "CREDIT_CARD"
    CRYPTO_WALLET = "CRYPTO_WALLET"
    LOAN = "LOAN"


class AccountStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    FROZEN = "FROZEN"
    SUSPENDED = "SUSPENDED"
    CLOSED = "CLOSED"


class RiskLevel(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class TransactionType(str, enum.Enum):
    DEPOSIT = "DEPOSIT"
    WITHDRAWAL = "WITHDRAWAL"
    TRANSFER = "TRANSFER"
    PAYMENT = "PAYMENT"
    REFUND = "REFUND"


class TransactionChannel(str, enum.Enum):
    WEB = "WEB"
    MOBILE_APP = "MOBILE_APP"
    POS_TERMINAL = "POS_TERMINAL"
    ATM = "ATM"
    WIRE_TRANSFER = "WIRE_TRANSFER"
    API = "API"


class TransactionStatus(str, enum.Enum):
    PENDING = "PENDING"
    COMPLETED = "COMPLETED"
    DECLINED = "DECLINED"
    FLAGGED_BLOCKED = "FLAGGED_BLOCKED"


class RuleSeverity(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class AlertStatus(str, enum.Enum):
    NEW = "NEW"
    IN_TRIAGE = "IN_TRIAGE"
    ESCALATED_TO_CASE = "ESCALATED_TO_CASE"
    DISMISSED_FALSE_POSITIVE = "DISMISSED_FALSE_POSITIVE"
    RESOLVED = "RESOLVED"


class CasePriority(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    URGENT = "URGENT"


class CaseStatus(str, enum.Enum):
    NEW = "NEW"
    ASSIGNED = "ASSIGNED"
    UNDER_INVESTIGATION = "UNDER_INVESTIGATION"
    PENDING_REVIEW = "PENDING_REVIEW"
    RESOLVED_CONFIRMED_FRAUD = "RESOLVED_CONFIRMED_FRAUD"
    RESOLVED_FALSE_POSITIVE = "RESOLVED_FALSE_POSITIVE"
    CLOSED = "CLOSED"
