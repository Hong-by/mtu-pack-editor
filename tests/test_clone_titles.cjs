const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const c = vm.createContext({compactObject: x => x});
vm.runInContext(fs.readFileSync('web/app-recipe.js','utf8'),c);
const keys = ['zhang_xingcai','zou_yuan','bian_huilan','lu_ji']
  .map(x => `3k_mtu_ceo_career_historical_lady_${x}`);
for (const key of keys) test(`clone explicitly grants source title: ${key}`,()=>{
  const source = {titleCeoKey:key};
  const fields = c.titleCeoRecipeFields(source, source, true);
  assert.equal(fields.titleCeoKey,key);
  assert.equal(fields.removableTitleCeoKeys.length,0);
});
test('different selected title retains source-title cleanup',()=>{
  const fields=c.titleCeoRecipeFields({titleCeoKey:keys[0]},{titleCeoKey:keys[1]},true);
  assert.equal(fields.titleCeoKey,keys[0]);
  assert.deepEqual(Array.from(fields.removableTitleCeoKeys),[keys[1]]);
});
test('existing character with unchanged title retains existing behavior',()=>{
  assert.equal(Object.keys(c.titleCeoRecipeFields({titleCeoKey:keys[0]},{titleCeoKey:keys[0]})).length,0);
});
test('missing title is not invented',()=>{
  assert.equal(Object.keys(c.titleCeoRecipeFields(null,{titleCeoKey:keys[0]},true)).length,0);
});
