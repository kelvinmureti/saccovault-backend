# SaccoVault Backend
Secure E-Sacco Banking System — Django REST Framework + PostgreSQL

## Security Features
- bcrypt password hashing (cost factor 12)
- JWT authentication with token blacklisting on logout
- Role-Based Access Control (CEO, Deputy CEO, Manager, Employee)
- 5 departments (HR, Loans, Insurance, Marketing, IT)
- Brute-force protection — locked after 5 failed attempts
- SQL injection prevention via Django ORM
- XSS prevention via input sanitisation
- Immutable audit trail on every privileged action

## Setup
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python3 manage.py migrate
python3 manage.py createsuperuser
python3 manage.py runserver
```
