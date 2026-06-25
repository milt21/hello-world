#!/usr/bin/env bash
set -euo pipefail

echo "==> CertGuard dev setup"

# Copy env
if [ ! -f .env ]; then
  cp .env.example .env
  echo "    Created .env — fill in your API keys before starting"
fi

# Backend Python env
echo "==> Setting up backend"
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -q -r requirements.txt
cd ..

# Frontend deps
echo "==> Installing frontend dependencies"
cd frontend
npm ci
cd ..

echo ""
echo "Done. Next steps:"
echo "  1. Edit .env with your Auth0, Stripe, and SendGrid keys"
echo "  2. docker compose up -d"
echo "  3. docker compose exec backend alembic upgrade head"
echo "  4. Open http://localhost:3000"
