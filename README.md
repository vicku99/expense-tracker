# Expense Tracker

A simple income/expense tracker built with Flask, Pydantic, and CSV storage. The backend also serves the frontend.

## Features

- Add, list, and delete transactions
- Summary of income, expenses, balance, and spending by category
- Input validation with clear JSON errors
- No database needed (data saved in `transactions.csv`)

## Setup

```bash
git clone https://github.com/<your-username>/<your-repo>.git
cd <your-repo>/backend
pip install -r requirements.txt
python app.py
```

Open http://localhost:5000

## Project Structure

```
backend/   app.py, schemas.py, requirements.txt
frontend/  index.html
```

## API

| Method | Endpoint                      | Description              |
|--------|-------------------------------|--------------------------|
| GET    | `/api/transactions`           | List transactions        |
| POST   | `/api/transactions`           | Add a transaction        |
| DELETE | `/api/transactions/<id>`      | Delete a transaction     |
| GET    | `/api/summary`                | Totals and category data |

Example POST body:

```json
{ "type": "Expense", "category": "Food", "amount": 12.5, "description": "Lunch" }
```

`type` must be `Income` or `Expense`; `amount` must be greater than 0.

## Note

`debug=True` is for development only. Use a production server if you deploy.
