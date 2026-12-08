const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
function setup(){
  const nodes=[{key:'a',skillKey:'one',position:{x:0,y:0},row:{points_on_creation:1}}, {key:'b',skillKey:'two',position:{x:1,y:0},row:{points_on_creation:0}}];
  const c=vm.createContext({state:{options:{skillTrees:{romance:[{key:'set',nodes}]}},skillTreeDrafts:{}},SKILL_TREE_EDITING_ENABLED:true});
  vm.runInContext(fs.readFileSync('web/app-skills.js','utf8'),c);
  vm.runInContext(fs.readFileSync('web/app-recipe.js','utf8'),c);
  c.slugify=value=>value;
  vm.runInContext("selectedSkillSetKey=()=> 'set'",c);
  return {c,nodes};
}
test('drag swaps effective skills, snapshot persists changes, swapping back removes overrides',()=>{
  const {c,nodes}=setup();
  assert.equal(c.swapSkillNodes('edit','a','b'),true);
  assert.deepEqual(JSON.parse(JSON.stringify(c.skillTreeSnapshot('edit').replacements)),{a:'two',b:'one'});
  const recipe={skillSetClones:[]};
  const set=c.skillSetCloneFromPayload(recipe,c.skillTreeSnapshot('edit'),'hero',1);
  assert.equal(set,'hby_skillset_romance_hero_1');
  assert.deepEqual(JSON.parse(JSON.stringify(recipe.skillSetClones[0].replacements)),[
    {nodeKey:'a',skillKey:'two'},{nodeKey:'b',skillKey:'one'},
  ]);
  assert.equal(nodes[0].row.points_on_creation,1);
  assert.equal(c.swapSkillNodes('edit','a','b'),true);
  assert.deepEqual(Object.keys(c.skillTreeSnapshot('edit').replacements),[]);
  c.skillTreeDraft('edit').replacements.a='custom';
  c.swapSkillNodes('edit','a','b');
  assert.equal(c.skillTreeDraft('edit').replacements.b,'custom');
});
test('stale trees, invalid nodes and same-node drops do not change state',()=>{
  const {c}=setup();
  assert.equal(c.swapSkillNodes('edit','a','b','old'),false);
  assert.equal(c.swapSkillNodes('edit','a','missing'),false);
  assert.equal(c.swapSkillNodes('edit','a','a'),false);
});
test('starting markers use actual creation points, never guessed coordinates',()=>{
  const {c,nodes}=setup();
  assert.equal(c.skillStartingPoints(nodes[0]),1);
  assert.equal(c.skillStartingPoints(nodes[1]),0);
  assert.equal(c.skillStartingPoints({row:{points_on_creation:'2'}}),2);
  assert.equal(c.skillStartingPoints({position:{x:0,y:0}}),0);
});
