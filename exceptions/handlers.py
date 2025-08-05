# app/exceptions/handlers.py
from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import IntegrityError
from psycopg2.errors import UniqueViolation as PgUniqueViolation
from psycopg2.errors import ForeignKeyViolation as PgForeignKeyViolation
from starlette.status import HTTP_422_UNPROCESSABLE_ENTITY, HTTP_404_NOT_FOUND
import re

# Define custom exceptions at the top of the file
class NoDataFound(Exception):
    """Custom exception for when no data is found"""
    pass

class UniqueViolation(Exception):
    """Custom exception for unique constraint violations"""
    pass

class ForeignKeyViolation(Exception):
    """Custom exception for foreign key constraint violations"""
    pass

def register_exception_handlers(app):
    """Register all exception handlers to the app"""
    
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        errors = {}
        for err in exc.errors():
            field = err["loc"][-1]
            message = err["msg"]
            errors.setdefault(field, []).append(message)

        return JSONResponse(
            status_code=HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "status": 422,
                "message": "Validator errors.",
                "data": errors
            }
        )

    # Handle custom NoDataFound exception
    @app.exception_handler(NoDataFound)
    async def no_data_found_handler(request: Request, exc: NoDataFound):
        return JSONResponse(
            status_code=HTTP_404_NOT_FOUND,
            content={
                "status": 404,
                "message": "Resource not found.",
                "data": {
                    "id": ["Item(s) not found."]
                }
            }
        )

    # Handle custom UniqueViolation exception
    @app.exception_handler(UniqueViolation)
    async def custom_unique_violation_handler(request: Request, exc: UniqueViolation):
        return JSONResponse(
            status_code=422,
            content={
                "status": 422,
                "message": "Validator errors.",
                "data": {
                    "name": ["The name has already been taken."]
                }
            }
        )

    # Handle PostgreSQL UniqueViolation (from psycopg2)
    @app.exception_handler(PgUniqueViolation)
    async def pg_unique_violation_handler(request: Request, exc: PgUniqueViolation):
        return JSONResponse(
            status_code=422,
            content={
                "status": 422,
                "message": "Validator errors.",
                "data": {
                    "name": ["The name has already been taken."]
                }
            }
        )

    # Handle custom ForeignKeyViolation exception
    @app.exception_handler(ForeignKeyViolation)
    async def custom_foreign_key_violation_handler(request: Request, exc: ForeignKeyViolation):
        error_str = str(exc)
        field_name = None

        # Extract the field name from the error message
        if "point_of_sale_city_id_fkey" in error_str:
            field_name = "city_id"
        elif "point_of_sale_pos_type_id_fkey" in error_str:
            field_name = "pos_type_id"
        elif "point_of_sale_pos_manager_id_fkey" in error_str:
            field_name = "pos_manager_id"
        else:
            # Try to extract field name from the error message
            match = re.search(r"Key \((\w+)\)=", error_str)
            field_name = match.group(1) if match else "reference"

        return JSONResponse(
            status_code=422,
            content={
                "status": 422,
                "message": "Validator errors.",
                "data": {
                    field_name: ["Item(s) not found."]
                }
            }
        )

    # Handle PostgreSQL ForeignKeyViolation (from psycopg2)
    @app.exception_handler(PgForeignKeyViolation)
    async def pg_foreign_key_violation_handler(request: Request, exc: PgForeignKeyViolation):
        error_str = str(exc)
        field_name = None

        # Extract the field name from the error message
        if "point_of_sale_city_id_fkey" in error_str:
            field_name = "city_id"
        elif "point_of_sale_pos_type_id_fkey" in error_str:
            field_name = "pos_type_id"
        elif "point_of_sale_pos_manager_id_fkey" in error_str:
            field_name = "pos_manager_id"
        else:
            # Try to extract field name from the error message
            match = re.search(r"Key \((\w+)\)=", error_str)
            field_name = match.group(1) if match else "reference"

        return JSONResponse(
            status_code=422,
            content={
                "status": 422,
                "message": "Validator errors.",
                "data": {
                    field_name: ["Item(s) not found."]
                }
            }
        )

    # Handle SQLAlchemy IntegrityError
    @app.exception_handler(IntegrityError)
    async def integrity_error_handler(request: Request, exc: IntegrityError):
        error_str = str(exc.orig)
        
        # Check if it's a unique constraint violation
        if "unique constraint" in error_str.lower() or "duplicate key" in error_str.lower():
            return JSONResponse(
                status_code=422,
                content={
                    "status": 422,
                    "message": "Validator errors.",
                    "data": {
                        "name": ["The name has already been taken."]
                    }
                }
            )
        
        # Check if it's a foreign key constraint violation
        if "foreign key constraint" in error_str.lower():
            field_name = "reference"
            if "point_of_sale_city_id_fkey" in error_str:
                field_name = "city_id"
            elif "point_of_sale_pos_type_id_fkey" in error_str:
                field_name = "pos_type_id"
            elif "point_of_sale_pos_manager_id_fkey" in error_str:
                field_name = "pos_manager_id"
            else:
                # Try to extract field name from the error message
                match = re.search(r"Key \((\w+)\)=", error_str)
                field_name = match.group(1) if match else "reference"

            return JSONResponse(
                status_code=422,
                content={
                    "status": 422,
                    "message": "Validator errors.",
                    "data": {
                        field_name: ["Item(s) not found."]
                    }
                }
            )

        # Generic integrity error
        return JSONResponse(
            status_code=422,
            content={
                "status": 422,
                "message": "Validator errors.",
                "data": {
                    "detail": ["Database integrity constraint violated."]
                }
            }
        )

    # Handle 404 HTTPExceptions specifically
    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        if exc.status_code == HTTP_404_NOT_FOUND:
            return JSONResponse(
                status_code=HTTP_404_NOT_FOUND,
                content={
                    "status": 404,
                    "message": "Resource not found.",
                    "data": {
                        "id": ["Item(s) not found."]
                    }
                }
            )
        
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "status": exc.status_code,
                "message": "Error.",
                "data": {
                    "detail": [exc.detail]
                }
            }
        )

    # General exception handler (catch-all)
    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        return JSONResponse(
            status_code=500,
            content={
                "status": 500,
                "message": "Server error.",
                "data": {
                    "detail": ["An unexpected error occurred."]
                }
            }
        )