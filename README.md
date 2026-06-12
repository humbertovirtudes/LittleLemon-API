# Little Lemon API Project

A fully functional REST API for the Little Lemon restaurant, built with Django REST Framework as part of the Meta Back-End Developer Professional Certificate.

## Features

This API supports the following functionalities:

### Admin
- Assign users to the Manager group
- Access the Manager group with an admin token
- Add menu items
- Add categories

### Manager
- Log in and get access tokens
- Update the item of the day (featured menu item)
- Assign users to the delivery crew
- Assign orders to the delivery crew

### Delivery Crew
- Access orders assigned to them
- Update an order as delivered

### Customer
- Register
- Log in using username and password and get access tokens
- Browse all categories
- Browse all menu items at once
- Browse menu items by category
- Paginate menu items
- Sort menu items by price
- Add menu items to the cart
- Access previously added items in the cart
- Place orders
- Browse their own orders

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/auth/users/` | POST | Register a new user |
| `/auth/token/login/` | POST | Get authentication token |
| `/api/categories` | GET, POST | List/Create categories |
| `/api/menu-items` | GET, POST | List/Create menu items |
| `/api/menu-items/<id>` | GET, PUT, PATCH, DELETE | Retrieve/Update/Delete menu item |
| `/api/groups/manager/users` | GET, POST | List/Add managers |
| `/api/groups/manager/users/<id>` | DELETE | Remove manager |
| `/api/groups/delivery-crew/users` | GET, POST | List/Add delivery crew |
| `/api/groups/delivery-crew/users/<id>` | DELETE | Remove delivery crew |
| `/api/cart/menu-items` | GET, POST, DELETE | List/Add/Clear cart items |
| `/api/orders` | GET, POST | List/Create orders |
| `/api/orders/<id>` | GET, PUT, PATCH, DELETE | Retrieve/Update/Delete order |

## Filtering, Ordering, and Pagination

- **Filter by category**: `/api/menu-items?category=appetizers`
- **Order by price**: `/api/menu-items?ordering=price` (use `-price` for descending)
- **Search**: `/api/menu-items?search=pasta`
- **Pagination**: `/api/menu-items?page=2`

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run migrations:
```bash
python manage.py migrate
```

3. Create superuser:
```bash
python manage.py createsuperuser
```

4. Run the server:
```bash
python manage.py runserver
```

## Authentication

This project uses token-based authentication via Djoser. To get a token:

1. Register: `POST /auth/users/` with `username`, `password`, `email`
2. Login: `POST /auth/token/login/` with `username`, `password`
3. Use the token in the Authorization header: `Token <your-token>`

## Technology Stack

- Python 3
- Django
- Django REST Framework
- Djoser (Authentication)
- SQLite (Database)
