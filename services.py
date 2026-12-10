import csv
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from models import Member, FinancialTransaction, Loan, LoanRepayment, AuditLog


# ---------------------------------------------------------
# Validation & Logging Helpers
# ---------------------------------------------------------
def _log_action(session, user_id, action):
    """Records a user action in the audit_logs table."""
    if user_id is not None:
        session.add(AuditLog(user_id=user_id, action=action))


def parse_positive_decimal(raw_value, field_name="Amount"):
    """Parses a numeric string and ensures it is strictly greater than zero."""
    text = str(raw_value).strip().replace(",", "")
    if not text:
        raise ValueError(f"{field_name} is required.")
    try:
        value = Decimal(text)
    except InvalidOperation:
        raise ValueError(f"{field_name} must be a valid number.")
    if value <= 0:
        raise ValueError(f"{field_name} must be greater than zero.")
    return value.quantize(Decimal("0.01"))


def _validate_member_fields(full_name, national_id, phone, email):
    full_name = full_name.strip()
    national_id = national_id.strip()
    phone = phone.strip()
    email = email.strip() or None

    if not full_name:
        raise ValueError("Full Name is required.")
    if not national_id or not national_id.isdigit() or len(national_id) < 6:
        raise ValueError("National ID must be numeric (at least 6 digits).")
    if not phone or not re.match(r"^\+?\d{9,15}$", phone.replace(" ", "")):
        raise ValueError("Phone number must contain 9 to 15 digits (e.g., 0712345678).")
    if email and not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        raise ValueError("Please enter a valid email address.")

    return full_name, national_id, phone, email


# ---------------------------------------------------------
# Member Management Services
# ---------------------------------------------------------
def generate_next_member_no(session):
    """Generates the next sequential member number (e.g., M011)."""
    existing = session.query(Member.member_no).all()
    max_num = 0
    for (mno,) in existing:
        match = re.match(r"^M(\d+)$", mno.strip().upper())
        if match:
            max_num = max(max_num, int(match.group(1)))
    return f"M{max_num + 1:03d}"


def get_members(session, search_term="", include_inactive=False):
    query = session.query(Member)
    if not include_inactive:
        query = query.filter(Member.is_active.is_(True))

    term = search_term.strip()
    if term:
        pattern = f"%{term}%"
        query = query.filter(
            or_(
                Member.member_no.ilike(pattern),
                Member.full_name.ilike(pattern),
                Member.national_id.ilike(pattern),
                Member.phone.ilike(pattern),
                Member.email.ilike(pattern)
            )
        )
    return query.order_by(Member.member_no.asc()).all()


def register_member(session, user_id, member_no, full_name, national_id, phone, email):
    member_no = member_no.strip().upper()
    if not member_no:
        raise ValueError("Member ID / Number is required.")

    full_name, national_id, phone, email = _validate_member_fields(
        full_name, national_id, phone, email
    )

    member = Member(
        member_no=member_no,
        full_name=full_name,
        national_id=national_id,
        phone=phone,
        email=email,
        date_joined=datetime.now(),
        is_active=True
    )
    try:
        session.add(member)
        session.flush()
        _log_action(session, user_id, f"Registered new member {member.member_no} ({member.full_name})")
        session.commit()
        return member
    except IntegrityError:
        session.rollback()
        raise ValueError("Member Number, National ID, or Email already exists in the system.")


def update_member(session, user_id, member_id, full_name, national_id, phone, email):
    member = session.get(Member, member_id)
    if not member or not member.is_active:
        raise ValueError("Selected member not found.")

    full_name, national_id, phone, email = _validate_member_fields(
        full_name, national_id, phone, email
    )

    try:
        member.full_name = full_name
        member.national_id = national_id
        member.phone = phone
        member.email = email
        _log_action(session, user_id, f"Updated member details for {member.member_no}")
        session.commit()
        return member
    except IntegrityError:
        session.rollback()
        raise ValueError("National ID or Email already belongs to another member.")


def remove_member(session, user_id, member_id):
    """Deactivates a member only if they have no active/pending loans and zero savings."""
    member = session.get(Member, member_id)
    if not member or not member.is_active:
        raise ValueError("Selected member not found.")

    if member.active_loans_total > 0:
        raise ValueError(
            f"Cannot remove {member.member_no} ({member.full_name}): "
            f"outstanding loan balance of KES {member.active_loans_total:,.2f} must be cleared first."
        )

    pending_loans = session.query(Loan).filter_by(
        member_id=member.id, status="Pending"
    ).count()
    if pending_loans > 0:
        raise ValueError(
            f"Cannot remove {member.member_no} ({member.full_name}): "
            f"{pending_loans} pending loan application(s) must be approved or rejected first."
        )

    if member.total_savings > 0:
        raise ValueError(
            f"Cannot remove {member.member_no} ({member.full_name}): "
            f"available savings balance of KES {member.total_savings:,.2f} must be withdrawn first."
        )

    member.is_active = False
    _log_action(session, user_id, f"Deactivated/removed member {member.member_no} ({member.full_name})")
    session.commit()
    return member


# ---------------------------------------------------------
# Savings & Financial Transaction Services
# ---------------------------------------------------------
def record_transaction(session, user_id, member_id, tx_type, raw_amount, reference=""):
    valid_types = ("Savings", "Withdrawal", "Share Capital")
    if tx_type not in valid_types:
        raise ValueError("Invalid transaction type.")

    amount = parse_positive_decimal(raw_amount, "Transaction amount")
    member = session.get(Member, member_id)
    if not member or not member.is_active:
        raise ValueError("Selected member not found or inactive.")

    # Enforce withdrawal overdraft protection
    if tx_type == "Withdrawal" and float(amount) > member.total_savings:
        raise ValueError(
            f"Insufficient savings balance. Available: KES {member.total_savings:,.2f}"
        )

    ref_code = reference.strip() or f"TX-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    tx = FinancialTransaction(
        member_id=member.id,
        transaction_type=tx_type,
        amount=amount,
        reference=ref_code
    )
    session.add(tx)
    _log_action(
        session,
        user_id,
        f"Recorded {tx_type} of KES {float(amount):,.2f} for {member.member_no} (Ref: {ref_code})"
    )
    session.commit()
    return tx, member.total_savings


def get_transactions(session, member_id=None, tx_type=None):
    query = session.query(FinancialTransaction)
    if member_id is not None:
        query = query.filter(FinancialTransaction.member_id == member_id)
    if tx_type and tx_type != "All":
        query = query.filter(FinancialTransaction.transaction_type == tx_type)
    return query.order_by(FinancialTransaction.date.desc(), FinancialTransaction.id.desc()).all()


# ---------------------------------------------------------
# Loan Management Services
# ---------------------------------------------------------
def apply_for_loan(session, user_id, member_id, raw_principal, raw_rate, raw_duration):
    member = session.get(Member, member_id)
    if not member or not member.is_active:
        raise ValueError("Selected member not found or inactive.")

    principal = parse_positive_decimal(raw_principal, "Loan principal")

    try:
        interest_rate = Decimal(str(raw_rate).strip())
        if interest_rate < 0 or interest_rate > 100:
            raise ValueError("Interest rate must be between 0% and 100%.")
    except InvalidOperation:
        raise ValueError("Interest rate must be a valid number.")

    try:
        duration = int(str(raw_duration).strip())
        if duration < 1 or duration > 120:
            raise ValueError("Duration must be between 1 and 120 months.")
    except ValueError as exc:
        if "between" in str(exc):
            raise
        raise ValueError("Duration must be a whole number of months.")

    loan = Loan(
        member_id=member.id,
        principal=principal,
        interest_rate=interest_rate.quantize(Decimal("0.01")),
        duration_months=duration,
        status="Pending",
        application_date=datetime.now()
    )
    session.add(loan)
    session.flush()
    _log_action(
        session,
        user_id,
        f"Submitted Loan #{loan.id} application of KES {float(principal):,.2f} for {member.member_no}"
    )
    session.commit()
    return loan


def decide_loan(session, user_id, loan_id, decision):
    if decision not in ("Approved", "Rejected"):
        raise ValueError("Loan decision must be Approved or Rejected.")

    loan = session.get(Loan, loan_id)
    if not loan:
        raise ValueError("Loan record not found.")
    if loan.status != "Pending":
        raise ValueError(f"Loan #{loan.id} has already been processed (Status: {loan.status}).")

    loan.status = decision
    _log_action(
        session,
        user_id,
        f"{decision} Loan #{loan.id} (KES {float(loan.principal):,.2f}) for {loan.member.member_no}"
    )
    session.commit()
    return loan


def record_loan_repayment(session, user_id, loan_id, raw_amount, reference=""):
    loan = session.get(Loan, loan_id)
    if not loan:
        raise ValueError("Loan record not found.")
    if loan.status != "Approved":
        raise ValueError(f"Repayments can only be recorded for Approved loans (Current status: {loan.status}).")

    amount = parse_positive_decimal(raw_amount, "Repayment amount")
    current_balance = loan.remaining_balance

    if float(amount) > current_balance + 0.01:
        raise ValueError(
            f"Repayment exceeds remaining balance of KES {current_balance:,.2f}."
        )

    ref_code = reference.strip() or f"REP-L{loan.id}-{datetime.now().strftime('%Y%m%d%H%M%S')}"

    repayment = LoanRepayment(
        loan_id=loan.id,
        amount=amount,
        date=datetime.now(),
        reference=ref_code
    )
    # Mirror repayment in FinancialTransaction for a unified ledger
    tx = FinancialTransaction(
        member_id=loan.member_id,
        transaction_type="Loan Repayment",
        amount=amount,
        date=datetime.now(),
        reference=ref_code
    )
    session.add(repayment)
    session.add(tx)
    session.flush()

    if loan.remaining_balance <= 0.01:
        loan.status = "Paid"

    _log_action(
        session,
        user_id,
        f"Recorded repayment of KES {float(amount):,.2f} on Loan #{loan.id} "
        f"(Remaining: KES {loan.remaining_balance:,.2f})"
    )
    session.commit()
    return loan


def get_loans(session, status=None, member_id=None):
    query = session.query(Loan)
    if status and status != "All":
        query = query.filter(Loan.status == status)
    if member_id is not None:
        query = query.filter(Loan.member_id == member_id)
    return query.order_by(Loan.application_date.desc(), Loan.id.desc()).all()


# ---------------------------------------------------------
# Reporting & File Export Services
# ---------------------------------------------------------
def get_dashboard_summary(session):
    active_members = session.query(Member).filter(Member.is_active.is_(True)).all()
    total_savings = round(sum(m.total_savings for m in active_members), 2)
    total_share_capital = round(sum(m.share_capital for m in active_members), 2)

    all_loans = session.query(Loan).all()
    issued_loans = [l for l in all_loans if l.status in ("Approved", "Paid")]
    approved_loans = [l for l in all_loans if l.status == "Approved"]
    pending_loans = [l for l in all_loans if l.status == "Pending"]

    total_loans_issued = round(sum(float(l.principal) for l in issued_loans), 2)
    total_outstanding_loans = round(sum(l.remaining_balance for l in approved_loans), 2)
    total_repaid = round(sum(l.total_repaid for l in issued_loans), 2)

    return {
        "total_members": len(active_members),
        "total_savings": total_savings,
        "total_share_capital": total_share_capital,
        "total_loans_issued": total_loans_issued,
        "total_outstanding_loans": total_outstanding_loans,
        "total_repaid": total_repaid,
        "pending_loans_count": len(pending_loans),
        "approved_loans_count": len(approved_loans),
    }


def get_member_statement(session, member_id):
    member = session.get(Member, member_id)
    if not member:
        raise ValueError("Member not found.")

    transactions = get_transactions(session, member_id=member.id)
    loans = get_loans(session, member_id=member.id)

    return {
        "member": member,
        "total_savings": member.total_savings,
        "share_capital": member.share_capital,
        "outstanding_loans": member.active_loans_total,
        "transactions": transactions,
        "loans": loans,
    }


def get_repayments(session):
    return session.query(LoanRepayment).order_by(
        LoanRepayment.date.desc(), LoanRepayment.id.desc()
    ).all()


def get_audit_logs(session, limit=100):
    return session.query(AuditLog).order_by(
        AuditLog.timestamp.desc(), AuditLog.id.desc()
    ).limit(limit).all()


def export_to_csv(filepath, headers, rows):
    with open(filepath, mode="w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(headers)
        writer.writerows(rows)


def export_to_text(filepath, content):
    with open(filepath, mode="w", encoding="utf-8") as file:
        file.write(content)