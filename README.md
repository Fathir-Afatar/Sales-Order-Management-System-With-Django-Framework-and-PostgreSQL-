# Sales Order Management System With Django Framework and PostgreSQL
![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)
![Python](https://img.shields.io/badge/Python-3.x-blue.svg)
![Django](https://img.shields.io/badge/Framework-Django-darkgreen.svg)

> A robust, full-stack web application designed to streamline sales, inventory, and financial operations for small retail businesses.

---

## 🚀 Overview

**Sales Order Management System** is a production-ready web application built to help small retail business owners manage daily operations efficiently. Beyond standard transaction logging, the system delivers **interactive reports** featuring dynamic charts, executive summaries, and a calendar view that allows owners to interpret business data at a glance.

Hosted on a Linux VPS with a custom domain, the application ensures secure multi-user operations and seamless local hardware integration (such as thermal receipt printers).

---

## 🛠️ Tech Stack

* **Backend:** Python, Django Framework
* **Database:** PostgreSQL
* **Environment:** Linux VPS, Domain, Gunicorn, Nginx
* **Hardware Bridge:** Printer Bridge (ESC/POS thermal printer integration)
* **Data Processing:** Openpyxl / Pandas for Excel import and export operations

---

## ✨ Key Features

* **Secure Authentication:** Role-based user login protecting sensitive business data and maintaining complete audit trails.
* **Comprehensive Transaction Management:** Clean and structured tracking of sales, purchases, and operational expenses.
* **Member & Supplier Management:** Detailed directories for customers (members) and suppliers/vendors.
* **Advanced Product Management:** Inventory tracking featuring weight, brand, stock levels, buy/sell prices, and automated profit calculations.
* **Bulk Import & Export:** Direct Excel file importing for members, suppliers, and products, alongside analytical data exports for stock, entities, and reports.
* **Automated Stock Movement:** Real-time stock level updates triggered automatically by transactions.
* **Transaction Void & Audit Mechanism:** Dedicated stock reversal workflows to securely handle erroneous or canceled transactions.
* **Interactive Calendar Reports:** Daily transaction viewing rendered inside an intuitive calendar interface with real-time "Today" highlights.
* **Built-in Datasets:** Pre-structured datasets covering sales, suppliers, and expenses for advanced analysis.
* **Direct Receipt Printing:** Integrated with *Printer Bridge* to print sales receipts instantly without manual configuration.
* **Daily Summary Dashboard:** Real-time overview of current-day business performance at a glance.

---

## Other Features
* **Waste, Nutrition**: Beyond recording monetary transaction values, this feature tracks the nutritional content of products and the waste contribution associated with items purchased by members/customers (Beta).
* **Predictions**: Forecasts for sales volume, purchase volume, member growth, and inventory changes, along with logs detailing the model training process.
* **Forms**: Used to manage transaction status, payment methods, and the final outcome of sales transactions.
* **Tracking**: Monitors sales transactions and member orders; member names are masked to protect their privacy (Beta).
* **Wrapped**: A data repository designed for creating interactive reports—for instance, using tools like Canva—or for generating reports in the form of video presentations.

## Notes
- This Sales Order system is a web-based application; it runs on a server and is accessed via a web address. An internet connection and server configuration are required for it to function.
- Printing receipts requires a *bridging* application, which runs on the Windows operating system.
- This bridging application will be released in the near future.

## Prerequisites
- Python 3.10+
- Django 5.x
- PostgreSQL 14+ (used as the primary database, instead of Django's default SQLite3)
- Virtualenv (optional, for environment isolation)

> Notes: This projects **didn't use SQLite3**. All configuration database use through file`.env` dengan variabel `DB_NAME`, `DB_USER`, `DB_PASSWORD`,  `DB_HOST`, `DB_PORT`.

## 📦 Project Structure
```
sales_order_management/
├── config/                # Django project configurations & settings
├── locale/                # Translation (Bilingual, English and Indonesia)
├── media/                 # Images file, .png
├── pos_pintar/            # App Project, contains URL, migrations, templates, models, views
├── CHANGELOG.md           # List of this Application changes
├── LICENSE                # MIT License
├── README.md              # This File
├── requirements.txt       # Python package dependencies
└── manage.py              # Python command
```
## Sales Order Architecure
![Architecure](/media/Architecture.png)

## Sales Order Database ERD (Entity Relationship Diagram)
![ERD](/media/ERD.png)
> Note: The table name is in Indonesia Language. In the near future, we will add more explanation. (Coming Soon)

## Instalation
1. Clone repostory:
    ```bash
    https://github.com/Fathir-Afatar/Sales-Order-Management-System-With-Django-Framework-and-PostgreSQL-.git
    cd Sales-Order-Management-System-With-Django

2. Create .env file with contents:
    ```bash
    DEBUG=True
    SECRET_KEY=djang-key-xcvx
    DB_NAME=database_nama
    DB_USER=database_user
    DB_PASSWORD=database_password
    DB_HOST=***REMOVED***
    DB_PORT=***REMOVED***

> note: never hard-coded configuration in settins.py. All sensitive variable must save in .env.

3. Create virtual environment:
    ```bash
    python -m venv venv
    source venv/bin/activate

4. Install dependencies:
    ```bash
    pip install -r requirements.txt

5. Make sure PostgreSQL is running and database suitable with `.env`:
    ```bash
    sudo -u postgres createdb database_name
    sudo -u postgres createuser fathir --pwprompt
> change database_name dan fathir similar with configuration in .env

Alter database owner to new existing (optional)
ALTER DATABASE db_name OWNER TO new_owner;

6. Migrate database:
    ```bash
    python manage.py makemigrations
    python manage.py migrate

7. Create superuser account for login:
    ```bash
    python manage.py createsuperuser
>Follow the instruction to fill username, email, and password.

8. (Optional) Collect static files:
    ```bash
    python manage.py collectstatic

9. Run server(development):
    ```bash
    python manage.py runserver
    ```
> (Note: This project use authentication system from Django).

Once the server is running, accessing http://127.0.0.1:80000/ will display the login page.
Use the newly created superuser account to log in to the system.

10. Runserver server(production, example with Gunicorn):

    ```bash
    gunicorn pos_pintar.wsgi
    ```

## Demo Fitur
- Main menu Sales Order Mangement
- Report
- Sales Transaction
> Coming Soon

## Contribution
Contributions are open to anyone. I’d be glad if this post could help resolve existing issues.

## Changelog
See [CHANGELOG.md](CHANGELOG.md) for version details and project progress.

## License
This project is freely available under the [MIT License](LICENSE) and may be used, modified, and shared, provided that the original creator, Fathir Afatar, is credited.