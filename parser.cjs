// The item parser with two rules corrected that break on real saves. Behind the bonuses of a unique or set item stands where
// and when it was found (monster 16 bits, time 32 bits, then 4 bits).
// 1. That block is there when bit 28 of the item's flags is set. The package looks for it on unidentified items only.
// 2. When the first of the 4 bits is set, 64 more bits follow it. The package does not know them. Measured on eight items
//    whose next item starts 69 to 76 bits after the time: 1 + 64 + 3, the shared-stash bit, then up to 7 bits of padding.
// The package on disk stays as it is: the change is made while it is loaded, and a different package is refused.
const fs = require('node:fs');
const path = require('node:path');
const Module = require('node:module');

const file = require.resolve('@d2runewizard/d2s/lib/d2/items');
const CHANGES = [
  ['if (!item.identified && (item.quality === Quality.Unique || item.quality === Quality.Set)) {', 'if (item._unknown_data.b27_31[1]) {'],
  ['reader.SkipBits(4);\n        }\n        item._unknown_data.chest_stackable', 'if (reader.ReadBit()) reader.SkipBits(64);\n            reader.SkipBits(3);\n        }\n        item._unknown_data.chest_stackable'],
];

let source = fs.readFileSync(file, 'utf8').replace(/\r\n/g, '\n');
for (const [rule, corrected] of CHANGES) {
  if (source.split(rule).length !== 2) throw Error('Unexpected version of @d2runewizard/d2s: a rule to correct is not in '+file);
  source = source.replace(rule, () => corrected);
}
const items = new Module(file, module);
items.filename = file;
items.paths = Module._nodeModulePaths(path.dirname(file));
items._compile(source, file);
items.loaded = true;
require.cache[file] = items;

module.exports = items.exports;
