import base64
import hashlib
import json
import logging
import time
from typing import Any, Dict, Optional
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from app.config import SPOT_LOCATION_SECRET_KEY

logger = logging.getLogger(__name__)

class LocationCryptoService:
    """
    Cryptographic service for secure on-wire location payloads.
    Uses authenticated AES-256-GCM encryption with 12-byte random nonce and SHA-256 key derivation.
    """

    @classmethod
    def _get_aes_gcm(cls) -> AESGCM:
        # Derive 32-byte (256-bit) AES key via SHA-256
        key = hashlib.sha256(SPOT_LOCATION_SECRET_KEY.encode("utf-8")).digest()
        return AESGCM(key)

    @classmethod
    def decrypt_location(cls, encrypted_b64: str) -> Optional[Dict[str, Any]]:
        """
        Decrypts a Base64-encoded AES-256-GCM encrypted location string.
        The envelope is composed of: [12-byte Nonce / IV] + [Ciphertext + 16-byte GCM Tag].
        """
        if not encrypted_b64 or not encrypted_b64.strip():
            return None

        try:
            raw_bytes = base64.b64decode(encrypted_b64.strip())
            # Minimum length: 12-byte IV + 16-byte GCM tag = 28 bytes
            if len(raw_bytes) < 28:
                logger.warning("Encrypted location payload is too short: %d bytes", len(raw_bytes))
                return None

            nonce = raw_bytes[:12]
            ciphertext_with_tag = raw_bytes[12:]

            aesgcm = cls._get_aes_gcm()
            decrypted_bytes = aesgcm.decrypt(nonce, ciphertext_with_tag, None)
            payload_str = decrypted_bytes.decode("utf-8")
            data = json.loads(payload_str)

            # Validate basic latitude and longitude
            lat = float(data.get("lat", data.get("latitude", 0.0)))
            lng = float(data.get("lng", data.get("longitude", 0.0)))
            locality = data.get("locality") or data.get("city") or ""
            accuracy = float(data.get("accuracy", data.get("accuracyMeters", 0.0)))
            timestamp = data.get("timestamp", data.get("timestampMs", 0))

            if abs(lat) > 90.0 or abs(lng) > 180.0:
                logger.warning("Decrypted coordinates out of valid range: lat=%f, lng=%f", lat, lng)
                return None

            return {
                "latitude": lat,
                "longitude": lng,
                "locality": locality.strip(),
                "accuracy": accuracy,
                "timestamp": timestamp,
                "decrypted_securely": True
            }
        except Exception as e:
            logger.error("Failed to decrypt location payload: %s", str(e))
            return None

    @classmethod
    def encrypt_location(
        cls,
        latitude: float,
        longitude: float,
        locality: str = "",
        accuracy: float = 0.0
    ) -> str:
        """
        Encrypts location dictionary into a Base64 string for testing or relaying.
        """
        import os
        payload = {
            "lat": latitude,
            "lng": longitude,
            "locality": locality,
            "accuracy": accuracy,
            "timestamp": int(time.time() * 1000)
        }
        json_bytes = json.dumps(payload).encode("utf-8")
        nonce = os.urandom(12)
        aesgcm = cls._get_aes_gcm()
        ciphertext = aesgcm.encrypt(nonce, json_bytes, None)
        envelope = nonce + ciphertext
        return base64.b64encode(envelope).decode("utf-8")
