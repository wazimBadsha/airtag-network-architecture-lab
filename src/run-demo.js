import { randomBytes } from 'node:crypto';
import { createOwnerKeyPair, createRotatingLookupToken } from './crypto.js';
import { createLocationReport, readLocationReport } from './report.js';

const owner = createOwnerKeyPair();
const observerSecret = randomBytes(32);
const now = Date.now();
const token = createRotatingLookupToken(observerSecret, now);
const report = createLocationReport({ location: { latitude: 37.3349, longitude: -122.009 }, observedAt: new Date(now).toISOString(), accuracyMeters: 18 }, owner.publicKey);

console.log('Synthetic lookup token:', token);
console.log('Relay-visible envelope metadata:', { reportVersion: report.reportVersion, createdAt: report.createdAt, algorithm: report.envelope.algorithm, ciphertextBytes: Buffer.from(report.envelope.ciphertext, 'base64url').length });
console.log('Relay-visible plaintext location:', 'none');
console.log('Owner-decrypted synthetic observation:', readLocationReport(report, owner.privateKey));
console.log('Educational simulation only; this is not Apple Find My traffic.');
