/**
 * DispatchOne Enterprise Security Encryption Layer
 * Standard: AES-256-GCM (Authenticated Encryption with Associated Data)
 * Native Web Crypto API (Zero external dependencies, Hardware-accelerated)
 */

const ENTERPRISE_SECRET = 'DISPATCHONE_AES256_SECURE_KEY_2026'

let cachedCryptoKey = null

/**
 * Derives a 256-bit AES-GCM CryptoKey from the enterprise secret using SHA-256
 */
async function getCryptoKey() {
  if (cachedCryptoKey) return cachedCryptoKey

  if (!window.crypto || !window.crypto.subtle) {
    console.warn('[Security] Web Crypto API not available in current context.')
    return null
  }

  const enc = new TextEncoder()
  const keyMaterial = enc.encode(ENTERPRISE_SECRET)
  const hash = await window.crypto.subtle.digest('SHA-256', keyMaterial)

  cachedCryptoKey = await window.crypto.subtle.importKey(
    'raw',
    hash,
    { name: 'AES-GCM' },
    false,
    ['encrypt', 'decrypt']
  )

  return cachedCryptoKey
}

/**
 * Convert ArrayBuffer or Uint8Array to Base64 string
 */
function bufferToBase64(buffer) {
  let binary = ''
  const bytes = new Uint8Array(buffer)
  const len = bytes.byteLength
  for (let i = 0; i < len; i++) {
    binary += String.fromCharCode(bytes[i])
  }
  return window.btoa(binary)
}

/**
 * Convert Base64 string to Uint8Array
 */
function base64ToBuffer(base64) {
  const binary = window.atob(base64)
  const len = binary.length
  const bytes = new Uint8Array(len)
  for (let i = 0; i < len; i++) {
    bytes[i] = binary.charCodeAt(i)
  }
  return bytes
}

/**
 * Encrypt a JavaScript object or string using AES-256-GCM
 * Returns an envelope: { encrypted: true, iv: base64, ciphertext: base64, timestamp: number }
 */
export async function encryptPayload(data) {
  try {
    const key = await getCryptoKey()
    if (!key) {
      // Fallback if subtle crypto is not available
      return data
    }

    const enc = new TextEncoder()
    const payloadStr = typeof data === 'string' ? data : JSON.stringify({
      data,
      timestamp: Date.now(),
      nonce: Math.random().toString(36).substring(2, 15)
    })

    // 12-byte random IV as recommended by NIST for AES-GCM
    const iv = window.crypto.getRandomValues(new Uint8Array(12))

    const ciphertextBuffer = await window.crypto.subtle.encrypt(
      {
        name: 'AES-GCM',
        iv: iv,
        tagLength: 128
      },
      key,
      enc.encode(payloadStr)
    )

    return {
      encrypted: true,
      iv: bufferToBase64(iv),
      ciphertext: bufferToBase64(ciphertextBuffer),
      timestamp: Date.now()
    }
  } catch (err) {
    console.error('[Security] Encryption failed:', err)
    return data
  }
}

/**
 * Decrypt an AES-256-GCM envelope
 */
export async function decryptPayload(ivBase64, ciphertextBase64) {
  try {
    const key = await getCryptoKey()
    if (!key) return null

    const iv = base64ToBuffer(ivBase64)
    const ciphertext = base64ToBuffer(ciphertextBase64)

    const decryptedBuffer = await window.crypto.subtle.decrypt(
      {
        name: 'AES-GCM',
        iv: iv,
        tagLength: 128
      },
      key,
      ciphertext
    )

    const dec = new TextDecoder()
    const jsonStr = dec.decode(decryptedBuffer)
    return JSON.parse(jsonStr)
  } catch (err) {
    console.error('[Security] Decryption failed:', err)
    return null
  }
}
