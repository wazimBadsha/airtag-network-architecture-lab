import test from 'node:test';
import assert from 'node:assert/strict';
import { randomBytes } from 'node:crypto';
import { createOwnerKeyPair, createRotatingLookupToken, decryptForOwner, encryptForOwner } from '../src/crypto.js';
import { createLocationReport, readLocationReport } from '../src/report.js';

const owner = createOwnerKeyPair();

test('owner decrypts synthetic location report', () => {
  const report = createLocationReport({ location: { latitude: 12.9716, longitude: 77.5946 }, observedAt: '2026-11-29T07:00:00.000Z', accuracyMeters: 12 }, owner.publicKey);
  const result = readLocationReport(report, owner.privateKey);
  assert.deepEqual(result.location, { latitude: 12.9716, longitude: 77.5946 });
  assert.equal(result.accuracyMeters, 12);
});

test('relay envelope does not expose plaintext coordinates', () => {
  const report = createLocationReport({ location: { latitude: 1, longitude: 2 }, observedAt: '2026-11-29T07:00:00Z', accuracyMeters: 5 }, owner.publicKey);
  assert.equal(Object.hasOwn(report, 'location'), false);
  assert.equal(JSON.stringify(report).includes('latitude'), false);
});

test('authenticated encryption rejects modified ciphertext', () => {
  const envelope = encryptForOwner({ value: 'original' }, owner.publicKey);
  const bytes = Buffer.from(envelope.ciphertext, 'base64url');
  bytes[0] ^= 1;
  envelope.ciphertext = bytes.toString('base64url');
  assert.throws(() => decryptForOwner(envelope, owner.privateKey));
});

test('wrong owner key cannot decrypt', () => {
  const other = createOwnerKeyPair();
  const envelope = encryptForOwner({ value: 'secret' }, owner.publicKey);
  assert.throws(() => decryptForOwner(envelope, other.privateKey));
});

test('lookup token changes at configured rotation boundary', () => {
  const secret = randomBytes(32);
  const period = 900000;
  assert.equal(createRotatingLookupToken(secret, 1, period), createRotatingLookupToken(secret, period - 1, period));
  assert.notEqual(createRotatingLookupToken(secret, 1, period), createRotatingLookupToken(secret, period, period));
});

test('invalid coordinates and weak secrets are rejected', () => {
  assert.throws(() => createLocationReport({ location: { latitude: 91, longitude: 0 }, observedAt: '2026-11-29T07:00:00Z', accuracyMeters: 1 }, owner.publicKey), /latitude/);
  assert.throws(() => createRotatingLookupToken(Buffer.alloc(8), Date.now()), /32 bytes/);
});

test('malformed envelope is rejected', () => {
  assert.throws(() => decryptForOwner({ version: 1 }, owner.privateKey), /unsupported envelope/);
});
