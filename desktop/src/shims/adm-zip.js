const { unzipSync } = require('fflate');
module.exports = class AdmZip {
  constructor(path) {
    this.files = unzipSync(new Uint8Array(require('fs').readFileSync(path)));
  }
  getEntry(name) {
    const d = this.files[name];
    return d ? { getData: () => Buffer.from(d) } : null;
  }
};
