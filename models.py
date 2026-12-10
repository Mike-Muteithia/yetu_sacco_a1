from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Numeric, ForeignKey, Table, func
from sqlalchemy.orm import declarative_base, relationship, object_session

Base = declarative_base()

# Normalized RBAC Mapping
role_permissions = Table(
    'role_permissions',
    Base.metadata,
    Column('role_id', Integer, ForeignKey('roles.id'), primary_key=True),
    Column('permission_id', Integer, ForeignKey('permissions.id'), primary_key=True)
)


class Permission(Base):
    __tablename__ = 'permissions'
    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True, nullable=False)


class Role(Base):
    __tablename__ = 'roles'
    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True, nullable=False)
    permissions = relationship('Permission', secondary=role_permissions, lazy='subquery')


class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, nullable=False)
    password_hash = Column(String(256), nullable=False)
    role_id = Column(Integer, ForeignKey('roles.id'), nullable=False)
    member_id = Column(Integer, ForeignKey('members.id'), nullable=True)

    role = relationship('Role')

    def has_permission(self, perm_name):
        return any(p.name == perm_name for p in self.role.permissions)


class Member(Base):
    __tablename__ = 'members'
    id = Column(Integer, primary_key=True)
    member_no = Column(String(20), unique=True, nullable=False)
    full_name = Column(String(100), nullable=False)
    national_id = Column(String(20), unique=True, nullable=False)
    phone = Column(String(20), nullable=False)
    email = Column(String(100), unique=True, nullable=True)
    date_joined = Column(DateTime, default=datetime.now)
    is_active = Column(Boolean, default=True)

    transactions = relationship('FinancialTransaction', backref='member', cascade="all, delete-orphan")
    loans = relationship('Loan', backref='member', cascade="all, delete-orphan")

    @property
    def total_savings(self):
        session = object_session(self)
        if session is None:
            return 0.0
        deposits = session.query(func.coalesce(func.sum(FinancialTransaction.amount), 0)).filter_by(
            member_id=self.id, transaction_type='Savings'
        ).scalar()
        withdraws = session.query(func.coalesce(func.sum(FinancialTransaction.amount), 0)).filter_by(
            member_id=self.id, transaction_type='Withdrawal'
        ).scalar()
        return round(float(deposits) - float(withdraws), 2)

    @property
    def share_capital(self):
        session = object_session(self)
        if session is None:
            return 0.0
        total = session.query(func.coalesce(func.sum(FinancialTransaction.amount), 0)).filter_by(
            member_id=self.id, transaction_type='Share Capital'
        ).scalar()
        return round(float(total), 2)

    @property
    def active_loans_total(self):
        """Returns total remaining balance across all currently Approved loans."""
        session = object_session(self)
        if session is None:
            return 0.0
        approved_loans = session.query(Loan).filter_by(member_id=self.id, status='Approved').all()
        return round(sum(loan.remaining_balance for loan in approved_loans), 2)


class FinancialTransaction(Base):
    __tablename__ = 'financial_transactions'
    id = Column(Integer, primary_key=True)
    member_id = Column(Integer, ForeignKey('members.id'), nullable=False)
    # Supported types: Savings, Share Capital, Withdrawal, Loan Repayment
    transaction_type = Column(String(50), nullable=False)
    amount = Column(Numeric(12, 2), nullable=False)
    date = Column(DateTime, default=datetime.now)
    reference = Column(String(50), nullable=True)


class Loan(Base):
    __tablename__ = 'loans'
    id = Column(Integer, primary_key=True)
    member_id = Column(Integer, ForeignKey('members.id'), nullable=False)
    principal = Column(Numeric(12, 2), nullable=False)
    interest_rate = Column(Numeric(5, 2), default=12.0)
    duration_months = Column(Integer, nullable=False)
    # Supported statuses: Pending, Approved, Rejected, Paid
    status = Column(String(20), default='Pending')
    application_date = Column(DateTime, default=datetime.now)

    repayments = relationship('LoanRepayment', backref='loan', cascade="all, delete-orphan")

    @property
    def monthly_installment(self):
        if self.duration_months <= 0:
            return 0.0
        r = (float(self.interest_rate) / 100) / 12
        n = self.duration_months
        p = float(self.principal)
        installment = p / n if r == 0 else (p * r * (1 + r) ** n) / ((1 + r) ** n - 1)
        return round(installment, 2)

    @property
    def total_payable(self):
        return round(self.monthly_installment * self.duration_months, 2)

    @property
    def total_repaid(self):
        session = object_session(self)
        if session is None:
            return 0.0
        total = session.query(func.coalesce(func.sum(LoanRepayment.amount), 0)).filter_by(
            loan_id=self.id
        ).scalar()
        return round(float(total), 2)

    @property
    def remaining_balance(self):
        return max(0.0, round(self.total_payable - self.total_repaid, 2))


class LoanRepayment(Base):
    __tablename__ = 'loan_repayments'
    id = Column(Integer, primary_key=True)
    loan_id = Column(Integer, ForeignKey('loans.id'), nullable=False)
    amount = Column(Numeric(12, 2), nullable=False)
    date = Column(DateTime, default=datetime.now)
    reference = Column(String(50), nullable=True)


class AuditLog(Base):
    __tablename__ = 'audit_logs'
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    action = Column(String(255), nullable=False)
    ip_address = Column(String(50), nullable=True)
    timestamp = Column(DateTime, default=datetime.now)

    user = relationship('User', backref='logs')