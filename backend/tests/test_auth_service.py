"""认证服务 — 纯函数测试（不依赖数据库）"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.auth_service import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
)


class TestPasswordHashing:
    """密码加密与验证"""

    def test_hash_and_verify(self):
        hashed = hash_password("my_password_123")
        assert verify_password("my_password_123", hashed) is True

    def test_wrong_password(self):
        hashed = hash_password("correct_password")
        assert verify_password("wrong_password", hashed) is False

    def test_hash_is_stable(self):
        """每次 hash 结果不同（bcrypt salt 随机），但都能验证"""
        h1 = hash_password("test")
        h2 = hash_password("test")
        assert h1 != h2  # 不同盐值
        assert verify_password("test", h1) is True
        assert verify_password("test", h2) is True

    def test_empty_password(self):
        hashed = hash_password("")
        assert verify_password("", hashed) is True

    def test_long_password(self):
        pwd = "a" * 72  # bcrypt 最大长度
        hashed = hash_password(pwd)
        assert verify_password(pwd, hashed) is True


class TestJWT:
    """JWT Token 生成与验证"""

    def test_create_and_decode(self):
        token = create_access_token(user_id=1, username="test", role="investor")
        payload = decode_access_token(token)
        assert payload is not None
        assert payload["user_id"] == 1
        assert payload["username"] == "test"
        assert payload["role"] == "investor"

    def test_token_contains_exp(self):
        token = create_access_token(1, "user", "investor")
        payload = decode_access_token(token)
        assert "exp" in payload
        assert "iat" in payload

    def test_invalid_token(self):
        assert decode_access_token("not.a.valid.token") is None

    def test_empty_token(self):
        assert decode_access_token("") is None

    def test_roles(self):
        """不同角色 Token 正确编码"""
        for role in ["investor", "advisor", "admin"]:
            token = create_access_token(1, "user", role)
            payload = decode_access_token(token)
            assert payload["role"] == role
