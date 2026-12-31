import { inspect, decrypt } from './codec.mjs';

const byId = id => document.getElementById(id);
const say = (zh,en) => document.documentElement.lang.startsWith('zh') ? zh : en;
const status = message => { byId('status').textContent = message; };
const input = byId('file');
const identity = byId('identity');
const phrase = byId('phrase');
const submit = byId('run');
const cancel = byId('cancel');
let operation, info, download;

function clearResult() {
  if (download) URL.revokeObjectURL(download);
  download = null;
  byId('result').hidden = true;
  byId('result').removeAttribute('href');
  byId('progress').value = 0;
}

input.onchange = async () => {
  clearResult();
  info = undefined;
  phrase.value = identity.value = '';
  submit.disabled = true;
  const file = input.files[0];
  byId('credentials').hidden = true;
  if (!file) return;
  try {
    const header = await inspect(file);
    if (input.files[0] !== file) return;
    info = header;
    byId('credentials').hidden = false;
    byId('keyfile').hidden = info.mode !== 'P';
    byId('personal').hidden = info.mode !== 'S';
    status('');
    submit.disabled = false;
  } catch {
    byId('credentials').hidden = true;
    status(say('请选择完整的密笺 .mjf 文件。','Choose a complete MiJian .mjf file.'));
  }
};

cancel.onclick = () => operation?.abort();
window.addEventListener('pagehide', () => { operation?.abort(); clearResult(); phrase.value = ''; });
submit.onclick = async () => {
  if (!info || operation) return;
  const file = input.files[0];
  const key = identity.files[0];
  if (info.mode === 'P' && !key) return status(say('请选择自己的加密 .mjb 密钥文件。','Choose your encrypted .mjb key file.'));
  if (!phrase.value) return status(say('请输入口令。','Enter the passphrase.'));
  const password = phrase.value;
  phrase.value = '';
  clearResult();
  operation = new AbortController();
  input.disabled = identity.disabled = phrase.disabled = submit.disabled = true;
  cancel.hidden = false;
  const parts = [];
  let stream;
  try {
    if (file.size > 128*1024*1024 && window.showSaveFilePicker) {
      const handle = await window.showSaveFilePicker({suggestedName:'MiJian-decrypted.bin'});
      stream = await handle.createWritable();
    } else if (file.size > 128*1024*1024) {
      return status(say('大文件请用电脑端 Edge、Chrome 或密笺客户端打开。','For large files, use desktop Edge, Chrome or MiJian.'));
    }
    status(say('正在本机解密…','Decrypting locally…'));
    const name = await decrypt(file,password,key,part => stream ? stream.write(part) : parts.push(part),
      value => { byId('progress').value = value; },operation.signal);
    if (stream) {
      await stream.close();
      status(say('已保存。原文件名为 ','Saved. Original name: ')+name);
    } else {
      download = URL.createObjectURL(new Blob(parts,{type:'application/octet-stream'}));
      const result = byId('result');
      result.href = download;
      result.download = name;
      result.hidden = false;
      status(say('已通过校验。请保存文件。','Verified. Save your file.'));
    }
    byId('progress').value = 1;
  } catch (err) {
    if (stream) await stream.abort().catch(()=>{});
    status(err.name==='AbortError' ? say('已取消。','Cancelled.') :
      say('无法解密，请检查口令、密钥文件和密文是否完整。','Check the passphrase, identity file and ciphertext.'));
  } finally {
    input.disabled = identity.disabled = phrase.disabled = submit.disabled = false;
    cancel.hidden = true;
    operation = undefined;
  }
};
