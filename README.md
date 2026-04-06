# Flask API Builder v3

This is a Flask-based builder app that lets you create multiple API-definition projects for different target stacks.

## What this builder does
- Create multiple projects
- Choose target server framework: Flask, FastAPI, Django, Next.js API
- Choose target database: MongoDB, MySQL, PostgreSQL, Supabase
- Define API routes, methods, CRUD operations, resource names, and fields
- Generate a ZIP bundle of API code for supported combinations
- Generate `schema.sql` automatically for table-based databases (MySQL, PostgreSQL, Supabase)
- Export `project_schema.json`

## Important reality
This project generates starter code. It does not magically solve auth, relationships, transactions, pagination, permissions, file uploads, or production hardening.

## Implemented generator support
- Flask + MongoDB
- Flask + MySQL
- Flask + PostgreSQL
- Flask + Supabase
- FastAPI + MongoDB
- FastAPI + MySQL
- FastAPI + PostgreSQL
- FastAPI + Supabase
- Django + MySQL
- Django + PostgreSQL
- Next.js API + MongoDB
- Next.js API + MySQL
- Next.js API + PostgreSQL
- Next.js API + Supabase

## Explicitly not implemented
- Django + MongoDB
- Django + Supabase

## Run locally
```bash
pip install -r requirements.txt
python run.py
```

Then open:
`http://127.0.0.1:5000`
