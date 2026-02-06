"""
WeChat Mini-Program Service

Handles WeChat authentication and API interactions.
"""
import logging
import requests
from typing import Optional, Dict
from datetime import datetime, timedelta

from app.database.config import WechatConfig

logger = logging.getLogger(__name__)


class WechatService:
    """
    WeChat Mini-Program service wrapper.

    Provides methods for WeChat login, session management, and API calls.
    """

    # WeChat API endpoints
    OAUTH_URL = "https://api.weixin.qq.com/sns/jscode2session"
    ACCESS_TOKEN_URL = "https://api.weixin.qq.com/cgi-bin/token"
    USER_INFO_URL = "https://api.weixin.qq.com/cgi-bin/user/info"

    def __init__(self):
        """Initialize WeChat service"""
        self.app_id = WechatConfig.APP_ID
        self.app_secret = WechatConfig.APP_SECRET
        self.token = WechatConfig.TOKEN
        self.encoding_aes_key = WechatConfig.ENCODING_AES_KEY

    def is_configured(self) -> bool:
        """Check if WeChat is properly configured"""
        return WechatConfig.is_configured()

    async def login(self, code: str) -> Optional[Dict]:
        """
        WeChat mini-program login using authorization code.

        Args:
            code: Authorization code from WeChat mini-program

        Returns:
            Dictionary with openid and session_key, or None if failed

        Raises:
            Exception: If login request fails
        """
        if not self.is_configured():
            logger.warning("WeChat not configured, returning mock data for testing")
            return {
                "openid": "test_openid",
                "session_key": "test_session_key"
            }

        params = {
            "appid": self.app_id,
            "secret": self.app_secret,
            "js_code": code,
            "grant_type": "authorization_code"
        }

        try:
            response = requests.get(self.OAUTH_URL, params=params, timeout=5)
            response.raise_for_status()

            data = response.json()

            # Check for errors
            if "errcode" in data:
                error_msg = data.get("errmsg", "Unknown error")
                logger.error(f"WeChat login error: {data}")
                raise Exception(f"WeChat login failed: {error_msg}")

            logger.info(f"WeChat login successful for openid: {data.get('openid')}")
            return data

        except requests.RequestException as e:
            logger.error(f"WeChat login request failed: {e}")
            raise Exception(f"WeChat login request failed: {e}")

    def get_access_token(self) -> Optional[str]:
        """
        Get WeChat API access token.

        Returns:
            Access token string or None if failed

        Raises:
            Exception: If request fails
        """
        if not self.is_configured():
            logger.warning("WeChat not configured")
            return None

        params = {
            "grant_type": "client_credential",
            "appid": self.app_id,
            "secret": self.app_secret
        }

        try:
            response = requests.get(self.ACCESS_TOKEN_URL, params=params, timeout=5)
            response.raise_for_status()

            data = response.json()

            # Check for errors
            if "errcode" in data:
                error_msg = data.get("errmsg", "Unknown error")
                logger.error(f"WeChat access token error: {data}")
                raise Exception(f"Failed to get access token: {error_msg}")

            access_token = data.get("access_token")
            expires_in = data.get("expires_in", 7200)

            logger.info(f"WeChat access token obtained, expires in {expires_in} seconds")
            return access_token

        except requests.RequestException as e:
            logger.error(f"WeChat access token request failed: {e}")
            raise Exception(f"WeChat access token request failed: {e}")

    def send_template_message(
        self,
        openid: str,
        template_id: str,
        data: Dict,
        page: Optional[str] = None,
        miniprogram_state: str = "formal"
    ) -> bool:
        """
        Send template message to user.

        Args:
            openid: User's openid
            template_id: Template message ID
            data: Template data dictionary
            page: Page to jump to (optional)
            miniprogram_state: Mini-program state (formal/trial/developer)

        Returns:
            True if successful

        Raises:
            Exception: If request fails
        """
        if not self.is_configured():
            logger.warning("WeChat not configured")
            return False

        access_token = self.get_access_token()
        if not access_token:
            raise Exception("Failed to get access token")

        url = f"https://api.weixin.qq.com/cgi-bin/message/subscribe/send?access_token={access_token}"

        payload = {
            "touser": openid,
            "template_id": template_id,
            "data": data
        }

        if page:
            payload["page"] = page

        if miniprogram_state:
            payload["miniprogram_state"] = miniprogram_state

        try:
            response = requests.post(url, json=payload, timeout=5)
            response.raise_for_status()

            response_data = response.json()

            if response_data.get("errcode") != 0:
                error_msg = response_data.get("errmsg", "Unknown error")
                logger.error(f"WeChat template message error: {response_data}")
                raise Exception(f"Failed to send template message: {error_msg}")

            logger.info(f"Template message sent to {openid}")
            return True

        except requests.RequestException as e:
            logger.error(f"WeChat template message request failed: {e}")
            raise Exception(f"WeChat template message request failed: {e}")

    def decrypt_phone_number(
        self,
        encrypted_data: str,
        iv: str,
        session_key: str
    ) -> Optional[Dict]:
        """
        Decrypt encrypted phone number from WeChat.

        Args:
            encrypted_data: Encrypted data
            iv: Initial vector
            session_key: Session key from login

        Returns:
            Decrypted phone number info or None if failed

        Raises:
            Exception: If decryption fails
        """
        import base64
        from Crypto.Cipher import AES

        if not session_key:
            logger.error("Session key not provided")
            return None

        try:
            # Base64 decode
            encrypted_data = base64.b64decode(encrypted_data)
            iv = base64.b64decode(iv)
            session_key = base64.b64decode(session_key)

            # Decrypt
            cipher = AES.new(session_key, AES.MODE_CBC, iv)
            decrypted = cipher.decrypt(encrypted_data)

            # Remove padding
            pad = decrypted[-1]
            decrypted = decrypted[:-pad]

            # Parse JSON
            import json
            phone_info = json.loads(decrypted.decode('utf-8'))

            logger.info(f"Phone number decrypted for user")
            return phone_info

        except Exception as e:
            logger.error(f"Failed to decrypt phone number: {e}")
            raise Exception(f"Failed to decrypt phone number: {e}")

    def generate_qr_code(
        self,
        scene: str,
        page: Optional[str] = None,
        width: int = 430,
        auto_color: bool = False,
        line_color: Optional[Dict] = None,
        is_hyaline: bool = False
    ) -> Optional[bytes]:
        """
        Generate WeChat mini-program QR code.

        Args:
            scene: Scene parameter (max 32 characters)
            page: Page path (optional)
            width: QR code width
            auto_color: Auto color
            line_color: Line color (r, g, b)
            is_hyaline: Is transparent background

        Returns:
            QR code image bytes or None if failed

        Raises:
            Exception: If request fails
        """
        if not self.is_configured():
            logger.warning("WeChat not configured")
            return None

        access_token = self.get_access_token()
        if not access_token:
            raise Exception("Failed to get access token")

        url = f"https://api.weixin.qq.com/wxa/getwxacodeunlimit?access_token={access_token}"

        payload = {
            "scene": scene,
            "width": width,
            "auto_color": auto_color,
            "is_hyaline": is_hyaline
        }

        if page:
            payload["page"] = page

        if line_color:
            payload["line_color"] = line_color

        try:
            response = requests.post(url, json=payload, timeout=5)

            # Check if response is an error (returns JSON on error)
            if response.headers.get('Content-Type') == 'application/json':
                error_data = response.json()
                error_msg = error_data.get("errmsg", "Unknown error")
                logger.error(f"WeChat QR code error: {error_data}")
                raise Exception(f"Failed to generate QR code: {error_msg}")

            # Return image bytes
            return response.content

        except requests.RequestException as e:
            logger.error(f"WeChat QR code request failed: {e}")
            raise Exception(f"WeChat QR code request failed: {e}")


# Singleton instance
wechat_service = WechatService()
