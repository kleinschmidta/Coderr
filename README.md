# Coderr – Backend

REST API backend for **Coderr**, a freelancer marketplace: business users publish
service offers in three packages (basic, standard, premium), customers order them
and leave reviews.

This repository contains the backend only. The frontend lives in a separate repository.

## Tech Stack

- Python 3.12+ (tested with 3.14)
- Django 6.1.1
- Django REST Framework 3.18.1
- SQLite (development database)

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/kleinschmidta/Coderr.git
cd Coderr
```

### 2. Create and activate a virtual environment

Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies and set up the database

```bash
pip install -r requirements.txt
python manage.py migrate
```

The database (`db.sqlite3`) is not part of the repository and is created by `migrate`.

### 4. Create an admin user (recommended)

```bash
python manage.py createsuperuser
```

Needed for the admin panel and for deleting orders, which only staff users may do.

### 5. Start the development server

```bash
python manage.py runserver
```

The API is now available at `http://127.0.0.1:8000/api/`.

## Running Tests and Quality Checks

```bash
python manage.py test           # run all tests
coverage run manage.py test     # run tests with coverage measurement
coverage report                 # show the coverage report
flake8                          # check PEP 8 (configured in .flake8)
```

## Authentication

The API uses token authentication. Registration and login both return a token:

```json
POST /api/login/
{ "username": "exampleUsername", "password": "examplePassword" }

200 OK
{ "token": "83bf098723b08f7b23429u0fv8274", "username": "exampleUsername",
  "email": "example@mail.de", "user_id": 1 }
```

Send the token with every protected request:

```
Authorization: Token 83bf098723b08f7b23429u0fv8274
```

## User Types and Permissions

Every user has a `type`, chosen at registration: `customer` or `business`.

| Action | Allowed for |
|---|---|
| List offers | everyone (no token needed) |
| Read profiles, single offers, orders, reviews | any authenticated user |
| Update a profile | the profile owner |
| Create offers | business users |
| Update / delete an offer | the offer's creator |
| Create orders | customers |
| Update an order's status | the order's business user |
| Delete orders | staff users (admins) |
| Create reviews | customers (one per business user) |
| Update / delete a review | the review's creator |
| Registration, login, base info | everyone (no token needed) |

## API Overview

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/registration/` | Register a user, returns a token |
| POST | `/api/login/` | Log in, returns a token |
| GET, PATCH | `/api/profile/{pk}/` | Show / update a user profile |
| GET | `/api/profiles/business/` | List all business profiles |
| GET | `/api/profiles/customer/` | List all customer profiles |
| GET, POST | `/api/offers/` | List offers (filterable, paginated) / create an offer |
| GET, PATCH, DELETE | `/api/offers/{id}/` | Show / update / delete an offer |
| GET | `/api/offerdetails/{id}/` | Show a single offer detail |
| GET, POST | `/api/orders/` | List own orders / create an order |
| PATCH, DELETE | `/api/orders/{id}/` | Update order status / delete an order |
| GET | `/api/order-count/{business_user_id}/` | Number of orders in progress |
| GET | `/api/completed-order-count/{business_user_id}/` | Number of completed orders |
| GET, POST | `/api/reviews/` | List reviews (filterable) / create a review |
| PATCH, DELETE | `/api/reviews/{id}/` | Update / delete a review |
| GET | `/api/base-info/` | Platform statistics |

### Query parameters

- `GET /api/offers/`: `creator_id`, `min_price`, `max_delivery_time`, `search`
  (title and description), `ordering` (`updated_at`, `min_price`, prefix `-` for
  descending), `page`, `page_size`
- `GET /api/reviews/`: `business_user_id`, `reviewer_id`, `ordering`
  (`updated_at`, `rating`, prefix `-` for descending)

Invalid query parameters return `400 Bad Request`.

## Special Behaviour

- **Pagination:** only the offer list is paginated (10 per page by default, adjustable
  with `page_size`). All other lists return a plain JSON array.
- **Offers** must be created with exactly three details (`basic`, `standard`,
  `premium`). When updating via PATCH, details are matched by their `offer_type`;
  details are never added or removed.
- **Orders** copy the values of the chosen offer detail (title, price, features, ...).
  Later changes to the offer do not affect existing orders. The order list returns
  the user's orders as customer or business user, newest first.
- **Order status** can only be changed via PATCH with the single field `status`
  (`in_progress`, `completed`, `cancelled`); other fields are rejected.
- **Reviews:** a customer can review each business user only once. Only `rating`
  (1–5) and `description` can be updated.
- **Base info** (`/api/base-info/`) is public. `average_rating` is rounded half up
  to one decimal place.

## Project Structure

```
core/          project settings and central URL routing
auth_app/      users, registration, login, profiles
offers_app/    offers and offer details
orders_app/    orders and order counts
reviews_app/   reviews
base_app/      platform statistics (base info)
```

Each app keeps its API code in an `api/` folder (`views.py`, `serializers.py`,
`urls.py`, `permissions.py`).

## Admin Panel

Available at `http://127.0.0.1:8000/admin/` after creating a superuser. Users, offers
(with their details), orders and reviews can be managed there. The user type can be
set in the user's "Profile" section.

## Development Notes

This project is configured for local development, not for production:

- `DEBUG = True` – must be set to `False` (and `ALLOWED_HOSTS` configured) for production.
- `SECRET_KEY` is stored in `core/settings.py` – in production it must be replaced and
  loaded from an environment variable.
- SQLite is used as the database.
