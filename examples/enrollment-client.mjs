function binary(value, minimum, maximum, field) {
  if (Object.prototype.toString.call(value) !== '[object ArrayBuffer]') {
    throw new TypeError(`${field} must be an ArrayBuffer`);
  }
  const bytes = new Uint8Array(value);
  if (bytes.length < minimum || bytes.length > maximum) {
    throw new RangeError(`${field} has an unsupported byte length`);
  }
  let text = '';
  for (const byte of bytes) text += String.fromCharCode(byte);
  return btoa(text).replaceAll('+', '-').replaceAll('/', '_').replace(/=+$/, '');
}

function credentialRecord(credential, response, maximum) {
  if (!credential || credential.type !== 'public-key') {
    throw new TypeError('A public-key credential is required');
  }
  const rawId = binary(credential.rawId, 16, 255, 'rawId');
  if (credential.id !== rawId) {
    throw new TypeError('Credential id does not match its raw bytes');
  }
  if (typeof credential.getClientExtensionResults !== 'function') {
    throw new TypeError('Credential extension results are required');
  }
  const extensions = credential.getClientExtensionResults();
  if (!extensions || typeof extensions !== 'object' || Array.isArray(extensions)
      || Reflect.ownKeys(extensions).length !== 0) {
    throw new TypeError('Extensions are unsupported by this verifier profile');
  }
  const text = JSON.stringify({
    id: rawId,
    rawId,
    type: 'public-key',
    response,
    clientExtensionResults: {},
  });
  if (new TextEncoder().encode(text).length > maximum) {
    throw new RangeError('Credential response exceeds the verifier limit');
  }
  return text;
}

export function serializeCreation(credential) {
  const response = credential?.response;
  if (!response) throw new TypeError('Creation response is required');
  return credentialRecord(credential, {
    clientDataJSON: binary(response.clientDataJSON, 1, 1024, 'clientDataJSON'),
    attestationObject: binary(response.attestationObject, 1, 1024, 'attestationObject'),
  }, 8192);
}

export function serializeConfirmation(credential) {
  const response = credential?.response;
  if (!response) throw new TypeError('Confirmation response is required');
  return credentialRecord(credential, {
    clientDataJSON: binary(response.clientDataJSON, 1, 1024, 'clientDataJSON'),
    authenticatorData: binary(response.authenticatorData, 37, 37, 'authenticatorData'),
    signature: binary(response.signature, 8, 72, 'signature'),
    userHandle: binary(response.userHandle, 1, 64, 'userHandle'),
  }, 4096);
}
