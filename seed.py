from decimal import Decimal
import bcrypt
from faker import Faker
from database import get_session, engine
from models import Base, User, Role, Permission, Member, FinancialTransaction, Loan, LoanRepayment


def seed_database():
    print("Resetting database...")
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)

    session = get_session()

    # 1. Recreate Permissions
    perms = {
        'PROFILE_READ': Permission(name='PROFILE_READ'),
        'MEMBER_MANAGE': Permission(name='MEMBER_MANAGE'),
        'MEMBER_DELETE': Permission(name='MEMBER_DELETE'),
        'TX_CREATE': Permission(name='TX_CREATE'),
        'LOAN_APPLY': Permission(name='LOAN_APPLY'),
        'LOAN_APPROVE': Permission(name='LOAN_APPROVE'),
        'REPORTS_VIEW': Permission(name='REPORTS_VIEW'),
        'SYSTEM_CONFIG': Permission(name='SYSTEM_CONFIG'),
    }
    session.add_all(perms.values())

    # 2. Recreate Roles
    roles = {
        'Teller': Role(
            name='Teller',
            permissions=[
                perms['PROFILE_READ'],
                perms['MEMBER_MANAGE'],
                perms['TX_CREATE'],
                perms['LOAN_APPLY'],
                perms['REPORTS_VIEW'],
            ]
        ),
        'SystemAdmin': Role(
            name='SystemAdmin',
            permissions=list(perms.values())
        )
    }
    session.add_all(roles.values())
    session.commit()

    # 3. Seed Staff Users with bcrypt
    salt = bcrypt.gensalt()
    hashed_pw = bcrypt.hashpw(b'pass123', salt).decode('utf-8')

    session.add(User(username='teller_01', password_hash=hashed_pw, role_id=roles['Teller'].id))
    session.add(User(username='admin_01', password_hash=hashed_pw, role_id=roles['SystemAdmin'].id))

    # 4. Generate Dummy Members
    fake = Faker()
    Faker.seed(42)
    print("Generating dummy members...")
    members = []
    for i in range(1, 11):
        m = Member(
            member_no=f'M{i:03d}',
            full_name=fake.name(),
            national_id=str(fake.unique.random_number(digits=8, fix_len=True)),
            phone=fake.numerify(text='07########'),
            email=fake.unique.email()
        )
        session.add(m)
        members.append(m)

    session.flush()

    # 5. Seed Initial Savings, Share Capital & Loans for Demonstration
    print("Seeding sample savings and loan records...")
    for idx, m in enumerate(members[:5], start=1):
        session.add(FinancialTransaction(
            member_id=m.id,
            transaction_type='Savings',
            amount=Decimal(idx * 15000),
            reference=f'INIT-SAV-{m.member_no}'
        ))
        session.add(FinancialTransaction(
            member_id=m.id,
            transaction_type='Share Capital',
            amount=Decimal('5000.00'),
            reference=f'INIT-SHR-{m.member_no}'
        ))

    # Seed one Approved loan with a partial repayment, and one Pending loan
    approved_loan = Loan(
        member_id=members[0].id,
        principal=Decimal('50000.00'),
        interest_rate=Decimal('12.00'),
        duration_months=12,
        status='Approved'
    )
    pending_loan = Loan(
        member_id=members[1].id,
        principal=Decimal('30000.00'),
        interest_rate=Decimal('12.00'),
        duration_months=6,
        status='Pending'
    )
    session.add_all([approved_loan, pending_loan])
    session.flush()

    session.add(LoanRepayment(
        loan_id=approved_loan.id,
        amount=Decimal('10000.00'),
        reference='INIT-REP-001'
    ))
    session.add(FinancialTransaction(
        member_id=members[0].id,
        transaction_type='Loan Repayment',
        amount=Decimal('10000.00'),
        reference='INIT-REP-001'
    ))

    session.commit()
    print("Database seeded!")
    print("Admin login  -> username: admin_01  | password: pass123")
    print("Teller login -> username: teller_01 | password: pass123")


if __name__ == '__main__':
    seed_database()