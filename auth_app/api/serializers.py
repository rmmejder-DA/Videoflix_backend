from django.contrib.auth import get_user_model, password_validation
from rest_framework import serializers


class RegisterSerializer(serializers.ModelSerializer):
    """Creates an inactive user account from e-mail and matching passwords."""

    confirmed_password = serializers.CharField(write_only=True)

    class Meta:
        model = get_user_model()
        fields = ['id', 'email', 'password', 'confirmed_password']
        extra_kwargs = {'password': {'write_only': True}}

    def validate_email(self, value):
        """Reject e-mail addresses that are already registered."""
        if get_user_model().objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError('A user with this e-mail already exists.')
        return value

    def validate(self, attrs):
        """Check that both passwords match and satisfy the password rules."""
        if attrs['password'] != attrs['confirmed_password']:
            raise serializers.ValidationError({'confirmed_password': 'Passwords do not match.'})
        password_validation.validate_password(attrs['password'])
        return attrs

    def create(self, validated_data):
        """Create the user with the e-mail as username; the account stays inactive."""
        email = validated_data['email']
        user = get_user_model()(username=email, email=email, is_active=False)
        user.set_password(validated_data['password'])
        user.save()
        return user


class LoginSerializer(serializers.Serializer):
    """Validates e-mail and password and returns the matching active user."""

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        """Authenticate the user by e-mail and password."""
        user = get_user_model().objects.filter(email__iexact=attrs['email']).first()
        if user is None:
            raise serializers.ValidationError('Invalid credentials.')
        if not user.check_password(attrs['password']):
            raise serializers.ValidationError('Invalid credentials.')
        if not user.is_active:
            raise serializers.ValidationError('Account is not activated. Please check your e-mail.')
        attrs['user'] = user
        return attrs


class EmailSerializer(serializers.Serializer):
    """Carries the e-mail address for a password reset request."""

    email = serializers.EmailField()


class PasswordConfirmSerializer(serializers.Serializer):
    """Validates the new password and its confirmation."""

    new_password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        """Check that both passwords match and satisfy the password rules."""
        if attrs['new_password'] != attrs['confirm_password']:
            raise serializers.ValidationError({'confirm_password': 'Passwords do not match.'})
        password_validation.validate_password(attrs['new_password'])
        return attrs
