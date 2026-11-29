import assert from 'node:assert/strict';
import test from 'node:test';
import { serializeCreation, serializeConfirmation } from '../examples/enrollment-client.mjs';

function bytes(values) {
  return Uint8Array.from(values).buffer;
}

function credential(response) {
  const rawId = bytes(Array.from({ length: 16 }, (_, i) => i));
  return {
    id: Buffer.from(rawId).toString('base64url'),
    rawId,
    type: 'public-key',
    response,
    authenticatorAttachment: 'platform',
    getClientExtensionResults: () => ({}),
  };
}

test('creation strips only outer metadata and preserves opaque signed bytes', () => {
  const clientData = new TextEncoder().encode(
    '{"origin":"https://example.invalid","crossOrigin":false,"type":"webauthn.create"}'
  ).buffer;
  const attestation = bytes([0, 255, 17, 128]);
  const input = credential({
    clientDataJSON: clientData,
    attestationObject: attestation,
    transports: ['usb'],
    publicKeyAlgorithm: -7,
    authenticatorData: bytes([1, 2]),
  });
  const savedText = serializeCreation(input);
  const record = JSON.parse(savedText);
  assert.deepEqual(Object.keys(record.response), ['clientDataJSON', 'attestationObject']);
  assert.equal(Buffer.from(record.response.clientDataJSON, 'base64url').compare(Buffer.from(clientData)), 0);
  assert.equal(Buffer.from(record.response.attestationObject, 'base64url').compare(Buffer.from(attestation)), 0);
  assert.equal(record.authenticatorAttachment, undefined);
  assert.equal(savedText, serializeCreation(input));
  assert.equal(input.response.publicKeyAlgorithm, -7);
});

test('confirmation preserves signature and handle without interpreting client data', () => {
  const client = bytes([123, 34, 255, 34, 125]);
  const signature = bytes(Array.from({ length: 72 }, (_, i) => i));
  const handle = bytes([0, 255, 128]);
  const record = JSON.parse(serializeConfirmation(credential({
    clientDataJSON: client,
    authenticatorData: bytes(new Array(37).fill(5)),
    signature,
    userHandle: handle,
    transports: ['internal'],
  })));
  for (const [name, original] of Object.entries({ clientDataJSON: client, signature, userHandle: handle })) {
    assert.equal(Buffer.from(record.response[name], 'base64url').compare(Buffer.from(original)), 0);
  }
  assert.equal(record.response.transports, undefined);
});

test('unsupported extensions, mismatched IDs and missing discoverable handles fail explicitly', () => {
  const input = credential({
    clientDataJSON: bytes([1]),
    attestationObject: bytes([2]),
    authenticatorData: bytes(new Array(37).fill(5)),
    signature: bytes(new Array(8).fill(1)),
    userHandle: bytes([3]),
  });
  assert.throws(() => serializeCreation({ ...input, getClientExtensionResults: () => ({ credProps: {} }) }), /Extensions/);
  assert.throws(() => serializeCreation({ ...input, id: 'different' }), /does not match/);
  assert.throws(() => serializeConfirmation({ ...input, response: { ...input.response, userHandle: null } }), /ArrayBuffer/);
  assert.throws(() => serializeConfirmation({ ...input, response: { ...input.response, authenticatorData: bytes([1]) } }), /byte length/);
});
