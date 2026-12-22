// Optional maintainer build with the Codex spreadsheet runtime. Users get both templates.
import { Workbook, SpreadsheetFile, FileBlob } from '@oai/artifact-tool';
import fs from 'node:fs/promises';
import assert from 'node:assert/strict';
const dir = process.argv[2] || 'dist';
await fs.mkdir(dir, { recursive: true });
const navy = '#15314B', teal = '#006B63', slate = '#335068';
const letter = i => String.fromCharCode(65+i);
const font = (color, size=11, bold=false) => ({name:'Calibri',color,size,bold});
const core = [
 ['Opportunities','Employer|Role|Stage|Next step|Follow-up|Applied on|Location|Posting ID|Source URL|Pay and terms|Notes',
  [195,245,155,275,145,145,200,180,280,230,320], 'EF',
  {C:'Shortlist|Draft|Applied|Screen|Interview|Offer|Accepted|Declined|Rejected|Withdrawn|Closed|Hold'}],
 ['Activity','Date|Employer|Role|Action|Details|Method|Outcome|Location|Posting ID|Contact|Evidence|Action ID',
  [145,190,215,175,340,140,210,190,190,200,235,160], 'A',
  {D:'Application|Interview|Job inquiry|Resume update|Listing review|Networking|Workshop|Other search|Draft|Follow-up|Admin|Status change'}],
 ['Leads','Employer|Role|Decision|Location|Why it fits|Questions|Pay|Posting ID|Source URL|Checked on',
  [190,255,145,210,280,290,150,175,270,140], 'J',
  {C:'New|Shortlist|Passed|Hold|Applied|Closed'}],
 ['Network','Name|Employer|Relationship|Contact preference|Source|Last contact|Notes',
  [190,190,235,210,250,155,320], 'F',
  {D:'Review|Hold|Do not contact'}],
 ['Outreach','Employer|Role|Recipient|Channel|Status|Sent on|Follow-up|Subject|Draft or reference|Notes',
  [185,225,185,130,140,140,140,230,350,255], 'FG',
  {E:'Draft|Hold|Sent|Replied|Closed|Do not contact'}],
];
const companion = [
 ['UI weeks','Sunday|Saturday|Activities|Direct contacts|To verify|Income check|Claim status|Filed on|Evidence or next step',
  [145,145,120,150,120,180,165,145,350], 'ABH',
  {F:'Pending|None confirmed|Pay confirmed|Review',G:'Week open|In review|Draft filled|Filed|Not claiming'}],
 ['Pay review','Week starting|Payer|Pay item|Period covered|Payment date|Hours worked|Gross amount|Status|Evidence or question',
  [150,215,200,210,160,145,150,145,350], 'AE',
  {H:'Review|Include|Exclude'}],
];
function grid(book,[name,labels,widths,dates,lists],accent) {
  const sheet=book.worksheets.add(name);
  sheet.tabColor=accent;
  sheet.freezePanes.freezeRows(1);
  const columns=labels.split('|'), end=letter(columns.length-1);
  assert.equal(widths.length,columns.length);
  const r=a=>sheet.getRange(a);
  r('A1:'+end+'1').values=[columns];
  const tab=sheet.tables.add('A1:'+end+'2',true,name.replaceAll(' ','')+'Records');
  tab.style='TableStyleLight1';
  r('A1:'+end+'1').format={fill:accent,font:font('#FFFFFF',11,true),verticalAlignment:'center',rowHeightPx:40};
  r('A2:'+end+'101').format={font:font(navy,11),wrapText:true,verticalAlignment:'center',rowHeightPx:46};
  r('A2:'+end+'2').format.fill='#F0F7F9';
  widths.forEach((w,i)=>{ r(letter(i)+'1').format.columnWidthPx=w; });
  for (const k of dates) r(k+'2:'+k+'501').setNumberFormat('mmm d, yyyy');
  for (const [k,choices] of Object.entries(lists)) {
    const range=r(k+'2:'+k+'501');
    range.dataValidation={rule:{type:'list',values:choices.split('|')}};
    range.format.font=font('#165F99',11,true);
  }
  if (name==='Pay review') {
    r('F2:F501').setNumberFormat('0.00');
    r('G2:G501').setNumberFormat('$#,##0.00');
  }
}
function overview(s) {
  const r=a=>s.getRange(a);
  s.showGridLines=false;
  s.tabColor=navy;
  r('A1:H16').format={fill:'#F1F6F8',font:font(slate),verticalAlignment:'center',rowHeightPx:31};
  for (const k of 'AH') r(k+'1').format.columnWidthPx=24;
  for (const k of 'BCDEFG') r(k+'1').format.columnWidthPx=146;
  function line(addr,value,bg,color,size,bold=false) {
    const x=r(addr);x.merge();x.format={fill:bg,font:font(color,size,bold),verticalAlignment:'center'};
    if(value.startsWith('=')) x.formulas=[[value]];
    else x.values=[[value]];
  }
  r('A1:H3').format.fill=navy;
  line('B1:G1','JOB SEARCH     /     OVERVIEW',navy,'#7AE3CC',10,true);
  line('B2:G2','My search at a glance',navy,'#FFFFFF',23,true);
  r('A2').format.rowHeightPx=43;
  line('B3:G3','Add roles to Opportunities and record each completed step once in Activity.',navy,'#E5EFF4',12);
  const cards=[['B','C','Applications sent','=COUNTIF(Activity!D2:D5001,"Application")'],
    ['D','E','Interviews completed','=COUNTIF(Activity!D2:D5001,"Interview")'],
    ['F','G','Outreach drafts','=COUNTIF(Outreach!E2:E5001,"Draft")']];
  for(const [k,j,label,formula] of cards) {
    const bg=k==='D'?'#D7F2EC':'#FFFFFF';
    line(k+'5:'+j+'5','   '+label,bg,slate,12,true);
    line(k+'6:'+j+'6',formula,bg,teal,23,true);
    r(k+'6:'+j+'6').format.horizontalAlignment='center';
  }
  r('A6').format.rowHeightPx=46;
  line('B8:G8','YOUR WORKSPACE','#F1F6F8',teal,10,true);
  const help=['Track each role, its stage and the next follow-up date.',
    'Log completed actions with a date, outcome and evidence.',
    'Compare openings, record your decision and flag questions.',
    'Keep trusted contacts and their preferences together.',
    'Review drafts, then record sends and replies separately.'];
  core.forEach(([label],i)=>{
    const n=i+9,bg=i%2?'#E7F0F3':'#FFFFFF';
    line('B'+n+':C'+n,'   '+label,bg,navy,12,true);
    line('D'+n+':G'+n,help[i],bg,slate,11);
  });
  line('B15:G15','Keep this personal copy private. A saved draft never authorizes sending a message.','#F1F6F8',slate,11);
}
for(const [name,tabs] of [['tracker',core],['oregon',companion]]) {
  const book=Workbook.create();
  const first=name==='tracker'?book.worksheets.add('Overview'):null;
  tabs.forEach((x,i)=>grid(book,x,i%2?teal:navy));
  if(first) overview(first);
  book.recalculate();
  const dest=dir+'/'+name+'.xlsx';
  await(await SpreadsheetFile.exportXlsx(book)).save(dest);
  const saved=await SpreadsheetFile.importXlsx(await FileBlob.load(dest));
  console.log((await saved.inspect({kind:'sheet',include:'name',maxChars:500})).ndjson);
  for(const [n,labels] of tabs){
    const sh=saved.worksheets.getItem(n);
    assert.equal(sh.tables.items.length,1);
    assert.equal(sh.getRange('A1:'+letter(labels.split('|').length-1)+'1').values[0].join('|'),labels);
    assert(sh.getRange('A2:I2').values.flat().every(x=>x==null));
  }
  for (const [sheetName,range] of first?[['Overview','A1:H16'],['Activity','A1:G3']]:[['UI weeks','A1:I3']]) {
    const img=await saved.render({sheetName,range,scale:1,format:'png'});
    await fs.writeFile(dir+'/'+sheetName+'.png',new Uint8Array(await img.arrayBuffer()));
  }
  if(first){
    const s=saved.worksheets.getItem('Overview');
    for(const addr of ['B6','D6','F6']) assert.equal(s.getRange(addr).values[0][0],0);
    saved.worksheets.getItem('Activity').getRange('D2:D3').values=[['Application'],['Interview']];
    saved.worksheets.getItem('Outreach').getRange('E2').values=[['Draft']];
    saved.recalculate();
    for(const addr of ['B6','D6','F6']) assert.equal(s.getRange(addr).values[0][0],1);
  }
}
