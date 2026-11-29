import { createCipheriv, createDecipheriv, createHmac, generateKeyPairSync, privateDecrypt, publicEncrypt, randomBytes, constants } from 'node:crypto';

export const DEFAULT_ROTATION_WINDOW_MS = 15 * 60 * 1000;

export function createOwnerKeyPair() {
  return generateKeyPairSync('rsa', {
    modulusLength: 3072,
    publicKeyEncoding: { type: 'spki', format: 'pem' },
    privateKeyEncoding: { type: 'pkcs8', format: 'pem' }
  });
}

export function createRotatingLookupToken(secret, timestampMs, windowMs = DEFAULT_ROTATION_WINDOW_MS) {
  if (!Buffer.isBuffer(secret) || secret.length < 32) throw new TypeError('secret must be a Buffer containing at least 32 bytes');
  if (!Number.isSafeInteger(timestampMs) || timestampMs < 0) throw new TypeError('timestampMs must be a non-negative safe integer');
  if (!Number.isSafeInteger(windowMs) || windowMs < 1000) throw new TypeError('windowMs must be a safe integer of at least 1000 ms');
  const epoch = Math.floor(timestampMs / windowMs);
  return createHmac('sha256', secret).update('airtag-lab:lookup:v1:').update(String(epoch)).digest('base64url');
}

export function encryptForOwner(payload, ownerPublicKeyPem) {
  if (typeof ownerPublicKeyPem !== 'string' || !ownerPublicKeyPem) throw new TypeError('ownerPublicKeyPem is required');
  const plaintext = Buffer.from(JSON.stringify(payload), 'utf8');
  const contentKey = randomBytes(32);
  const nonce = randomBytes(12);
  const cipher = createCipheriv('aes-256-gcm', contentKey, nonce);
  const ciphertext = Buffer.concat([cipher.update(plaintext), cipher.final()]);
  const wrappedKey = publicEncrypt({ key: ownerPublicKeyPem, padding: constants.RSA_PKCS1_OAEP_PADDING, oaepHash: 'sha256' }, contentKey);
  return { version: 1, algorithm: 'A256GCM+RSA-OAEP-256', nonce: nonce.toString('base64url'), ciphertext: ciphertext.toString('base64url'), authTag: cipher.getAuthTag().toString('base64url'), wrappedKey: wrappedKey.toString('base64url') };
}

export function decryptForOwner(envelope, ownerPrivateKeyPem) {
  validateEnvelope(envelope);
  if (typeof ownerPrivateKeyPem !== 'string' || !ownerPrivateKeyPem) throw new TypeError('ownerPrivateKeyPem is required');
  const contentKey = privateDecrypt({ key: ownerPrivateKeyPem, padding: constants.RSA_PKCS1_OAEP_PADDING, oaepHash: 'sha256' }, Buffer.from(envelope.wrappedKey, 'base64url'));
  if (contentKey.length !== 32) throw new Error('invalid content key length');
  const decipher = createDecipheriv('aes-256-gcm', contentKey, Buffer.from(envelope.nonce, 'base64url'));
  decipher.setAuthTag(Buffer.from(envelope.authTag, 'base64url'));
  const plaintext = Buffer.concat([decipher.update(Buffer.from(envelope.ciphertext, 'base64url')), decipher.final()]);
  return JSON.parse(plaintext.toString('utf8'));
}

function validateEnvelope(envelope) {
  if (!envelope || typeof envelope !== 'object' || Array.isArray(envelope)) throw new TypeError('envelope must be an object');
  if (envelope.version !== 1 || envelope.algorithm !== 'A256GCM+RSA-OAEP-256') throw new TypeError('unsupported envelope version or algorithm');
  for (const field of ['nonce', 'ciphertext', 'authTag', 'wrappedKey']) {
    if (typeof envelope[field] !== 'string' || !envelope[field]) throw new TypeError('invalid envelope field: ' + field);
  }
  if (Buffer.from(envelope.nonce, 'base64url').length !== 12 || Buffer.from(envelope.authTag, 'base64url').length !== 16) throw new TypeError('invalid nonce or authentication tag length');
}
