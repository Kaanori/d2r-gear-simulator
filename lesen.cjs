// Only the selected copy, passed on stdin. No server and no access to the save directory.
const fs=require('node:fs');
const parser=require('./parser.cjs');
const {readConstantData}=require('@d2runewizard/d2s/lib/data/parser');
const {BitReader}=require('@d2runewizard/d2s/lib/binary/bitreader');
const {readHeader,readHeaderData}=require('@d2runewizard/d2s/lib/d2/header');
const {readSkills}=require('@d2runewizard/d2s/lib/d2/skills');
const {readAttributes}=require('@d2runewizard/d2s/lib/d2/attributes');
const {enhanceItems}=require('@d2runewizard/d2s/lib/d2/attribute_enhancer');

async function load(){
  const input=JSON.parse(fs.readFileSync(0,'utf8'));
  const data=Buffer.from(input.save,'base64');
  if(data.length<335 || data.readUInt32LE(0)!==0xaa55aa55 || data.readUInt32LE(4)!==105)
    throw Error(input.german ? 'Nur D2R-Spielstandversion 105 unterstützt.' : 'Only D2R save version 105 is supported.');
  let sum=0;
  for(let i=0;i<data.length;i++)
    sum=(((sum<<1)|(sum>>>31))+(i>=12 && i<16 ? 0 : data[i]))>>>0;
  if(data.readUInt32LE(8)!==data.length || data.readUInt32LE(12)!==sum)
    throw Error(input.german ? 'Spielstand ist unvollständig.' : 'The save is incomplete.');
  const raw=input.tables;
  const classes={Amazon:'ama',Sorceress:'sor',Necromancer:'nec',Paladin:'pal',Barbarian:'bar',Druid:'dru',Assassin:'ass',Warlock:'war'};
  raw['playerclass.txt']=['Player Class\tCode',...raw['charstats.txt'].split(/\r?\n/).slice(1).map(row=>{
    const name=row.split('\t')[0];
    return name+'\t'+(classes[name]||'');
  })].join('\n');
  for(const key of ['magicprefix.txt','magicsuffix.txt']) raw[key]=raw[key].replace(/^name\t/,'Name\t');
  const c=readConstantData(raw);
  const r=new BitReader(data), p={items:[]};
  await readHeader(p,r);
  await readHeaderData(p,r,c);
  await readAttributes(p,r,c);
  await readSkills(p,r,c);
  if(r.ReadString(2)!=='JM') throw Error(input.german ? 'Ausrüstung fehlt' : 'Equipment is missing.');
  const count=r.ReadUInt16();
  if(count>1500) throw Error(input.german ? 'Unplausible Gegenstandszahl' : 'Invalid item count.');
  for(let n=0;n<count;n++){
    const item=await parser.readItem(r,105,c,{});
    if(item.location_id===1 && item.equipped_id<=10) p.items.push(item);
  }
  if(r.ReadString(2)!=='JM') throw Error(input.german ? 'Gegenstandsliste unvollständig' : 'The item list is incomplete.');
  await enhanceItems(p.items,c,p.header.level,{});
  return {name:p.header.name,kind:data[24],level:p.header.level,attrs:p.attributes,
    points:p.skills.map(s=>s.points),items:p.items.map(i=>({
      slot:i.equipped_id,base:i.type,quality:i.quality,identified:i.identified,
      name:i.unique_name||i.set_name||[i.rare_name,i.rare_name2].filter(Boolean).join(' ')||i.type_name,
      set:i.set_id,unique:i.unique_id,word:!!i.given_runeword,
      sockets:(i.socketed_items||[]).map(x=>x.type),
      mods:(i.combined_magic_attributes||i.magic_attributes||[]).map(a=>[a.id,a.values]),
      lines:(i.displayed_combined_magic_attributes||i.displayed_magic_attributes||[]).map(a=>a.description).filter(Boolean)
    }))};
}
load().then(p=>process.stdout.write(JSON.stringify(p))).catch(e=>{console.error(e.message);process.exitCode=1});
