# Changelog

All significant changes to this project are documented in this file.
## [8.0]
### Added
- Docstrings
- PEP
- Graph optimization with JS
## [7.0]
### Added
- Stock adjustments
- Void transactions
- Pediction using Machine Learning
- Support for two languages ​​
- Support for two currencies.
## [6.0]
### Added
- Copy Flat Receipt (Nota)
- Generate Flat Receipt
- Order Tracking
- Predictions
- Vouchers
- Calendar-style view for reports
- Report dataset export to Excel

### Fixed
- HTML `floatformat` and `intcomma` filters
- Minor fix: year formatting in HTML

## [5.0]
### Added
- Updated report logic and GUI
- Daily transaction summary
- Stock tracking for bundles/packages
- Class for Expenses
- Nutritional information
- Waste/Discard tracking

### Fixed
- Query failure related to bundles/packages

## [4.0]
### Added
- Excel export for Members, Products, Suppliers, and Stock
- `@property` methods in the Product class for calculating differences and margins
- Bundles/packages within products
- Form module for transaction tracking
- Stock recording, stock cards, and stock summaries

### Fixed
- GUI
- Report HTML
- Removed some JS-based charts; charts are now generated via Python

## [3.0]
> Version 3.0 and later are web-based, built using the Django framework and a PostgreSQL database
### Added
- Migration to a PostgreSQL database
- Migration from PyInstaller/Tkinter to the Django framework
- Copy Flat Receipt
- Printer bridging (to print receipts from a VPS to a Windows desktop)
- Receipt format settings
- Admin login

### Fixed
- Stock recording
- Excel imports
- Reports
- Printing process via printer bridging

## [2.0]
> Versions 1.0 and 2.0 were desktop applications
### Added
- Logs for thermal printers and the database
- Receipt format settings
- Report content for Sales, Purchases, and Expenses
- Stock recording

### Fixed
- GUI bugs
- Excel import bugs for Members, Suppliers, and Products
- Numerical data in reports
- Refactored all modules for migration to Django and PostgreSQL

## [1.0]
> Version Versions 1.0 and 2.0 are desktop applications.
### Added
- SQLite3 database.
- Modules for Members, Suppliers, Products, Expenses, Sales Transactions, and Purchase Transactions.
- Direct printing of receipts to a thermal printer.
-