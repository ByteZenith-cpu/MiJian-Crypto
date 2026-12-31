import { CipherSuite, HkdfSha256, Aes256Gcm } from '@hpke/core';
import { DhkemX25519HkdfSha256 } from '@hpke/dhkem-x25519';
import { scryptAsync } from '@noble/hashes/scrypt';

const encoder = new TextEncoder();
const decoder = new TextDecoder('utf-8', {fatal: true});
const suite = new CipherSuite({kem: new DhkemX25519HkdfSha256(), kdf: new HkdfSha256(), aead: new Aes256Gcm()});
const chunk = 1024 * 1024;
const max = 1_000_000_000;

function check(valid) {
  if (!valid) throw new Error('invalid');
}

async function bytes(file, start, count) {
  const value = new Uint8Array(await file.slice(start, start+count).arrayBuffer());
  check(value.length === count);
  return value;
}

export async function inspect(file) {
  const prefix = await bytes(file, 0, 24);
  const view = new DataView(prefix.buffer);
  const mode = String.fromCharCode(prefix[5]);
  const size = Number(view.getBigUint64(6));
  const nameSize = view.getUint16(22);
  check(decoder.decode(prefix.slice(0,5)) === 'MJF1.' && ['S','P'].includes(mode));
  check(file.size <= max && nameSize > 0 && nameSize <= 1024);
  const header = await bytes(file, 0, mode === 'S' ? 40 : 104);
  check(file.size === header.length + nameSize + size + 16 * (1+Math.ceil(size/chunk)));
  return {mode, size, nameSize, header};
}

async function identityKeys(file, password) {
  check(file && file.size <= 4194304 && file.size > 49);
  const data = await bytes(file, 0, file.size);
  check(decoder.decode(data.slice(0,5)) === 'MJB2.');
  const secret = await scryptAsync(encoder.encode(password), data.slice(5,21),
    {N:65536, r:8, p:2, dkLen:32, maxmem:128*1024*1024});
  try {
    const key = await crypto.subtle.importKey('raw',secret,'AES-GCM',false,['decrypt']);
    const plain = new Uint8Array(await crypto.subtle.decrypt({name:'AES-GCM',iv:data.slice(21,33),
        additionalData:data.slice(0,33)},key,data.slice(33)));
    try {
      const identity = JSON.parse(decoder.decode(plain));
      check(Array.isArray(identity.previous) && identity.previous.length <= 8);
      return [identity.current,...identity.previous].map(value => {
        const raw = Uint8Array.from(atob(value), c => c.charCodeAt(0));
        check(raw.length === 32);
        return raw;
      });
    } finally { plain.fill(0); }
  } finally { secret.fill(0); }
}

async function fileKey(info, password, identity) {
  if (info.mode === 'S') {
    const source = await crypto.subtle.importKey('raw', encoder.encode(password.normalize('NFC')), 'PBKDF2', false, ['deriveKey']);
    return crypto.subtle.deriveKey({name:'PBKDF2',salt:info.header.slice(24),iterations:600000,hash:'SHA-256'},
      source, {name:'AES-GCM',length:256},false,['decrypt']);
  }
  const keys = await identityKeys(identity, password);
  try {
    for (const raw of keys) {
      try {
        const recipientKey = await suite.kem.deserializePrivateKey(raw);
        const context = await suite.createRecipientContext({recipientKey,enc:info.header.slice(24,56),
            info:encoder.encode('MiJian/MJF1/file-key')});
        const key = new Uint8Array(await context.open(info.header.slice(56)));
        try { return await crypto.subtle.importKey('raw',key,'AES-GCM',false,['decrypt']); }
        finally { key.fill(0); }
      } catch { /* Try retained identities. */ }
    }
    throw new Error('recipient');
  } finally { keys.forEach(raw => raw.fill(0)); }
}

export async function decrypt(file, password, identity, write, progress, signal) {
  const info = await inspect(file);
  const key = await fileKey(info, password, identity);
  const aad = new Uint8Array(info.header.length+4);
  aad.set(info.header);
  const iv = new Uint8Array(12);
  iv.set(info.header.slice(14,22));
  let offset = info.header.length;
  async function record(index, size) {
    signal.throwIfAborted();
    new DataView(aad.buffer).setUint32(info.header.length,index);
    new DataView(iv.buffer).setUint32(8,index);
    const encrypted = await bytes(file,offset,size+16);
    offset += encrypted.length;
    return crypto.subtle.decrypt({name:'AES-GCM',iv,additionalData:aad},key,encrypted);
  }
  const name = decoder.decode(await record(0,info.nameSize));
  check(name && !/[<>:"/\\|?*\x00-\x1f]|[. ]$/.test(name));
  let done = 0;
  while (done < info.size) {
    const size = Math.min(chunk,info.size-done);
    const plain = await record(1+done/chunk,size);
    signal.throwIfAborted();
    await write(plain);
    done += size;
    progress(done/info.size);
  }
  signal.throwIfAborted();
  return name;
}
