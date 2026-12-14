# Frontend to Backend Connection Guide

This project is now serving the storefront through Django instead of just exposing raw HTML files from the filesystem.

## 1. What was connected

The following were connected to Django:

- HTML pages: home, shop, checkout, wishlist, product, order success
- CSS files in the css folder
- JavaScript files in the js folder
- Product API for the storefront catalog
- Order API for checkout submission

## 2. Django routing setup

The main routing lives in:

- config/urls.py
- pages/urls.py

The project now includes routes like:

- /
- /shop.html
- /checkout.html
- /css/style.css
- /js/main.js
- /api/products/
- /orders/create/

This means the browser no longer opens files directly from disk. Instead, it requests pages from Django, and Django returns the correct response.

## 3. How the HTML pages are served

The file pages/views.py contains a view named serve_frontend and serve_asset.

These functions:

- look for a requested file in the project root
- confirm it exists
- return it through Django with the proper content type

Example:

- request to /shop.html -> Django opens the shop.html file and returns it as HTML
- request to /css/style.css -> Django opens the style file and returns it as CSS
- request to /js/main.js -> Django opens the script and returns it as JavaScript

## 4. How the product catalog works

The product model is in:

- products/models.py

Product fields include:

- name
- slug
- description
- price
- category
- stock
- availability
- created_at
- updated_at

The product API is served by products/views.py as product_list().

That view:

- queries products that are available and have stock
- converts each product into a Python dictionary
- returns it as JSON using JsonResponse

So the frontend can fetch data like this:

fetch('/api/products/')

and receive a JSON response such as:

{
  "products": [
    {
      "id": 1,
      "name": "Classic Gold Chain",
      "slug": "classic-gold-chain",
      "price": "22000.00",
      "category": "jewelry",
      "image": "/images/Necklaces/IMG_2584.PNG"
    }
  ]
}

## 5. How the frontend reads the products

The shop page loads products dynamically from the API.

The JavaScript in js/main.js does this:

1. detects the shop page
2. fetches /api/products/
3. waits for the JSON response
4. loops through the products array
5. builds HTML product cards
6. injects them into the shop page

This is why the products now show from the database instead of from hardcoded HTML cards.

## 6. How the order system works

The checkout page sends order data to Django through:

- checkout.html
- orders/views.py

The frontend does a fetch like:

fetch('/orders/create/', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(orderData)
})

The backend validates the customer, payment method, and cart, then:

- reads JSON from the request body
- loads product prices and stock from the database instead of trusting cart prices
- calculates delivery using the selected state and free-delivery threshold
- creates a Customer record
- creates an Order record
- creates OrderItem records
- updates stock
- returns a JSON success response

## 7. How products are added

You can add products in two ways:

### Option A: Django admin

1. Run: python manage.py createsuperuser
2. Open: http://localhost:8000/admin/
3. Add products to the Product model
4. The shop page will automatically show them through the API

### Option B: Seed command

There is also a seed command in:

- products/management/commands/seed_products.py

Run:

python manage.py seed_products

This adds sample storefront items to the database.

## 8. Verification steps

Run the Django checks and tests from the project directory:

```text
python manage.py check
python manage.py test
```

## 9. Summary

The project is now set up like this:

- frontend pages are served by Django
- static assets are served by Django
- the shop reads real product data from the database
- checkout sends real order data to Django
- the backend stores everything in Django models

This is the foundation of a proper full-stack website.

## 10. Remaining work

- Add a real online payment provider and verify payment before treating an order as paid.
- Configure the WhatsApp business number; WhatsApp checkout currently displays a setup message and does not create an order.
- Replace remaining homepage category image placeholders with real assets.
- Configure production settings, including a secret key, `DEBUG=False`, HTTPS, and secure cookies. `python manage.py check --deploy` currently reports these deployment warnings.
- Add browser-level tests for storefront and checkout interactions; the current automated tests cover Django APIs only.
