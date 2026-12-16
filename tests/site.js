// Compare actual WebAssembly output with the checked-in native results.
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const context=vm.createContext({WebAssembly, Uint8Array});
for(const file of ["flow","linker","viewer"])
  vm.runInContext(fs.readFileSync("docs/"+file+".js","utf8"),context);
const {rows}=vm.runInContext("FLOW",context);
const bytes=Buffer.from(vm.runInContext("LINKER_WASM",context),"base64");
const link=context.createLinker(bytes);
for(const [i,m] of [0,2,5].entries()){
  const ids=link(rows,.06,m);
  assert.equal(new Set(ids.flat()).size,[63,62,60][i]);
  rows.forEach((row,t)=>row.forEach((p,j)=>assert.equal(ids[t][j],p[3+i])));
}
function selected(m,r){
  const ids=link(rows,r,m);
  return [75,79].map(t=>ids[t][rows[t].findIndex(p=>p[2]===43)]);
}
assert.deepEqual(selected(3,.06),[48,48]);
assert.deepEqual(selected(0,.06),[48,60]);
assert.notEqual(...selected(5,.02));
for(const r of [.01,.046,.09]){
  for(const ids of link(rows,r,6))assert.equal(new Set(ids).size,ids.length);
}
assert.throws(()=>link(rows,0,0));
assert.throws(()=>link([Array(257).fill([0,0])],1,0));
console.log("Native and browser IDs match on 32,370 detections across three runs.");
