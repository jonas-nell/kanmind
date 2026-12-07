from django.contrib.auth.models import User
from rest_framework import serializers
from django.contrib.auth import authenticate


class RegistrationSerializer(serializers.Serializer):
    """
    Validates registration data and creates a new user.

    Expects fullname, email, password and repeated_password.
    The password fields are write-only, so they are never included
    in serialized output.
    """
    fullname = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    repeated_password = serializers.CharField(write_only=True)

    def validate_email(self, value):
        """Normalize the email to lowercase and ensure it is not taken yet."""
        email = value.lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError(
                'This email is already registered')
        return email

    def validate(self, data):
        """Check that both password fields match."""
        if data['password'] != data['repeated_password']:
            raise serializers.ValidationError(
                {'repeated_password': 'Passwords do not match'}
            )
        return data

    def create(self, validated_data):
        """
        Create and return a new user.

        Django's User model requires a username, but the app logs in via
        email, so the email is used as the username. create_user() hashes
        the password instead of storing it as plain text.
        """
        return User.objects.create_user(
            username=validated_data['email'],
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data['fullname'],
        )


class LoginSerializer(serializers.Serializer):
    """
    Validates login credentials (email and password).

    On success, the authenticated user is added to the validated data
    under the key "user" so the view can use it (e.g. to get or create
    the auth token).
    """
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        """Authenticate the user, or raise a validation error."""
        user = authenticate(
            username=data['email'].lower(),
            password=data['password'],
        )
        if user is None:
            raise serializers.ValidationError('Invalid email or password')
        data['user'] = user
        return data
