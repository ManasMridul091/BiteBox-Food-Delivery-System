
# BiteBox – Food Delivery Order Management System

## Project Overview

BiteBox is a cloud-based Food Delivery Order Management System
developed as a Cloud Computing Project-Based Learning (PBL)
project.

The application allows customers to browse restaurants,
explore food menus, add items to their cart, place orders,
and track order status.

Administrators can view orders and update their delivery status.

## Features

- Seven restaurants with 70 food menu items.
- Food browsing and menu filtering.
- Interactive cart with quantity controls.
- Customer checkout and order placement.
- Order tracking.
- Admin order management and status updates.
- Server-side order validation.
- Cloud Firestore order storage.
- BigQuery analytics integration.
- Health monitoring endpoint.

## Technology Stack

### Frontend
- HTML
- CSS
- JavaScript

### Backend
- Python
- Flask

### Google Cloud Services
- Google Cloud Run
- Google Cloud Firestore
- Google BigQuery

## System Architecture

Customer/Admin Browser
        |
       HTTPS
        |
 Google Cloud Run
   Flask Application
      /       \
 Firestore   BigQuery

## Local Setup

1. Clone the repository.

2. Create a virtual environment:

   python -m venv .venv

3. Activate it on Windows:

   .venv\Scripts\Activate.ps1

4. Install dependencies:

   pip install -r requirements.txt

5. Configure Google Cloud authentication
   and the required project settings.

6. Start the application:

   python main.py

7. Open the application at:

   http://127.0.0.1:8080

## Cloud Configuration

The application is configured to use:

- Firestore database: food-orders
- Firestore collection: orders
- BigQuery dataset: food_delivery_analytics
- BigQuery table: orders
- Cloud Run service: food-delivery-app

## Academic Project

Developed as a Cloud Computing Project-Based Learning
project at MIT World Peace University.
