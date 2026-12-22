// Copy a supported earlier workbook into a NEW private file. Source remains authoritative.
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {createRequire} from 'node:module';
import path from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
const requireBundled=createRequire(path.resolve(path.dirname(process.execPath),'..','runtime.mjs'));
const {FileBlob, SpreadsheetFile}=await import(pathToFileURL(requireBundled.resolve('@oai/artifact-tool')).href);
const [src, dest]=process.argv.slice(2);
if(!src || !dest || path.extname(dest).toLowerCase()!=='.xlsx')
  throw Error('Provide a source workbook and a new private .xlsx filename.');
const install=await fs.realpath(fileURLToPath(new URL('..',import.meta.url)));
const parent=await fs.realpath(path.dirname(dest));
const target=path.join(parent,path.basename(dest));
for(let p=parent;;p=path.dirname(p)){
  if(p===install || await fs.lstat(path.join(p,'.git')).catch(e=>{if(e.code!=='ENOENT')throw e;}))
    throw Error('Use a private destination outside Git and the installed skill.');
  if(p===path.dirname(p)) break;
}
if(await fs.lstat(target).catch(e=>{if(e.code!=='ENOENT')throw e;})) throw Error('Destination exists.');
const load=async f=>SpreadsheetFile.importXlsx(await FileBlob.load(f));
const original=await fs.readFile(src);
const old=await load(src);
const fresh=await load(path.join(install,'assets','tracker.xlsx'));
const has=n=>old.worksheets.items.some(s=>s.name===n);
const legacy=has('Work search');
function rows(name,required) {
  if(!has(name))throw Error('Missing '+name);
  const sheet=old.worksheets.getItem(name);
  const region=sheet.getUsedRange(true);
  const [headers,...values]=region.values;
  const formulas=region.formulas;
  for (const col of required) if(!headers.includes(col))throw Error('Unknown '+name+' layout. Missing '+col);
  return values.map((row,i)=>{
    const data={};
    headers.forEach((label,j)=>{
      const link=/^=HYPERLINK\("([^"]+)"/i.exec(formulas[i+1][j]||'');
      data[label]=link?link[1]:row[j];
    });
    return data;
  }).filter(row=>Object.entries(row).some(([k,v])=>!['Count status','Count once'].includes(k)&&v!=null&&v!==''));
}
const oldActivity=rows('Activity',legacy?['Company','Date','Event']:['Date','Employer','Action ID','Action','Details','Evidence']);
const tables={};
const alias=(row,map)=>({...row,...Object.fromEntries(Object.entries(map).map(([k,v])=>[k,row[v]]))});
const join=(...xs)=>xs.filter(x=>x!=null && x!=='').join(' | ');
if(legacy){
  // Preserve the original application timeline as context, never as a second work-search event.
  const timeline=oldActivity.map((r,i)=>({Date:r.Date,Employer:r.Company,Role:r.Role,Action:'Admin',
    Details:join(r.Event,r.Details),Evidence:join(r.Source,r.Materials),'Action ID':'timeline-'+(i+1),Completion:'Excluded'}));
  const log=rows('Work search',['Classification','Activity or details','Position','Method','Outcome','Posting ID','Evidence']);
  tables.Activity=[...timeline,...log.map((r,i)=>{
    const direct=r.Classification==='Direct contact';
    const action=direct?(/recruiter/i.test(r.Method)?'Interview':/application/i.test(r.Method)?'Application':'Job inquiry'):'Other search';
    return {...alias(r,{Role:'Position',Details:'Activity or details',Contact:'Contact person',
      'Business phone':'Phone','Business address':'Address'}),Action:action,'Action ID':'search-'+(i+1),
      Completion:r.Classification==='Excluded'?'Excluded':'Review','Contact type':direct?'Direct':'Review'};
  })];
  tables.Opportunities=rows('Opportunities',['Company','Role','Stage','Job post']).map(r=>({
    ...alias(r,{Employer:'Company','Applied on':'Applied',Location:'Location and schedule','Source URL':'Job post'}),
    'Pay and terms':join(r['Pay low (USD)'],r['Pay high (USD)']),Notes:join(r.Notes,r.Contact,r['Résumé']),
    Stage:({'Draft review':'Draft','On hold':'Hold'})[r.Stage]||r.Stage}));
  tables.Leads=rows('Leads',['Company','Status','Position','Posting ID']).map(r=>({
    ...alias(r,{Employer:'Company',Role:'Position',Decision:'Status',Location:'Posted location',
      'Source URL':'Posting',Pay:'Posted pay example','Checked on':'Last seen'}),
    Questions:join(r['What to check'],r['My notes'])}));
  tables.Network=rows('Network',['Name','Company','Contact preference']).map(r=>({
    ...r,Employer:r.Company,Source:join(r.Source,r.LinkedIn),Notes:join(r.Context,r.Position,r['Hiring role'])}));
  tables.Outreach=rows('Outreach',['Company','Recipient','Message draft','Status']).map(r=>({
    ...alias(r,{Employer:'Company',Role:'Position','Draft or reference':'Message draft'}),
    Status:r['Review decision']==='Declined'?'Hold':r.Status,
    Notes:join(r['Review notes'],r.Destination,r['Posting ID'],r.Response,r.Attachments)}));
}else{
  tables.Activity=oldActivity.map(r=>({...r,Completion:r.Completion||'Review','Contact type':r['Contact type']||'Review'}));
  for(const name of ['Opportunities','Leads','Network','Outreach']){
    const head=fresh.worksheets.getItem(name).tables.items[0].address;
    tables[name]=rows(name,fresh.worksheets.getItem(name).getRange(head).values[0]);
  }
}
const literal=x=>x==null||x===''?null:typeof x==='string'&&/^[=+\-@]/.test(x)?"'"+x:x;
const expected={};
for(const [name,records] of Object.entries(tables)){
  if(!records.length)continue;
  if(records.length>5000)throw Error('Extend the template first. Limit is 5000 records per sheet.');
  const sheet=fresh.worksheets.getItem(name);
  const table=sheet.tables.items[0];
  const header=sheet.getRange(table.address).values[0].filter(k=>k!=='Count once');
  const values=records.map(r=>header.map(k=>literal(r[k])));
  const range=sheet.getRangeByIndexes(1,0,records.length,header.length);
  if(values.length>1)table.rows.add(null,values.slice(1));
  range.values=values;
  expected[name]=values;
}
fresh.recalculate();
const scratch=await fs.mkdtemp(path.join(parent,'.verify-'));
try {
  const staged=path.join(scratch,'copy.xlsx');
  await(await SpreadsheetFile.exportXlsx(fresh)).save(staged);
  const saved=await load(staged);
  for(const [name,values] of Object.entries(expected)){
    const sheet=saved.worksheets.getItem(name);
    const actual=sheet.getRangeByIndexes(1,0,values.length,values[0].length).values;
    if(actual.some((row,i)=>row.some((val,j)=>val!==values[i][j] && !(val===''&&values[i][j]==null))))
      throw Error('Value verification failed for '+name);
    assert.equal(sheet.getRange(sheet.tables.items[0].address).values.length,values.length+1);
  }
  if(!original.equals(await fs.readFile(src)))throw Error('Source changed during verification.');
  await fs.copyFile(staged,target,fs.constants.COPYFILE_EXCL);
  if(!(await fs.readFile(staged)).equals(await fs.readFile(target)))throw Error('Copy did not verify.');
  console.log(JSON.stringify({schema:legacy?'combined-v1':'portable',
    sourceActivityRows:oldActivity.length,sourceSearchRows:legacy?tables.Activity.length-oldActivity.length:0,
    verifiedRows:
    Object.fromEntries(Object.entries(tables).map(([k,v])=>[k,v.length])),
    note:'Check imported events and evidence. Keep the original for supplemental fields and benefit history.'}));
}finally{
  for(const file of ['copy.xlsx','copy.xlsx.inspect.ndjson']) {
    await fs.unlink(path.join(scratch,file)).catch(e=>{if(e.code!=='ENOENT')throw e;});
  }
  await fs.rmdir(scratch);
}
