import { decryptForOwner, encryptForOwner } from './crypto.js';

export function createLocationReport({ location, observedAt, accuracyMeters }, ownerPublicKeyPem) {
  if (!location || typeof location !== 'object') throw new TypeError('location is required');
  if (!Number.isFinite(location.latitude) || location.latitude < -90 || location.latitude > 90) throw new RangeError('latitude must be between -90 and 90');
  if (!Number.isFinite(location.longitude) || location.longitude < -180 || location.longitude > 180) throw new RangeError('longitude must be between -180 and 180');
  if (typeof observedAt !== 'string' || Number.isNaN(Date.parse(observedAt))) throw new TypeError('observedAt must be a valid date string');
  if (!Number.isFinite(accuracyMeters) || accuracyMeters < 0 || accuracyMeters > 100000) throw new RangeError('accuracyMeters must be between 0 and 100000');
  const payload = { schemaVersion: 1, location: { latitude: location.latitude, longitude: location.longitude }, observedAt: new Date(observedAt).toISOString(), accuracyMeters };
  return { reportVersion: 1, createdAt: new Date().toISOString(), envelope: encryptForOwner(payload, ownerPublicKeyPem) };
}

export function readLocationReport(report, ownerPrivateKeyPem) {
  if (!report || typeof report !== 'object' || report.reportVersion !== 1) throw new TypeError('unsupported report');
  return decryptForOwner(report.envelope, ownerPrivateKeyPem);
}
