"""
Base model for PostgreSQL database using SQLAlchemy. This module defines the declarative base class
that other models will inherit from. It serves as the foundation for defining the database schema
and provides the necessary metadata for SQLAlchemy to create tables and manage the database structure.
"""

from sqlalchemy.orm import declarative_base

Base = declarative_base()
