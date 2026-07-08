# CertGuard

**Automated SSL/TLS Certificate Lifecycle Management for SMBs**

> Never let a certificate expire again. CertGuard discovers, monitors, and alerts you before outages happen.

---

## What It Does

CertGuard solves one painful problem: certificates expire and nobody notices until the website goes down, the VPN breaks, or the API starts returning errors. Enterprise tools like DigiCert CertCentral cost $20K+/year and require dedicated PKI teams. CertGuard is built for the 99% of businesses that just need it to work.

- Scan domains and internal infrastructure for SSL/TLS certificates
- Monitor expiration dates with configurable alert thresholds (90/60/30/14/7 days)
- Integrate with Azure Key Vault, AWS ACM, and internal PKI
- Generate compliance and audit reports
- Automate renewals via Let's Encrypt (coming soon)

---

## Pricing

| Plan         | Price/mo | Certificates | Users | Target MRR |
|--------------|----------|--------------|-------|------------|
| Starter      | $49      | 25           | 2     | —          |
| Professional | $99      | 100          | 5     | 51 → $5K   |
| Business     | $199     | 500          | 15    | 25 → $5K   |
| Enterprise   | $499     | Unlimited    | Unlimited | 10 → $5K |

---

## Tech Stack

| Layer       | Technology                        |
|-------------|-----------------------------------|
| Backend     | Python 3.12, FastAPI              |
| Frontend    | Next.js 14, React 18, TypeScript  |
| Database    | PostgreSQL 16                     |
| Auth        | Auth0 (JWT)                       |
| Payments    | Stripe                            |
| Email       | SendGrid                          |
| Monitoring  | Prometheus + Grafana              |
| CI/CD       | GitHub Actions                    |
| Hosting     | Docker, DigitalOcean / Hetzner    |

---

## Quick Start

```bash
# Clone and configure
git clone https://github.com/milt21/hello-world certguard
cd certguard
cp .env.example .env
# Fill in your API keys in .env

# Start everything
docker compose up -d

# Run database migrations
docker compose exec backend alembic upgrade head

# Seed initial data (optional)
docker compose exec backend python scripts/seed.py
```

The app runs at:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- Grafana: http://localhost:3001

---

## Development Setup

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

---

## Project Structure

```
certguard/
├── backend/              # FastAPI application
│   ├── app/
│   │   ├── api/v1/       # REST endpoints
│   │   ├── models/       # SQLAlchemy ORM models
│   │   ├── schemas/      # Pydantic schemas
│   │   ├── services/     # Business logic
│   │   └── core/         # Config, security
│   └── alembic/          # Database migrations
├── frontend/             # Next.js application
│   └── src/
│       ├── app/          # App Router pages
│       ├── components/   # React components
│       └── lib/          # API client, utilities
├── monitoring/           # Prometheus + Grafana config
├── .github/workflows/    # CI/CD pipelines
└── docker-compose.yml    # Local dev environment
```

---

## Roadmap

### MVP (Month 1)
- [x] Project scaffold
- [ ] Certificate scanner (domain + port)
- [ ] Expiration dashboard
- [ ] Email alerts
- [ ] Stripe billing
- [ ] Auth0 integration
- [ ] Basic reports

### v1.1 (Month 2-3)
- [ ] Azure Key Vault integration
- [ ] AWS ACM integration
- [ ] Slack / Teams notifications
- [ ] Certificate inventory CSV export
- [ ] API access for customers

### v1.2 (Month 4-6)
- [ ] Let's Encrypt auto-renewal
- [ ] Internal PKI / ACME support
- [ ] White-label option
- [ ] Compliance report templates (PCI, SOC2, ISO27001)
- [ ] SSO (SAML/OIDC) for Enterprise

---

## License

Proprietary — All rights reserved.
