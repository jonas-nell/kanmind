from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import RegistrationSerializer, LoginSerializer

def build_auth_data(user):
    """
    Build the response payload returned after registration and login.

    Gets the user's auth token (or creates it on first use) so the
    frontend can send it with later requests. Both views share this
    helper, so they always return the same data structure.
    """
    token, _ = Token.objects.get_or_create(user=user)
    return {
        'token': token.key,
        'fullname': user.first_name,
        'email': user.email,
        'user_id': user.id,
    }


class RegistrationView(APIView):
    """
    POST: register a new user and log them in right away.

    Returns the auth data (token, fullname, email, user_id) with
    status 201, so the user doesn't have to log in separately.
    """
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(build_auth_data(user), status=status.HTTP_201_CREATED)

class LoginView(APIView):
    """
    POST: log in with email and password.

    Returns the auth data (token, fullname, email, user_id) with
    status 200.
    """
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        return Response(build_auth_data(user), status=status.HTTP_200_OK)