from rest_framework import status
from rest_framework.response import Response
from typing import TypedDict, Optional


class APIResponseType(TypedDict):
    status: str
    message: str
    data: Optional[dict]
    errors: Optional[dict]



class APIResponseBuilder:
    """Helper class for building standardized API responses"""
    
    @staticmethod
    def success(message: str, data: Optional[dict] = None, status_code: int = status.HTTP_200_OK) -> Response:
        """
        Build a success response
        
        Args:
            message (str): Success message
            data (dict, optional): Response data. Defaults to None.
            status_code (int, optional): HTTP status code. Defaults to 200.
            
        Returns:
            Response: DRF Response object with standardized format
        """
        response_data: APIResponseType = {
            'status': 'success',
            'message': message,
            'data': data
        }
        
        if data:
            response_data['data'] = data
            
        return Response(response_data, status=status_code)
    
    @staticmethod
    def error(message: str, errors: Optional[dict] = None, status_code: int = status.HTTP_400_BAD_REQUEST) -> Response:
        """
        Build an error response
        
        Args:
            message (str): Error message
            errors (dict, optional): Validation errors. Defaults to None.
            status_code (int, optional): HTTP status code. Defaults to 400.
            
        Returns:
            Response: DRF Response object with standardized format
        """
        response_data: APIResponseType = {
            'status': 'error',
            'message': message,
            'errors': errors
        }
        
        if errors:
            response_data['errors'] = errors
            
        return Response(response_data, status=status_code) 