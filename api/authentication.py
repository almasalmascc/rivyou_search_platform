from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.exceptions import AuthenticationFailed
from api.models import BlacklistedToken


class CustomJWTAuthentication(JWTAuthentication):
    def get_validated_token(self, raw_token):
        validated_token = super().get_validated_token(raw_token)
        jti = validated_token.get('jti')
        if jti and BlacklistedToken.objects.filter(jti=jti).exists():
            raise AuthenticationFailed('Token has been invalidated (logged out).', code='token_not_valid')
        return validated_token
