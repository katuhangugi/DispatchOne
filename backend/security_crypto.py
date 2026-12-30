"""
DispatchOne Enterprise Security & End-to-End Encryption Layer
-------------------------------------------------------------
Standard: AES-256-GCM (Authenticated Encryption with Associated Data)
Protects authentication credentials, API payloads and sensitive enterprise transactions.
"""

import os
import json
import time
import base64
import hashlib
import logging
from typing import Any, Dict, Union, Optional
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fastapi import HTTPException, status

logger = logging.getLogger("dispatchone.security")

ENTERPRISE_SECRET = os.getenv("DISPATCHONE_SECURITY_KEY", "DISPATCHONE_AES256_SECURE_KEY_2026")
KEY_BYTES = hashlib.sha256(ENTERPRISE_SECRET.encode("utf-8")).digest()
aesgcm = AESGCM(KEY_BYTES)

# Maximum replay window in seconds (24 hours tolerance for dev/multi-timezone)
REPLAY_WINDOW_SECONDS = 86400


def encrypt_payload(data: Any) -> Dict[str, Any]:
    """
    Encrypts a Python dictionary or primitive with AES-256-GCM.
    Returns: {"encrypted": True, "iv": base64_str, "ciphertext": base64_str, "timestamp": int}
    """
    try:
        now_ts = int(time.time() * 1000)
        envelope = {
            "data": data,
            "timestamp": now_ts,
            "nonce": os.urandom(8).hex()
        }
        plaintext = json.dumps(envelope, ensure_ascii=False).encode("utf-8")
        
        # 12-byte random IV as specified by NIST SP 800-38D
        iv = os.urandom(12)
        ciphertext_with_tag = aesgcm.encrypt(iv, plaintext, None)
        
        return {
            "encrypted": True,
            "iv": base64.b64encode(iv).decode("utf-8"),
            "ciphertext": base64.b64encode(ciphertext_with_tag).decode("utf-8"),
            "timestamp": now_ts
        }
    except Exception as e:
        logger.error(f"[Security] Encryption failure: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="安全加密模块处理异常"
        )


def decrypt_envelope(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Decrypts an encrypted envelope containing base64 iv and ciphertext.
    Enforces replay protection and authentication tag verification.
    """
    if not isinstance(payload, dict) or not payload.get("encrypted"):
        return payload

    iv_b64 = payload.get("iv")
    ct_b64 = payload.get("ciphertext")

    if not iv_b64 or not ct_b64:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="安全密文格式无效 (缺少 IV 或密文体)"
        )

    try:
        iv = base64.b64decode(iv_b64)
        ciphertext = base64.b64decode(ct_b64)

        if len(iv) != 12:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无效的安全向量长度 (IV 必须为 12 字节)"
            )

        decrypted_bytes = aesgcm.decrypt(iv, ciphertext, None)
        decrypted_str = decrypted_bytes.decode("utf-8")
        decrypted_json = json.loads(decrypted_str)

        # Replay attack prevention check
        if isinstance(decrypted_json, dict) and "timestamp" in decrypted_json and "data" in decrypted_json:
            ts = decrypted_json["timestamp"]
            current_ts = int(time.time() * 1000)
            diff_seconds = abs(current_ts - ts) / 1000.0

            if diff_seconds > REPLAY_WINDOW_SECONDS:
                logger.warning(f"[Security] Rejected replayed/expired payload (delta: {diff_seconds:.1f}s)")
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="安全请求已过期或疑似重放攻击，请同步本地时间并重试"
                )

            return decrypted_json["data"]

        return decrypted_json

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[Security] Decryption verification failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="安全解密校验失败：密文被篡改或密钥不匹配"
        )


def parse_security_payload(raw_body: Union[Dict[str, Any], Any]) -> Dict[str, Any]:
    """
    Transparently decrypts encrypted payload if envelope is detected,
    or passes through plain dictionary for backwards compatibility.
    """
    if isinstance(raw_body, dict) and raw_body.get("encrypted"):
        return decrypt_envelope(raw_body)
    return raw_body
