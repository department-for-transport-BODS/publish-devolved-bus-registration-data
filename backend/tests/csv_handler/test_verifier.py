from unittest.mock import MagicMock, patch
from auth.verifier import TokenVerifier, token_verifier
import pytest
from utils.exceptions import AppClientIdIsNotSet, RegionIsNotSet, UserPoolIdIsNotSet
import jwt
from fastapi import HTTPException


@patch("auth.verifier.AWS_REGION", "test_region")
@patch("auth.verifier.USERPOOL_ID", "test_userpool_id")
@patch("auth.verifier.APP_CLIENT_ID", "test_app_client_id")
def test_verify_token_valid_token():
    jwks_client = MagicMock()
    jwks_client.get_signing_key_from_jwt.return_value.key = "public_key"

    with (
        patch("auth.verifier._cognito_jwks_client", return_value=jwks_client),
        patch(
            "auth.verifier.jwt.decode",
            return_value={"sub": "1234"},
        ) as decode,
    ):
        verifier = TokenVerifier("valid_token")

        assert verifier.verify_token() is True
        assert verifier.claims == {"sub": "1234"}

    decode.assert_called_once_with(
        "valid_token",
        "public_key",
        algorithms=["RS256"],
        issuer="https://cognito-idp.test_region.amazonaws.com/test_userpool_id",
        options={"verify_aud": False},
    )
    jwks_client.get_signing_key_from_jwt.assert_called_once_with("valid_token")


@patch("auth.verifier.APP_CLIENT_ID", "APP_CLIENT_ID is not set")
def test_verify_token_missing_app_client_id():
    token = "valid_token"
    with pytest.raises(AppClientIdIsNotSet):
        verifier = TokenVerifier(token)
        verifier.verify_token()


@patch("auth.verifier.USERPOOL_ID", "USERPOOL_ID is not set")
def test_verify_token_missing_userpool_id():
    token = "valid_token"
    with pytest.raises(UserPoolIdIsNotSet):
        verifier = TokenVerifier(token)
        verifier.verify_token()


@patch("auth.verifier.AWS_REGION", "REGION is not set")
def test_verify_token_missing_region():
    token = "valid_token"
    with pytest.raises(RegionIsNotSet):
        verifier = TokenVerifier(token)
        verifier.verify_token()


@patch("auth.verifier.AWS_REGION", "test_region")
@patch("auth.verifier.USERPOOL_ID", "test_userpool_id")
@patch("auth.verifier.APP_CLIENT_ID", "test_app_client_id")
def test_verify_token_invalid_token():
    jwks_client = MagicMock()
    jwks_client.get_signing_key_from_jwt.return_value.key = "public_key"
    with (
        patch("auth.verifier._cognito_jwks_client", return_value=jwks_client),
        patch(
            "auth.verifier.jwt.decode",
            side_effect=jwt.InvalidTokenError("Invalid token"),
        ),
    ):
        verifier = TokenVerifier("invalid_token")
        assert verifier.verify_token() is False
        assert verifier.claims is None


@patch("auth.verifier.log.debug")
@patch("auth.verifier.AWS_REGION", "test_region")
@patch("auth.verifier.USERPOOL_ID", "test_userpool_id")
@patch("auth.verifier.APP_CLIENT_ID", "test_app_client_id")
@patch("auth.verifier.TokenVerifier.verify_token", return_value=False)
def test_token_verifier_invalid_token(mock_verify_token, mock_log):
    # Arrange
    token = MagicMock()
    token.credentials = "invalid"
    with pytest.raises(HTTPException):
        token_verifier(token)
    mock_log.assert_called_once_with("Token verification status: False")
    # Acit
    # Asisert
